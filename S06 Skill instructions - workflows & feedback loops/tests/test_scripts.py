"""Unit test (S06) cho validate_record.py (title, signals, S1, fallback) và file_bug.py. Chạy: python -m unittest discover -s tests -v
Mọi test chạy trong thư mục tạm, không đụng thư mục thật."""
import copy, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "bug-report-triage", "scripts")
VALIDATE = os.path.join(SCRIPTS, "validate_record.py")
FILE_BUG = os.path.join(SCRIPTS, "file_bug.py")

GOOD = {
    "title": "backend-api: HTTP 502 khi tạo đơn hàng",
    "type": "crash", "severity": "S2", "component": "backend-api",
    "environment": {"app_version": "3.2.1", "os": "Android 14", "browser": None, "device": None},
    "steps_to_reproduce": ["Mở giỏ hàng", "Bấm thanh toán"],
    "expected": "Đơn được tạo", "actual": "App báo Lỗi",
    "reproducibility": "always",
    "evidence": ["HTTP 502 x3", "java.lang.NullPointerException: order is null"],
    "missing_info": [], "needs_more_info": False, "source": "user",
}


def run(script, *args, cwd=None):
    p = subprocess.run([sys.executable, script, *args], capture_output=True, text=True,
                       encoding="utf-8", cwd=cwd)
    return p.returncode, p.stdout + p.stderr


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.tracker = os.path.join(self.dir, "bug-tracker")
        self.bugs = os.path.join(self.tracker, "bugs.jsonl")
        self.addCleanup(self.tmp.cleanup)

    def rec(self, **over):
        r = copy.deepcopy(GOOD)
        r.update(over)
        return r

    def write(self, rec, name="record.json"):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False)
        return p

    def file_bug(self, rec, *extra, name="record.json"):
        return run(FILE_BUG, self.write(rec, name), "--tracker-dir", self.tracker, *extra, cwd=self.dir)

    def lines(self):
        with open(self.bugs, encoding="utf-8") as f:
            return f.read().splitlines()


class TestValidate(Base):
    def check(self, rec):
        return run(VALIDATE, self.write(rec))

    def test_good_is_ok(self):
        self.assertEqual(self.check(GOOD), (0, "OK\n"))

    def test_bad_enum(self):
        code, out = self.check(self.rec(severity="S9"))
        self.assertEqual(code, 1)
        self.assertIn("severity", out)

    def test_missing_key(self):
        r = self.rec()
        del r["component"]
        code, out = self.check(r)
        self.assertEqual(code, 1)
        self.assertIn("thiếu khóa 'component'", out)

    def test_wrong_types(self):
        code, out = self.check(self.rec(needs_more_info="no", evidence="x"))
        self.assertEqual(code, 1)
        self.assertIn("needs_more_info", out)
        self.assertIn("evidence", out)

    def test_needs_more_info_rule(self):
        code, out = self.check(self.rec(steps_to_reproduce=[], evidence=[], needs_more_info=False))
        self.assertEqual(code, 1)
        self.assertIn("needs_more_info phải là true", out)
        code, out = self.check(self.rec(needs_more_info=True, missing_info=[]))
        self.assertEqual(code, 1)
        self.assertIn("missing_info", out)

    def test_secret_left_in_evidence(self):
        code, out = self.check(self.rec(evidence=["Authorization: Bearer abcdef1234567890"]))
        self.assertEqual(code, 1)
        self.assertIn("secret", out)

    def test_email_and_password_in_other_fields(self):
        code, out = self.check(self.rec(actual="user a@b.com bị lỗi", title="auth: password=hunter2 lộ"))
        self.assertEqual(code, 1)
        self.assertEqual(out.count("chưa che"), 2)

    def test_redacted_text_passes(self):
        r = self.rec(evidence=["Authorization: Bearer [REDACTED]", "token=[REDACTED]", "mail [email]"])
        self.assertEqual(self.check(r)[0], 0)

    def test_invalid_json_file(self):
        p = os.path.join(self.dir, "bad.json")
        with open(p, "w") as f:
            f.write("{nope")
        self.assertEqual(run(VALIDATE, p)[0], 1)


SIGNALS = {"exceptions": ["java.lang.NullPointerException: order is null"], "http_errors": {"502": 3},
           "error_lines": ["2026-12-20 09:14:03 ERROR POST /api/orders HTTP 502"], "repeated_errors": [],
           "versions": ["3.2.1"], "os": ["Android 14"], "browsers": [], "first_timestamp": "2026-12-20 09:14:02",
           "last_timestamp": "2026-12-20 09:14:09", "secrets_redacted": 1, "stack_frames": 1}


class TestV3Checks(Base):
    def check(self, rec, signals=None):
        args = [self.write(rec)]
        if signals is not None:
            args += ["--signals", self.write(signals, "sig.json")]
        return run(VALIDATE, *args)

    def test_title_shape(self):
        for bad in ("Lỗi thanh toán", "backend-api: lỗi thanh toán", "lỗi: x khi y"):
            code, out = self.check(self.rec(title=bad))
            self.assertEqual(code, 1, bad)
            self.assertIn("title", out)

    def test_title_must_start_with_component(self):
        code, out = self.check(self.rec(title="auth: không đăng nhập được khi bật 2FA"))
        self.assertEqual(code, 1)
        self.assertIn("bắt đầu bằng component", out)

    def test_steps_required_when_not_needs_more_info(self):
        code, out = self.check(self.rec(steps_to_reproduce=[]))
        self.assertEqual(code, 1)
        self.assertIn("steps_to_reproduce không được rỗng", out)
        ok = self.rec(steps_to_reproduce=[], needs_more_info=True, missing_info=["các bước tái hiện"])
        self.assertEqual(self.check(ok)[0], 0)

    def test_s1_needs_reason(self):
        code, out = self.check(self.rec(severity="S1"))
        self.assertEqual(code, 1)
        self.assertIn("S1", out)
        self.assertEqual(self.check(self.rec(severity="S1", type="security"))[0], 0)
        r = self.rec(severity="S1", evidence=["HTTP 502 x3", "đơn bị trừ tiền 2 lần"])
        self.assertEqual(self.check(r)[0], 0)

    def test_evidence_grounded_in_signals(self):
        self.assertEqual(self.check(GOOD, SIGNALS), (0, "OK\n"))
        code, out = self.check(self.rec(evidence=["HTTP 502 x3", "OutOfMemoryError tại payment"]), SIGNALS)
        self.assertEqual(code, 1)
        self.assertIn("evidence[1]", out)
        self.assertNotIn("evidence[0]", out)

    def test_without_signals_evidence_not_cross_checked(self):
        self.assertEqual(self.check(self.rec(evidence=["bất kỳ"]))[0], 0)


class TestFallback(Base):
    def fb(self, rec, signals=None):
        args = [self.write(rec), "--fallback"]
        if signals is not None:
            args += ["--signals", self.write(signals, "sig.json")]
        code, out = run(VALIDATE, *args)
        self.assertEqual(code, 0)
        return json.loads(out)

    def test_fallback_keeps_valid_fields_and_marks_errors(self):
        out = self.fb(self.rec(severity="S9", title="Lỗi thanh toán"))
        self.assertEqual(out["component"], "backend-api")
        self.assertEqual(out["actual"], GOOD["actual"])
        self.assertEqual(out["severity"], "S3")
        self.assertTrue(out["needs_more_info"])
        marks = [m for m in out["missing_info"] if m.startswith("[FALLBACK]")]
        self.assertTrue(any("severity" in m for m in marks))
        self.assertTrue(any("title" in m for m in marks))
        self.assertEqual(out["title"].split(":")[0], "backend-api")

    def test_fallback_output_passes_validate(self):
        out = self.fb(self.rec(severity="S9", type="zzz", title="x", evidence=["bịa"]), SIGNALS)
        p = self.write(out, "fb.json")
        self.assertEqual(run(VALIDATE, p)[0], 0)
        self.assertEqual(run(VALIDATE, p, "--signals", self.write(SIGNALS, "sig.json"))[0], 0)

    def test_fallback_redacts_secrets(self):
        out = self.fb(self.rec(actual="lỗi, password=hunter2abc", evidence=["token=abcd1234efgh"]))
        self.assertNotIn("hunter2abc", json.dumps(out))
        self.assertNotIn("abcd1234efgh", json.dumps(out))

    def test_fallback_drops_only_ungrounded_evidence(self):
        out = self.fb(self.rec(evidence=["HTTP 502 x3", "bịa đặt"]), SIGNALS)
        self.assertEqual(out["evidence"], ["HTTP 502 x3"])

    def test_fallback_handles_missing_keys_and_bad_values_together(self):
        out = self.fb({"title": "x", "severity": "S9"})
        self.assertEqual(out["severity"], "S3")
        self.assertTrue(out["needs_more_info"])
        self.assertEqual(run(VALIDATE, self.write(out, "fb2.json"))[0], 0)

    def test_fallback_survives_garbage(self):
        p = os.path.join(self.dir, "g.json")
        with open(p, "w") as f:
            f.write("{nope")
        code, out = run(VALIDATE, p, "--fallback")
        self.assertEqual(code, 0)
        self.assertEqual(run(VALIDATE, self.write(json.loads(out), "o.json"))[0], 0)

    def test_file_bug_refuses_fallback_record(self):
        out = self.fb(self.rec(severity="S9"))
        code, msg = self.file_bug(out, "--commit")
        self.assertEqual(code, 1)
        self.assertIn("fallback", msg)
        self.assertFalse(os.path.exists(self.tracker))


class TestFileBug(Base):
    def test_dry_run_creates_nothing(self):
        code, out = self.file_bug(self.rec())
        self.assertEqual(code, 0)
        self.assertIn("DRY-RUN", out)
        self.assertFalse(os.path.exists(self.tracker))

    def test_commit_writes_one_line_and_ids_increase(self):
        self.assertEqual(self.file_bug(self.rec(), "--commit")[0], 0)
        self.assertEqual(len(self.lines()), 1)
        self.assertEqual(json.loads(self.lines()[0])["id"], "BUG-0001")
        self.assertEqual(self.file_bug(self.rec(title="auth: đăng nhập lỗi khi bật 2FA", component="auth"),
                                       "--commit")[0], 0)
        self.assertEqual([json.loads(l)["id"] for l in self.lines()], ["BUG-0001", "BUG-0002"])
        self.assertFalse(os.path.exists(os.path.join(self.tracker, ".bugs.lock")))

    def test_duplicate_rejected(self):
        self.file_bug(self.rec(), "--commit")
        before = self.lines()
        code, out = self.file_bug(self.rec(actual="mô tả khác"), "--commit")
        self.assertEqual(code, 3)
        self.assertIn("trùng", out)
        self.assertEqual(self.lines(), before)

    def test_invalid_record_rejected_and_tracker_unchanged(self):
        self.file_bug(self.rec(), "--commit")
        before = self.lines()
        code, out = self.file_bug(self.rec(type="nonsense", title="khác"), "--commit")
        self.assertEqual(code, 1)
        self.assertIn("TỪ CHỐI", out)
        self.assertEqual(self.lines(), before)

    def test_invalid_record_does_not_create_tracker(self):
        self.assertEqual(self.file_bug(self.rec(severity="X"), "--commit")[0], 1)
        self.assertFalse(os.path.exists(self.tracker))

    def test_secret_never_reaches_file(self):
        # validate chặn secret sót; kiểm cả dry-run lẫn commit đều không để lọt
        r = self.rec(evidence=["token=abcd1234efgh5678"])
        self.assertEqual(self.file_bug(r, "--commit")[0], 1)
        self.assertFalse(os.path.exists(self.bugs))

    def test_redaction_layer_in_file_bug(self):
        sys.path.insert(0, SCRIPTS)
        try:
            import file_bug
            out = file_bug.redact_deep({"a": ["Bearer abcdef1234567890", {"k": "x@y.com"}]})
        finally:
            sys.path.remove(SCRIPTS)
        self.assertEqual(out, {"a": ["Bearer [REDACTED]", {"k": "[email]"}]})

    def test_existing_lock_refuses(self):
        os.makedirs(self.tracker)
        lock = os.path.join(self.tracker, ".bugs.lock")
        open(lock, "w").close()
        code, out = self.file_bug(self.rec(), "--commit")
        self.assertEqual(code, 4)
        self.assertIn("khoá", out)
        self.assertFalse(os.path.exists(self.bugs))
        self.assertTrue(os.path.exists(lock), "không được xoá khoá của người khác")

    def test_old_records_untouched_after_many_writes(self):
        self.file_bug(self.rec(), "--commit")
        first = self.lines()[0]
        for i in range(5):
            self.assertEqual(self.file_bug(self.rec(title=f"backend-api: lỗi số {i} khi tải trang"),
                                           "--commit")[0], 0)
            self.assertEqual(self.lines()[0], first)
        self.assertEqual(len(self.lines()), 6)

    def test_tracker_dir_default_is_cwd_relative(self):
        p = self.write(self.rec())
        code, _ = run(FILE_BUG, p, "--commit", cwd=self.dir)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "bug-tracker", "bugs.jsonl")))

    def test_refuses_default_tracker_inside_skill_dir(self):
        inside = os.path.join(self.dir, ".claude", "skills", "x")
        os.makedirs(inside)
        code, out = run(FILE_BUG, self.write(self.rec()), "--commit", cwd=inside)
        self.assertEqual(code, 2)
        self.assertFalse(os.path.exists(os.path.join(inside, "bug-tracker")))


if __name__ == "__main__":
    unittest.main()
