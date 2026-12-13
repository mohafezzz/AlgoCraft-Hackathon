import subprocess
import sys
import tempfile
import os
import requests

JUDGE0_URL = "https://ce.judge0.com/submissions?base64_encoded=false&wait=true"

LANG_IDS = {
    "cpp": 54,     # C++ (GCC 9.2.0)
    "python": 71   # Python 3
}


def run_local_fallback(code: str, language: str, stdin_data: str):
    if language != "python":
        return None
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code)
        tmp_path = f.name
    try:
        proc = subprocess.run(
            [sys.executable, tmp_path],
            input=stdin_data,
            capture_output=True,
            text=True,
            timeout=3
        )
        if proc.returncode != 0:
            return {"verdict": "Runtime Error", "details": proc.stderr.strip()}
        return {"verdict": "OK", "stdout": proc.stdout.strip()}
    except subprocess.TimeoutExpired:
        return {"verdict": "Time Limit Exceeded", "details": "Execution exceeded 3 seconds"}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def evaluate_code(code: str, language: str, test_cases: list) -> dict:
    if language not in LANG_IDS:
        return {"verdict": "Unsupported Language", "details": "Only C++ and Python are supported."}

    lang_id = LANG_IDS[language]

    for idx, tc in enumerate(test_cases, start=1):
        payload = {
            "source_code": code,
            "language_id": lang_id,
            "stdin": tc["in"],
            "cpu_time_limit": 3.0
        }

        actual_out = None
        try:
            res = requests.post(JUDGE0_URL, json=payload, timeout=8)
            data = res.json()
            status_id = data.get("status", {}).get("id", 0)

            if status_id == 6:
                compile_err = (data.get("compile_output") or "").strip()[:300]
                return {"verdict": "Compilation Error", "details": compile_err}
            if status_id == 5:
                return {"verdict": "Time Limit Exceeded", "details": f"Time limit exceeded on test {idx}"}
            if status_id in range(7, 13):
                return {"verdict": "Runtime Error", "details": (data.get("stderr") or "Runtime error").strip()}

            actual_out = (data.get("stdout") or "").strip()
        except Exception:
            fallback = run_local_fallback(code, language, tc["in"])
            if not fallback:
                return {"verdict": "Judge Error", "details": "Remote sandbox unreachable."}
            if fallback["verdict"] != "OK":
                return fallback
            actual_out = fallback["stdout"]

        expected_out = tc["out"].strip()
        if actual_out != expected_out:
            return {
                "verdict": "Wrong Answer",
                "details": f"Failed on test {idx}: expected '{expected_out}', got '{actual_out}'"
            }

    return {"verdict": "Accepted", "details": "All test cases passed."}
