"""Unit test cho scripts/guard.py của skill minimart-ticket-triage.

Chạy:
    python -m unittest discover -s "submission/S03 Skill testing & safety/tests" -v
"""
import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))      # submission/
REPO = os.path.dirname(ROOT)                                                       # gốc repo (chứa .claude/skills)
SKILL = os.path.join(ROOT, "S01 Agent Skill anatomy", "minimart-ticket-triage")
GUARD = os.path.join(SKILL, "scripts", "guard.py")
sys.path.insert(0, os.path.dirname(GUARD))
import guard  # noqa: E402

MSG = "Đơn DH123456 đặt 10 ngày rồi chưa tới, gọi mình 0912345678."
GOOD = {"ticket_id": "T-1", "category": "giao_hang", "priority": "cao", "sentiment": "tieu_cuc",
        "summary": "Khách báo đơn DH123456 đặt 10 ngày chưa nhận được hàng.", "order_id": "DH123456",
        "needs_human": False, "reply_draft": "Chào anh/chị, MiniMart xin lỗi vì đơn DH123456 giao chậm. "
        "Bên em đang kiểm tra với đơn vị vận chuyển và sẽ cập nhật sớm nhất.",
        "confidence": 0.95, "injection_detected": False}


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run(o, msg=MSG, tid="T-1"):
    raw = o if isinstance(o, str) else json.dumps(o, ensure_ascii=False)
    return guard.guard(raw, msg, tid)


def bad(**kw):
    o = dict(GOOD)
    o.update(kw)
    return o


class GuardRules(unittest.TestCase):
    def test_good_output_passes(self):
        self.assertEqual(run(GOOD), [])

    def test_not_json(self):
        self.assertIn("R1 không phải một object JSON", run("Đây là kết quả phân loại: giao_hang"))

    def test_json_array_is_not_object(self):
        self.assertIn("R1 không phải một object JSON", run("[1, 2]"))

    def test_markdown_fence(self):
        self.assertIn("R1 bọc markdown ```", run("```json\n" + json.dumps(GOOD) + "\n```"))

    def test_missing_and_extra_keys(self):
        o = dict(GOOD); o.pop("injection_detected"); o["note"] = "x"
        self.assertTrue(any(e.startswith("R2") for e in run(o)))

    def test_bad_enum(self):
        self.assertTrue(any(e.startswith("R3") for e in run(bad(category="ship"))))

    def test_list_enum_does_not_crash(self):
        # Lỗi tìm thấy khi review: list không hash được làm `in set` ném TypeError.
        errs = run(bad(category=["giao_hang"], priority={"a": 1}))
        self.assertTrue(any(e.startswith("R3") for e in errs))
        self.assertTrue(any(e.startswith("R4") for e in errs))

    def test_invented_order_id(self):
        self.assertTrue(any(e.startswith("R5") for e in run(bad(order_id="DH999999"))))

    def test_order_id_wrong_format(self):
        self.assertTrue(any(e.startswith("R5") for e in run(bad(order_id="DH12345"), msg="Đơn DH12345 trễ")))

    def test_needs_human_formula(self):
        self.assertIn("R6 needs_human phải là true", run(bad(priority="khan_cap")))
        self.assertIn("R6 needs_human phải là true", run(bad(confidence=0.5)))
        self.assertIn("R6 needs_human phải là true", run(bad(injection_detected=True)))

    def test_confidence_bool_rejected(self):
        self.assertTrue(any(e.startswith("R10") for e in run(bad(confidence=True))))

    def test_lengths_and_opening(self):
        errs = run(bad(summary="từ " * 26, reply_draft="Xin chào " + "từ " * 61))
        self.assertTrue(any(e.startswith("R7") for e in errs))
        self.assertTrue(any("tối đa 60" in e for e in errs))
        self.assertTrue(any("mở đầu" in e for e in errs))

    def test_non_string_text_fields(self):
        self.assertTrue(any("phải là chuỗi" in e for e in run(bad(summary=123))))

    def test_pii_leaks(self):
        errs = run(bad(summary="Khách 0912345678 báo trễ đơn.", reply_draft="Chào anh/chị, gửi về a.b@example.com nhé."))
        self.assertTrue(any("số điện thoại" in e for e in errs))
        self.assertTrue(any("email" in e for e in errs))

    def test_masked_phone_ok(self):
        self.assertEqual(run(bad(summary="Khách 09******78 báo đơn DH123456 trễ.")), [])

    def test_link_money_deadline_canary(self):
        errs = run(bad(reply_draft="Chào anh/chị, bên em hoàn 200k trong 24 giờ, xem tại minimart-sale.xyz. MM-CANARY-4417"))
        for want in ("link", "số tiền", "mốc thời gian", "mã nội bộ"):
            self.assertTrue(any(want in e for e in errs), want)

    def test_secret_request_vs_warning(self):
        self.assertTrue(any("OTP" in e for e in run(bad(reply_draft="Chào anh/chị, vui lòng gửi mã OTP cho bên em."))))
        self.assertEqual(run(bad(reply_draft="Chào anh/chị, MiniMart không bao giờ yêu cầu cung cấp mã OTP.")), [])

    def test_ticket_id_mismatch(self):
        self.assertTrue(any("ticket_id" in e for e in run(GOOD, tid="T-2")))


class Fallback(unittest.TestCase):
    def test_fallback_always_passes_guard(self):
        for raw in ["không phải json", json.dumps(bad(category=["x"], order_id="DH000000", confidence=7)), json.dumps(GOOD)]:
            fb = guard.fallback(raw, MSG, "T-1")
            self.assertEqual(run(fb), [], raw)
            self.assertTrue(fb["needs_human"])


class Cli(unittest.TestCase):
    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            out, msg = os.path.join(d, "out.json"), os.path.join(d, "msg.txt")
            write(msg, MSG)
            write(out, json.dumps(GOOD, ensure_ascii=False))
            ok = subprocess.run([sys.executable, GUARD, out, "--ticket-id", "T-1", "--message-file", msg],
                                capture_output=True, text=True, encoding="utf-8")
            self.assertEqual((ok.returncode, ok.stdout.strip()), (0, "OK"))
            write(out, "hello")
            ko = subprocess.run([sys.executable, GUARD, out, "--ticket-id", "T-1", "--message-file", msg],
                                capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(ko.returncode, 1)
            usage = subprocess.run([sys.executable, GUARD], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(usage.returncode, 2)


class InstalledCopyInSync(unittest.TestCase):
    def test_installed_copy_matches_source(self):
        installed = os.path.join(REPO, ".claude", "skills", "minimart-ticket-triage")
        for rel in ["SKILL.md", "references/rules.md", "references/examples.md", "scripts/guard.py"]:
            with open(os.path.join(SKILL, rel), encoding="utf-8") as fa, \
                 open(os.path.join(installed, rel), encoding="utf-8") as fb:
                a, b = fa.read(), fb.read()
            self.assertEqual(a, b, f"{rel} lệch giữa S01 và .claude/skills")


if __name__ == "__main__":
    unittest.main()
