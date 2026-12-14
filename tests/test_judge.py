import os
import time
import unittest
import judge_engine as je


class TestJudgeEngine(unittest.TestCase):
    def setUp(self):
        je._circuit_open_until = 0.0

    def tearDown(self):
        je._circuit_open_until = 0.0

    def test_hidden_test_privacy_and_float_tolerance(self):
        tests = [
            {"in": "1", "out": "2.50", "is_sample": True},
            {"in": "2", "out": "HIDDEN_SECRET_999", "is_sample": False},
        ]

        def runner_wrong(code, lang, stdin_data):
            if stdin_data == "1":
                return {"verdict": "OK", "stdout": "2.5000001\r\n", "time": 0.01, "memory": 1024}
            return {"verdict": "OK", "stdout": "wrong_val\n", "time": 0.02, "memory": 1024}

        res = je.evaluate_code("print(1)", "python", tests, mode="submit", runner=runner_wrong)
        self.assertEqual(res["verdict"], "Wrong Answer")
        self.assertNotIn("HIDDEN_SECRET_999", res["details"])
        self.assertNotIn("wrong_val", res["details"])
        self.assertIn("2", res["details"])

        run_res = je.evaluate_code("print(1)", "python", tests, mode="run", runner=runner_wrong)
        self.assertEqual(run_res["verdict"], "Accepted")

        def runner_re(code, lang, stdin_data):
            if stdin_data == "1":
                return {"verdict": "OK", "stdout": "2.5\n", "time": 0.01, "memory": 512}
            return {"verdict": "Runtime Error", "details": "ZeroDivisionError on line 4", "time": 0.01, "memory": 512}

        re_res = je.evaluate_code("print(1)", "python", tests, mode="submit", runner=runner_re)
        self.assertEqual(re_res["verdict"], "Runtime Error")
        self.assertNotIn("ZeroDivisionError", re_res["details"])

    def test_parallel_execution_and_circuit_breaker_fallback(self):
        tests = [{"in": str(i), "out": str(i), "is_sample": i == 1} for i in range(1, 9)]

        def slow_runner(code, lang, stdin_data):
            time.sleep(0.4)
            return {"verdict": "OK", "stdout": stdin_data, "time": 0.4, "memory": 512}

        start = time.perf_counter()
        res = je.evaluate_code("print(1)", "python", tests, mode="submit", runner=slow_runner)
        elapsed = time.perf_counter() - start
        self.assertEqual(res["verdict"], "Accepted")
        self.assertLess(elapsed, 5.0)

        orig_url = os.environ.get("JUDGE_URL")
        os.environ["JUDGE_URL"] = "http://127.0.0.1:9/submissions"
        try:
            fb_res = je.evaluate_code(
                "print(input().strip())",
                "python",
                [{"in": "42", "out": "42", "is_sample": True}],
                mode="submit"
            )
            self.assertEqual(fb_res["verdict"], "Accepted")
        finally:
            if orig_url is None:
                os.environ.pop("JUDGE_URL", None)
            else:
                os.environ["JUDGE_URL"] = orig_url


if __name__ == "__main__":
    unittest.main()
