"""Retry & ngan sach (O02). Phan biet loi tam thoi/vinh vien; retry co gioi han + backoff; tac dung phu chi ap 1 lan (idempotency key);
het ngan sach -> tra ket qua tot nhat kem trang thai."""
import random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE.parent
for p in (A, A / "O01_routing_orchestration", A / "A07_subagents", A / "M02_delegation"):
    sys.path.insert(0, str(p))
from core.tools import PermanentError, TransientError
from core.trace import Trace
import orchestrator as O


class RetryExhausted(Exception):
    pass


class RetryPolicy:
    def __init__(self, max_attempts=3, base=0.2, factor=2.0, jitter=0.1, sleep=time.sleep, seed=1):
        self.max_attempts, self.base, self.factor, self.jitter, self.sleep, self.rng = max_attempts, base, factor, jitter, sleep, random.Random(seed)

    def delay(self, attempt):                     # attempt bat dau tu 1
        return self.base * (self.factor ** (attempt - 1)) + self.rng.uniform(0, self.jitter)


def call_with_retry(fn, policy, trace=None, label="call"):
    """Transient -> retry toi da max_attempts voi backoff luy thua + jitter. Permanent -> nem ngay. Het luot -> RetryExhausted."""
    last = None
    for attempt in range(1, policy.max_attempts + 1):
        try:
            r = fn()
            if trace: trace.emit("retry", label=label, attempt=attempt, outcome="ok")
            return r, attempt
        except PermanentError as e:
            if trace: trace.emit("retry", label=label, attempt=attempt, outcome="permanent", error=str(e), retry=False)
            raise
        except TransientError as e:
            last = e
            if attempt == policy.max_attempts:
                if trace: trace.emit("retry", label=label, attempt=attempt, outcome="exhausted", error=str(e), retry=False)
                break
            d = policy.delay(attempt)
            if trace: trace.emit("retry", label=label, attempt=attempt, outcome="transient", error=str(e), backoff_s=round(d, 3), retry=True)
            policy.sleep(d)
    raise RetryExhausted(f"{label}: het {policy.max_attempts} luot; loi cuoi: {last}")


class NoteServer:
    """Mo phong tool CO TAC DUNG PHU o phia server: ghi chu. Co idempotency key -> ap 1 lan du client retry."""
    def __init__(self, ack_loss_first=0): self.notes, self.seen, self.lose = [], {}, ack_loss_first

    def add_note(self, text, key=None):
        if key is not None and key in self.seen:
            return self.seen[key]                              # da ap dung: tra lai ket qua cu
        self.notes.append(text); res = f"note#{len(self.notes)}"
        if key is not None: self.seen[key] = res
        if self.lose > 0:                                      # tac dung phu DA xay ra nhung ack bi mat
            self.lose -= 1; raise TransientError("timeout cho ack")
        return res


class Budget:
    def __init__(self, tokens, seconds=1e9, clock=time.monotonic):
        self.tokens, self.seconds, self.clock, self.t0, self.spent = tokens, seconds, clock, clock(), 0
    def charge(self, n): self.spent += n
    def left(self): return self.tokens - self.spent
    def exhausted(self): return self.spent >= self.tokens or self.clock() - self.t0 >= self.seconds


EST = {"log": 1500, "issue": 450, "data": 400}                 # uoc tinh tu chay do (O01); dung de admit truoc khi chay


def faulty(worker, kind, times):
    state = {"n": 0}
    def w(parent, delay):
        state["n"] += 1
        if kind == "permanent": raise PermanentError("403 worker khong duoc phep")
        if kind == "transient" and state["n"] <= times: raise TransientError("503 upstream")
        return worker(parent, delay)
    return w


def run_resilient(incident, parent, delay=0.0, workers=None, policy=None, budget=None, faults=None):
    t0 = time.perf_counter(); workers = dict(workers or O.WORKERS); policy = policy or RetryPolicy(); faults = faults or {}
    for f, (k, n) in faults.items(): workers[f] = faulty(workers[f], k, n)
    plan = O.detect(incident["text"])[:O.MAX_WORKERS]
    admitted, pending = [], []
    left = budget.left() if budget else 10 ** 9
    for f in plan:                                           # uu tien theo thu tu plan; chi nhan viec con vua ngan sach
        if EST.get(f, 0) <= left: admitted.append(f); left -= EST.get(f, 0)
        else: pending.append(f)
    parent.decision("admit theo ngan sach", plan, admitted, f"ngan sach con {budget.left() if budget else 'vo han'} token; hoan lai {pending}", evidence={"pending": pending})
    results, failed, attempts = {}, {}, {}
    def one(f):
        try:
            r, n = call_with_retry(lambda: workers[f](parent, delay), policy, parent, label=f"worker:{f}")
            return f, r, n, None
        except PermanentError as e: return f, None, 1, f"permanent: {e}"
        except RetryExhausted as e: return f, None, policy.max_attempts, f"exhausted: {e}"
    if admitted:
        with ThreadPoolExecutor(max_workers=len(admitted)) as ex:
            for f, r, n, err in ex.map(one, admitted):
                attempts[f] = n
                if err: failed[f] = err
                else:
                    results[f] = r
                    if budget: budget.charge(r["tokens"])
    out = O.summarize("resilient", incident, results, t0)
    over = bool(budget and budget.spent > budget.tokens)
    reasons = ([f"het ngan sach: hoan {pending}"] if pending else []) + [f"{f} loi: {e}" for f, e in failed.items()] + (["vuot ngan sach thuc te"] if over else [])
    out.update(status="partial" if reasons else "ok", reasons=reasons, pending=pending, failed=failed, attempts=attempts,
               best_effort=bool(results), budget_spent=budget.spent if budget else None)
    parent.decision("ket qua", ["ok", "partial"], out["status"], "; ".join(reasons) or "tat ca worker xong", evidence={"found": out["found"]})
    O.finish_root(parent); return out
