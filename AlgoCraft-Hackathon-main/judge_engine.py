from concurrent.futures import ThreadPoolExecutor
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import requests

JUDGE0_URL = os.getenv(
    "JUDGE_URL",
    "https://ce.judge0.com/submissions?base64_encoded=false&wait=true"
)
JUDGE_API_KEY = os.getenv("JUDGE_API_KEY", "").strip()

LANG_IDS = {
    "cpp": 54,     # C++ (GCC 9.2.0)
    "python": 71   # Python 3
}

_circuit_open_until = 0.0


def _normalize_text(text: str) -> str:
    if text is None:
        return ""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).strip()


def _is_valid_float_token(token: str) -> bool:
    if not token or "_" in token:
        return False
    try:
        val = float(token)
        return math.isfinite(val)
    except ValueError:
        return False


def _outputs_match(actual: str, expected: str, tol: float = 1e-6) -> bool:
    norm_actual = _normalize_text(actual)
    norm_expected = _normalize_text(expected)
    if norm_actual == norm_expected:
        return True

    actual_tokens = norm_actual.split()
    expected_tokens = norm_expected.split()
    if len(actual_tokens) != len(expected_tokens):
        return False

    for a_tok, e_tok in zip(actual_tokens, expected_tokens):
        if a_tok == e_tok:
            continue
        if _is_valid_float_token(a_tok) and _is_valid_float_token(e_tok):
            if math.isclose(float(a_tok), float(e_tok), rel_tol=tol, abs_tol=tol):
                continue
        return False

    return True


def _is_sample_test(tc: dict, idx: int, has_explicit_flags: bool) -> bool:
    if has_explicit_flags:
        return bool(tc.get("is_sample") or tc.get("sample"))
    return idx == 1


def run_local_fallback(code: str, language: str, stdin_data: str, time_limit: float = 3.0):
    if language == "python":
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(code)
            tmp_path = f.name
        try:
            start = time.perf_counter()
            proc = subprocess.run(
                [sys.executable, tmp_path],
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=time_limit
            )
            elapsed = round(time.perf_counter() - start, 3)
            if proc.returncode != 0:
                return {
                    "verdict": "Runtime Error",
                    "details": proc.stderr.strip()[:300],
                    "time": elapsed,
                    "memory": 0
                }
            return {
                "verdict": "OK",
                "stdout": proc.stdout,
                "time": elapsed,
                "memory": 0
            }
        except subprocess.TimeoutExpired:
            return {
                "verdict": "Time Limit Exceeded",
                "details": f"Execution exceeded {time_limit} seconds",
                "time": round(time_limit, 3),
                "memory": 0
            }
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    if language == "cpp" and shutil.which("g++"):
        tmp_dir = tempfile.mkdtemp(prefix="algocraft_cpp_")
        src_path = os.path.join(tmp_dir, "main.cpp")
        bin_path = os.path.join(tmp_dir, "main.exe" if os.name == "nt" else "main")
        try:
            with open(src_path, "w", encoding="utf-8") as f:
                f.write(code)
            comp = subprocess.run(
                ["g++", "-O2", "-std=c++17", src_path, "-o", bin_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            if comp.returncode != 0:
                return {
                    "verdict": "Compilation Error",
                    "details": comp.stderr.strip()[:300],
                    "time": 0.0,
                    "memory": 0
                }
            start = time.perf_counter()
            proc = subprocess.run(
                [bin_path],
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=time_limit
            )
            elapsed = round(time.perf_counter() - start, 3)
            if proc.returncode != 0:
                return {
                    "verdict": "Runtime Error",
                    "details": proc.stderr.strip()[:300],
                    "time": elapsed,
                    "memory": 0
                }
            return {
                "verdict": "OK",
                "stdout": proc.stdout,
                "time": elapsed,
                "memory": 0
            }
        except subprocess.TimeoutExpired:
            return {
                "verdict": "Time Limit Exceeded",
                "details": f"Execution exceeded {time_limit} seconds",
                "time": round(time_limit, 3),
                "memory": 0
            }
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    return None


def execute_single(
    code: str,
    language: str,
    stdin_data: str = "",
    time_limit: float = 3.0,
    runner=None
) -> dict:
    global _circuit_open_until

    if runner is not None:
        res = runner(code, language, stdin_data)
        return {
            "verdict": res.get("verdict", "Judge Error"),
            "stdout": res.get("stdout", ""),
            "details": res.get("details", ""),
            "time": round(float(res.get("time") or 0.0), 3),
            "memory": int(res.get("memory") or 0)
        }

    lang_id = LANG_IDS.get(language)
    if not lang_id:
        return {
            "verdict": "Unsupported Language",
            "stdout": "",
            "details": "Only C++ and Python are supported.",
            "time": 0.0,
            "memory": 0
        }

    if time.monotonic() >= _circuit_open_until:
        url = os.getenv("JUDGE_URL", JUDGE0_URL)
        api_key = os.getenv("JUDGE_API_KEY", JUDGE_API_KEY).strip()
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["X-Auth-Token"] = api_key
            headers["X-RapidAPI-Key"] = api_key

        payload = {
            "source_code": code,
            "language_id": lang_id,
            "stdin": stdin_data,
            "cpu_time_limit": float(time_limit)
        }

        try:
            res = requests.post(url, json=payload, headers=headers, timeout=6)
            if res.status_code == 429 or res.status_code >= 500:
                raise RuntimeError(f"Judge HTTP {res.status_code}")

            data = res.json()
            status_id = data.get("status", {}).get("id", 0)
            exec_time = round(float(data.get("time") or 0.0), 3)
            exec_mem = int(data.get("memory") or 0)

            if status_id == 6:
                compile_err = (data.get("compile_output") or "").strip()[:300]
                return {
                    "verdict": "Compilation Error",
                    "stdout": "",
                    "details": compile_err,
                    "time": exec_time,
                    "memory": exec_mem
                }
            if status_id == 5:
                return {
                    "verdict": "Time Limit Exceeded",
                    "stdout": "",
                    "details": "Time limit exceeded",
                    "time": exec_time,
                    "memory": exec_mem
                }
            if status_id in range(7, 13):
                stderr_txt = (data.get("stderr") or "Runtime error").strip()[:300]
                return {
                    "verdict": "Runtime Error",
                    "stdout": "",
                    "details": stderr_txt,
                    "time": exec_time,
                    "memory": exec_mem
                }

            return {
                "verdict": "OK",
                "stdout": data.get("stdout") or "",
                "details": "",
                "time": exec_time,
                "memory": exec_mem
            }
        except Exception:
            _circuit_open_until = time.monotonic() + 30.0

    fallback = run_local_fallback(code, language, stdin_data, time_limit=time_limit)
    if not fallback:
        return {
            "verdict": "Judge Error",
            "stdout": "",
            "details": "Execution service unreachable.",
            "time": 0.0,
            "memory": 0
        }

    return {
        "verdict": fallback.get("verdict", "Judge Error"),
        "stdout": fallback.get("stdout", ""),
        "details": fallback.get("details", ""),
        "time": round(float(fallback.get("time") or 0.0), 3),
        "memory": int(fallback.get("memory") or 0)
    }


def evaluate_code(
    code: str,
    language: str,
    test_cases: list,
    mode: str = "submit",
    time_limit: float = 3.0,
    runner=None
) -> dict:
    if language not in LANG_IDS:
        return {
            "verdict": "Unsupported Language",
            "details": "Only C++ and Python are supported.",
            "time": 0.0,
            "memory": 0,
            "passed": 0,
            "total": 0
        }

    if not test_cases:
        return {
            "verdict": "Judge Error",
            "details": "No test cases provided.",
            "time": 0.0,
            "memory": 0,
            "passed": 0,
            "total": 0
        }

    has_explicit_flags = any(
        ("is_sample" in tc or "sample" in tc) for tc in test_cases if isinstance(tc, dict)
    )

    indexed_tests = []
    for idx, tc in enumerate(test_cases, start=1):
        is_sample = _is_sample_test(tc, idx, has_explicit_flags)
        if mode == "run" and not is_sample:
            continue
        indexed_tests.append((idx, tc, is_sample))

    if not indexed_tests:
        indexed_tests = [(1, test_cases[0], True)]

    total_tests = len(indexed_tests)
    workers = min(8, total_tests)

    def _run_item(item):
        idx, tc, is_sample = item
        res = execute_single(
            code=code,
            language=language,
            stdin_data=tc.get("in", ""),
            time_limit=time_limit,
            runner=runner
        )
        return idx, tc, is_sample, res

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(_run_item, indexed_tests))

    max_time = 0.0
    max_memory = 0
    passed_count = 0

    for idx, tc, is_sample, res in results:
        max_time = max(max_time, res["time"])
        max_memory = max(max_memory, res["memory"])
        verdict = res["verdict"]

        if verdict == "Compilation Error":
            return {
                "verdict": "Compilation Error",
                "details": res["details"],
                "time": round(max_time, 3),
                "memory": max_memory,
                "passed": passed_count,
                "total": total_tests
            }

        if verdict == "Time Limit Exceeded":
            detail = f"Time limit exceeded on sample test {idx}" if is_sample else f"Time limit exceeded on test {idx}"
            return {
                "verdict": "Time Limit Exceeded",
                "details": detail,
                "time": round(max_time, 3),
                "memory": max_memory,
                "passed": passed_count,
                "total": total_tests
            }

        if verdict == "Runtime Error":
            detail = (
                f"Runtime error on sample test {idx}: {res['details']}"
                if is_sample and res["details"]
                else f"Runtime error on test {idx}"
            )
            return {
                "verdict": "Runtime Error",
                "details": detail,
                "time": round(max_time, 3),
                "memory": max_memory,
                "passed": passed_count,
                "total": total_tests
            }

        if verdict != "OK":
            return {
                "verdict": "Judge Error",
                "details": res["details"] or "Execution failed.",
                "time": round(max_time, 3),
                "memory": max_memory,
                "passed": passed_count,
                "total": total_tests
            }

        expected_out = tc.get("out", "")
        actual_out = res["stdout"]

        if not _outputs_match(actual_out, expected_out):
            if is_sample:
                detail = (
                    f"Failed on sample test {idx}: expected '{expected_out.strip()}', "
                    f"got '{actual_out.strip()}'"
                )
            else:
                detail = f"Wrong Answer on test {idx}"
            return {
                "verdict": "Wrong Answer",
                "details": detail,
                "time": round(max_time, 3),
                "memory": max_memory,
                "passed": passed_count,
                "total": total_tests
            }

        passed_count += 1

    return {
        "verdict": "Accepted",
        "details": f"All {total_tests} test cases passed.",
        "time": round(max_time, 3),
        "memory": max_memory,
        "passed": passed_count,
        "total": total_tests
    }
