"""Unit test cho validate_record.py và file_bug.py. Chạy: python -m unittest discover -s tests -v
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
            self.assertEqual(self.file_bug(self.rec(title=f"web-frontend: lỗi số {i} khi tải trang"),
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
