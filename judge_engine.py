import subprocess
import tempfile
import os
import time
import platform
from security import SecurityGuard

class JudgeEngine:
    @staticmethod
    def run_code(code, language, input_data="", timeout=3.0):
        # 1. فحص الأمان أولاً
        is_safe, msg = SecurityGuard.scan_code(code, language)
        if not is_safe:
            return {
                "status": "SECURITY_VIOLATION",
                "output": "",
                "error": msg,
                "execution_time": 0
            }

        language = language.lower().strip()
        start_time = time.time()

        try:
            if language == "python":
                with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
                    f.write(code)
                    temp_path = f.name

                try:
                    proc = subprocess.run(
                        ["python", temp_path],
                        input=input_data,
                        text=True,
                        capture_output=True,
                        timeout=timeout
                    )
                    exec_time = round((time.time() - start_time) * 1000, 2)
                    if proc.returncode == 0:
                        return {
                            "status": "SUCCESS",
                            "output": proc.stdout.strip(),
                            "error": proc.stderr.strip(),
                            "execution_time": exec_time
                        }
                    else:
                        return {
                            "status": "RUNTIME_ERROR",
                            "output": proc.stdout.strip(),
                            "error": proc.stderr.strip(),
                            "execution_time": exec_time
                        }
                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

            elif language in ["cpp", "c++"]:
                with tempfile.NamedTemporaryFile(mode="w", suffix=".cpp", delete=False, encoding="utf-8") as f:
                    f.write(code)
                    cpp_path = f.name

                exe_ext = ".exe" if platform.system() == "Windows" else ".out"
                exe_path = cpp_path.replace(".cpp", exe_ext)

                try:
                    compile_proc = subprocess.run(
                        ["g++", "-O2", cpp_path, "-o", exe_path],
                        text=True,
                        capture_output=True,
                        timeout=10.0
                    )
                    if compile_proc.returncode != 0:
                        return {
                            "status": "COMPILATION_ERROR",
                            "output": "",
                            "error": compile_proc.stderr.strip(),
                            "execution_time": 0
                        }

                    run_start = time.time()
                    run_proc = subprocess.run(
                        [exe_path],
                        input=input_data,
                        text=True,
                        capture_output=True,
                        timeout=timeout
                    )
                    exec_time = round((time.time() - run_start) * 1000, 2)

                    if run_proc.returncode == 0:
                        return {
                            "status": "SUCCESS",
                            "output": run_proc.stdout.strip(),
                            "error": run_proc.stderr.strip(),
                            "execution_time": exec_time
                        }
                    else:
                        return {
                            "status": "RUNTIME_ERROR",
                            "output": run_proc.stdout.strip(),
                            "error": run_proc.stderr.strip(),
                            "execution_time": exec_time
                        }
                finally:
                    if os.path.exists(cpp_path):
                        os.remove(cpp_path)
                    if os.path.exists(exe_path):
                        os.remove(exe_path)
            else:
                return {
                    "status": "ERROR",
                    "output": "",
                    "error": f"Unsupported language: {language}",
                    "execution_time": 0
                }

        except subprocess.TimeoutExpired:
            return {
                "status": "TIME_LIMIT_EXCEEDED",
                "output": "",
                "error": f"Execution exceeded {timeout} seconds limit.",
                "execution_time": timeout * 1000
            }
        except Exception as e:
            return {
                "status": "SYSTEM_ERROR",
                "output": "",
                "error": str(e),
                "execution_time": 0
            }

    @staticmethod
    def run_test_cases(code, language, test_cases):
        if not test_cases:
            res = JudgeEngine.run_code(code, language, "")
            return {
                "status": "ACCEPTED" if res["status"] == "SUCCESS" else res["status"],
                "passed": 1 if res["status"] == "SUCCESS" else 0,
                "total": 1,
                "results": [res]
            }

        results = []
        passed_count = 0
        overall_status = "ACCEPTED"

        for idx, tc in enumerate(test_cases):
            tc_input = str(tc.get("input", ""))
            expected = str(tc.get("output", tc.get("expected", ""))).strip()

            res = JudgeEngine.run_code(code, language, tc_input)
            actual = res["output"].strip()

            if res["status"] != "SUCCESS":
                overall_status = res["status"]
                results.append({
                    "test_case": idx + 1,
                    "status": res["status"],
                    "input": tc_input,
                    "expected": expected,
                    "actual": actual,
                    "error": res["error"],
                    "time_ms": res["execution_time"]
                })
                break

            if actual == expected:
                passed_count += 1
                tc_status = "PASSED"
            else:
                tc_status = "WRONG_ANSWER"
                if overall_status == "ACCEPTED":
                    overall_status = "WRONG_ANSWER"

            results.append({
                "test_case": idx + 1,
                "status": tc_status,
                "input": tc_input,
                "expected": expected,
                "actual": actual,
                "time_ms": res["execution_time"]
            })

        return {
            "status": overall_status,
            "passed": passed_count,
            "total": len(test_cases),
            "results": results
        }
