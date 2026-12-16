import math
import os
import re
import shutil
import subprocess
import time
from datetime import timedelta
from functools import wraps

import config  # لازم يتعمل import الأول: بيحمّل .env قبل ما judge_engine يقرأ JUDGE_URL
from flask import Flask, jsonify, redirect, render_template, request, send_file, session, url_for

import database as db
import judge_engine
import pdf_generator
import security

try:
    from ai_mentor import run_agent_turn
except ImportError:
    def run_agent_turn(payload: dict) -> dict:
        return {
            "reply": "تأكد من حفظ ملف ai_mentor.py في نفس مجلد المشروع بجانب app.py.",
            "action": "none",
            "target_line": None,
            "questions": [],
            "note_payload": None,
            "engine": "fallback"
        }

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "algocraft-batu-icpc-2026")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)

db.DB_PATH = config.DB_PATH

SUPPORTED_LANGS = {"python", "cpp"}
LANG_ALIASES = {"c++": "cpp", "cxx": "cpp", "py": "python", "python3": "python"}

# كود الخطأ من database.py  ->  (HTTP status, رسالة للمستخدم)
DB_ERRORS = {
    "INVALID_EMAIL": (400, "الإيميل غير صالح."),
    "INVALID_NAME": (400, "الاسم لازم يكون بين 1 و60 حرف."),
    "WEAK_PASSWORD": (400, "كلمة السر لازم تكون 8 حروف على الأقل."),
    "EMAIL_EXISTS": (409, "الإيميل ده مسجّل قبل كده."),
    "GUEST_NOT_FOUND": (404, "حساب الزائر مش موجود."),
    "ALREADY_REGISTERED": (409, "الحساب ده مسجّل بالفعل."),
    "INVALID_CREDENTIALS": (403, "كلمة السر الحالية غلط."),
    "INVALID_DISPLAY_NAME": (400, "الاسم المعروض لازم يكون بين 1 و40 حرف."),
    "INVALID_HANDLE": (400, "الـ handle لازم يكون 3-24 حرف (a-z و0-9 و-)."),
    "HANDLE_EXISTS": (409, "الـ handle ده مستخدم."),
    "INVALID_AVATAR": (400, "الأفاتار غير صالح."),
    "STUDENT_NOT_FOUND": (404, "الطالب مش موجود."),
}


# ───────────────────────── Helpers ─────────────────────────
def api_error(message: str, status: int = 400, **extra):
    return jsonify({"ok": False, "error": message, **extra}), status


def db_error_response(exc: ValueError):
    code = str(exc)
    status, message = DB_ERRORS.get(code, (400, code))
    return api_error(message, status, code=code)


def _student_by_id(student_id):
    conn = db.get_db()
    try:
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    data = dict(row)
    data.pop("password_hash", None)
    data.pop("guest_token", None)
    return data


def _login_session(student_id):
    session.clear()
    session["student_id"] = student_id
    session.permanent = True


def current_student(create_guest: bool = False):
    """الطالب الحالي من الـ session، أو من توكن الزائر (Authorization: Bearer / X-Guest-Token)."""
    sid = session.get("student_id")
    if sid:
        student = _student_by_id(sid)
        if student:
            return student
        session.pop("student_id", None)

    token = request.headers.get("X-Guest-Token", "")
    auth = request.headers.get("Authorization", "")
    if not token and auth.lower().startswith("bearer "):
        token = auth[7:].strip()
    if token:
        student = db.get_student_by_token(token)
        if student:
            _login_session(student["id"])
            return student

    if create_guest:
        guest = db.create_guest()
        _login_session(guest["student"]["id"])
        return guest["student"]
    return None


def login_required(create_guest: bool = False):
    """create_guest=True: لو مفيش جلسة، بنفتح حساب زائر تلقائياً (للتشغيل والتسليم)."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            student = current_student(create_guest=create_guest)
            if not student:
                return api_error("لازم تسجّل دخول أو تدخل كزائر الأول.", 401)
            return fn(student, *args, **kwargs)
        return wrapper
    return decorator


def _slug(text) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def resolve_problem(raw):
    """problem_id رقمي، أو slug من عنوان المسألة (مثال: two-sum)."""
    if raw is None or isinstance(raw, bool) or str(raw).strip() == "":
        return None
    try:
        return db.get_problem_by_id(int(raw))
    except (TypeError, ValueError):
        pass
    slug = _slug(raw)
    conn = db.get_db()
    try:
        rows = conn.execute("SELECT id, title FROM problems").fetchall()
    finally:
        conn.close()
    for row in rows:
        if _slug(row["title"]) == slug:
            return db.get_problem_by_id(row["id"])
    return None


def public_problem(problem: dict) -> dict:
    """بيشيل الـ test cases المخفية قبل ما نبعت المسألة للمتصفح."""
    data = dict(problem)
    data.pop("test_cases", None)
    return data


def normalize_language(raw) -> str:
    lang = str(raw or "cpp").strip().lower()
    return LANG_ALIASES.get(lang, lang)


# ───────────────────────── Docker sandbox ─────────────────────────
_docker_state = {"checked_at": -1e9, "ok": False}


def docker_available() -> bool:
    if os.environ.get("SANDBOX_MODE", "auto").strip().lower() == "off":
        return False
    now = time.monotonic()
    if now - _docker_state["checked_at"] < 60:
        return _docker_state["ok"]
    ok = False
    if shutil.which("docker"):
        try:
            ok = subprocess.run(["docker", "info"], capture_output=True, timeout=4).returncode == 0
        except Exception:
            ok = False
    _docker_state.update(checked_at=now, ok=ok)
    return ok


def build_runner(time_limit: float, memory_mb: int):
    """runner لـ judge_engine بيشغّل جوه Docker (security.run_sandboxed). None = استخدم Judge0/المحلي."""
    if not docker_available():
        return None
    limit = max(1, math.ceil(time_limit or 2))
    mem = max(64, int(memory_mb or 128))

    def runner(code, language, stdin_data):
        res = security.run_sandboxed(code, language, stdin_data, time_limit=limit, mem_mb=mem)
        status, out = res.get("status"), res.get("output", "")
        if status == "ok":
            if language == "python" and "Traceback (most recent call last)" in out:
                last = out.strip().splitlines()[-1] if out.strip() else "Runtime error"
                return {"verdict": "Runtime Error", "details": last[:300]}
            return {"verdict": "OK", "stdout": out}
        if status == "compile_error":
            return {"verdict": "Compilation Error", "details": out[:300]}
        if status == "timeout":
            return {"verdict": "Time Limit Exceeded", "details": "Time limit exceeded"}
        if status == "sandbox_error":
            # مشكلة في Docker نفسه (مش في كود الطالب): نكمل على المحرك العادي. الكود عدّى check_code_safety.
            return judge_engine.execute_single(code, language, stdin_data, time_limit=float(limit))
        return {"verdict": "Judge Error", "details": out[:300] or "Execution rejected."}

    return runner


# ───────────────────────── Pages ─────────────────────────
@app.route("/")
def index_page():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")


@app.route("/arena")
def arena_page():
    return render_template("arena.html")


@app.route("/notebook")
def notebook_page():
    return render_template("notebook.html")


@app.route("/logout")
def logout_page():
    session.clear()
    return redirect(url_for("index_page"))


# ───────────────────────── Accounts ─────────────────────────
@app.route("/api/guest", methods=["POST"])
def api_guest():
    existing = current_student()
    if existing:
        return jsonify({"ok": True, "student": existing, "reused": True})
    guest = db.create_guest()
    _login_session(guest["student"]["id"])
    return jsonify({"ok": True, "student": guest["student"], "token": guest["token"]}), 201


@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    current = current_student()
    guest_id = current["id"] if current and current.get("is_guest") else None
    try:
        student = db.register_user(
            data.get("email"), data.get("name"), data.get("password"),
            guest_student_id=guest_id
        )
    except ValueError as exc:
        return db_error_response(exc)
    _login_session(student["id"])
    return jsonify({"ok": True, "student": student, "upgraded_guest": guest_id is not None}), 201


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    student = db.authenticate(data.get("email"), data.get("password"))
    if not student:
        # رسالة موحدة: متفرّقش بين إيميل غلط / باسورد غلط / حساب مقفول
        return api_error("الإيميل أو كلمة السر غلط، أو الحساب مقفول مؤقتاً.", 401)
    _login_session(student["id"])
    return jsonify({"ok": True, "student": student})


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/me", methods=["GET"])
@login_required()
def api_me(student):
    return jsonify({"ok": True, "profile": db.get_profile(student["id"])})


@app.route("/api/profile", methods=["PATCH", "POST"])
@login_required()
def api_update_profile(student):
    data = request.get_json(silent=True) or {}
    try:
        updated = db.update_profile(
            student["id"],
            display_name=data.get("display_name"),
            handle=data.get("handle"),
            avatar=data.get("avatar"),
        )
    except ValueError as exc:
        return db_error_response(exc)
    return jsonify({"ok": True, "student": updated})


@app.route("/api/profile/<handle>", methods=["GET"])
def api_public_profile(handle):
    profile = db.get_public_profile(handle)
    if not profile:
        return api_error("المستخدم مش موجود.", 404)
    return jsonify({"ok": True, "profile": profile})


@app.route("/api/account/password", methods=["POST"])
@login_required()
def api_change_password(student):
    data = request.get_json(silent=True) or {}
    try:
        db.change_password(student["id"], data.get("old_password"), data.get("new_password"))
    except ValueError as exc:
        return db_error_response(exc)
    return jsonify({"ok": True})


@app.route("/api/account", methods=["DELETE"])
@login_required()
def api_delete_account(student):
    db.delete_account(student["id"])
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/progress/reset", methods=["POST"])
@login_required()
def api_reset_progress(student):
    return jsonify({"ok": True, **db.reset_student_progress(student["id"])})


# ───────────────────────── Problems ─────────────────────────
@app.route("/api/next-problem", methods=["GET"])
@login_required(create_guest=True)
def api_next_problem(student):
    if request.args.get("keep") == "1" and session.get("current_problem_id"):
        current = db.get_problem_by_id(session["current_problem_id"])
        if current:
            return jsonify({"ok": True, "student": student, "problem": public_problem(current)})
    result = db.get_next_problem(student["id"])
    if not result or not result.get("problem"):
        return api_error("مفيش مسائل في قاعدة البيانات. شغّل seed_problems.py الأول.", 404)
    session["current_problem_id"] = result["problem"]["id"]
    return jsonify({"ok": True, "student": result["student"], "problem": public_problem(result["problem"])})


@app.route("/api/problem/<problem_id>", methods=["GET"])
@login_required(create_guest=True)
def api_get_problem(student, problem_id):
    problem = resolve_problem(problem_id)
    if not problem:
        return api_error("المسألة مش موجودة.", 404)
    session["current_problem_id"] = problem["id"]
    return jsonify({"ok": True, "problem": public_problem(problem)})


@app.route("/api/stats", methods=["GET"])
@login_required()
def api_stats(student):
    return jsonify({"ok": True, "stats": db.get_student_stats(student["id"])})


# ───────────────────────── Run / Submit ─────────────────────────
def _prepare_execution(student, data):
    """بيجهّز (code, lang, problem) أو بيرجّع response جاهز لو فيه خطأ/حظر."""
    code = data.get("code", "")
    if not isinstance(code, str):
        return None, api_error("الكود لازم يكون نص.", 400)

    lang = normalize_language(data.get("language") or data.get("lang"))
    if lang not in SUPPORTED_LANGS:
        return None, (jsonify({
            "status": "Unsupported Language",
            "verdict": "Unsupported Language",
            "passed": False,
            "output": "Only C++ and Python are supported.",
            "details": "Only C++ and Python are supported.",
            "time": 0.0, "memory": 0, "tests_passed": 0, "tests_total": 0,
        }), 200)

    raw_pid = data.get("problem_id")
    if raw_pid in (None, ""):
        raw_pid = session.get("current_problem_id")
    if raw_pid in (None, ""):
        return None, api_error("حدد problem_id (أو اطلب /api/next-problem الأول).", 400)
    problem = resolve_problem(raw_pid)
    if not problem:
        return None, api_error(f"المسألة `{raw_pid}` مش موجودة في قاعدة البيانات.", 404)
    session["current_problem_id"] = problem["id"]

    safety = security.check_code_safety(code, lang)
    if not safety.get("is_safe"):
        reason = safety.get("reason", "Blocked by security shield.")
        return None, (jsonify({
            "status": "Security Blocked",
            "verdict": "Security Blocked",
            "passed": False,
            "output": reason,
            "details": reason,
            "stdout": "",
            "stderr": reason,
            "time": 0.0, "memory": 0, "tests_passed": 0, "tests_total": 0,
        }), 200)

    return (code, lang, problem), None


def _judge(code, lang, problem, mode):
    tests = db.get_test_cases(problem["id"])
    time_limit = float(problem.get("time_limit") or config.DEFAULT_TIME_LIMIT)
    memory_mb = int(problem.get("memory_limit") or config.DEFAULT_MEMORY_LIMIT)
    runner = build_runner(time_limit, memory_mb)
    return judge_engine.evaluate_code(
        code, lang, tests, mode=mode, time_limit=time_limit, runner=runner
    )


def _result_payload(result: dict) -> dict:
    verdict = result.get("verdict", "Judge Error")
    details = result.get("details", "")
    return {
        "status": verdict,
        "verdict": verdict,
        "passed": verdict == "Accepted",
        "output": details,
        "details": details,
        "time": result.get("time", 0.0),
        "memory": result.get("memory", 0),
        "tests_passed": result.get("passed", 0),
        "tests_total": result.get("total", 0),
    }


@app.route("/api/run", methods=["POST"])
@login_required(create_guest=True)
def api_run_code(student):
    data = request.get_json(silent=True) or {}
    prepared, early = _prepare_execution(student, data)
    if early:
        return early
    code, lang, problem = prepared
    result = _judge(code, lang, problem, mode="run")
    return jsonify(_result_payload(result))


@app.route("/api/submit", methods=["POST"])
@login_required(create_guest=True)
def api_submit_code(student):
    data = request.get_json(silent=True) or {}
    prepared, early = _prepare_execution(student, data)
    if early:
        return early
    code, lang, problem = prepared
    result = _judge(code, lang, problem, mode="submit")
    payload = _result_payload(result)

    verdict = payload["verdict"]
    db.record_submission(student["id"], problem["id"], code, lang, verdict)
    update = db.update_after_submission(student["id"], problem["id"], verdict)
    if update:
        updated = update["student"]
        payload.update({
            "rating": updated["current_rating"],
            "rating_changed": update["rating_changed"],
            "locked_now": update["locked_now"],
            "unlocked_now": update["unlocked_now"],
            "locked_topic": updated["locked_topic"],
            "remedial_solved": updated["remedial_solved"],
        })
    return jsonify(payload)


# ───────────────────────── Notes / Library ─────────────────────────
@app.route("/api/notes", methods=["GET"])
@login_required()
def api_get_notes(student):
    return jsonify({"ok": True, "notes": db.get_notes(student["id"])})


@app.route("/api/notes", methods=["POST"])
@login_required()
def api_add_note(student):
    data = request.get_json(silent=True) or {}
    title = data.get("problem_title") or data.get("problem") or "General"
    topic = data.get("topic") or data.get("tag") or "General"
    trick = data.get("trick_note") or data.get("trick") or data.get("note")
    if not trick or not str(trick).strip():
        return api_error("نص الملاحظة مطلوب.", 400)
    note = db.add_note(student["id"], title, topic, trick)
    return jsonify({"ok": True, "note": note}), 201


@app.route("/api/notes/<int:note_id>", methods=["DELETE"])
@login_required()
def api_delete_note(student, note_id):
    if not db.delete_note(note_id, student["id"]):
        return api_error("الملاحظة مش موجودة.", 404)
    return jsonify({"ok": True})


@app.route("/api/notes/import", methods=["POST"])
@login_required()
def api_import_notes(student):
    data = request.get_json(silent=True) or {}
    notes = data.get("notes")
    if not isinstance(notes, list):
        return api_error("notes لازم تكون قائمة.", 400)
    return jsonify({"ok": True, "imported": db.import_notes(student["id"], notes)})


@app.route("/api/library", methods=["GET"])
@login_required()
def api_library(student):
    return jsonify({"ok": True, "library": db.get_library(student["id"])})


@app.route("/api/solutions/<int:problem_id>", methods=["GET"])
@login_required()
def api_solution(student, problem_id):
    solution = db.get_solution(student["id"], problem_id)
    if not solution:
        return api_error("مفيش حل مقبول للمسألة دي.", 404)
    return jsonify({"ok": True, "solution": solution})


@app.route("/api/bookmarks/<int:problem_id>", methods=["POST", "DELETE"])
@login_required()
def api_bookmark(student, problem_id):
    if request.method == "POST":
        if not db.get_problem_by_id(problem_id):
            return api_error("المسألة مش موجودة.", 404)
        db.add_bookmark(student["id"], problem_id)
        return jsonify({"ok": True, "bookmarked": True}), 201
    db.remove_bookmark(student["id"], problem_id)
    return jsonify({"ok": True, "bookmarked": False})


# ───────────────────────── AI ─────────────────────────
@app.route("/api/ai", methods=["POST"])
@app.route("/api/ai/<action>", methods=["POST"])
def api_ai_mentor(action=None):
    data = request.get_json(silent=True) or {}
    act = action or data.get("action") or "breakdown"
    code = data.get("code", "")

    if act == "breakdown":
        msg = (
            "تفصيص المسألة (بدون حرق الحل):\n"
            "1. المدخلات: مصفوفة أرقام nums وقيمة مستهدفة target.\n"
            "2. المطلوب: إرجاع رقمي الفهرسين (0-based indices) لعنصرين مجموعهما يساوي target.\n"
            "3. الفكرة الذكية: بدل ما تجرب كل زوجين بحلقتين O(N^2)، اسأل نفسك عند كل رقم x: هل شفت الرقم (target - x) قبل كده؟"
        )
    elif act == "edge-cases":
        msg = (
            "حالات حدية (Edge Cases) لازم تختبر كودك عليها:\n"
            "• تكرار نفس الرقم مرتين: nums = [3, 3], target = 6 -> الناتج المتوقع: 0 1 (لا تستخدم نفس الفهرس مرتين).\n"
            "• أعداد سالبة وصفر: nums = [-3, 4, 3, 90], target = 0 -> الناتج المتوقع: 0 2.\n"
            "• الحل في آخر عنصرين بالمصفوفة."
        )
    else:
        nested = len(re.findall(r"\b(for|while)\b", code)) >= 2
        msg = (
            "تحليل الخطأ المحتمل:\n"
            + (
                "• كودك يستخدم حلقتين متداخلتين O(N^2)، وده بيسبب بطء مع المصفوفات الكبيرة. جرب تخزين كل عنصر في HashMap/unordered_map/dict أثناء المرور الواحد."
                if nested else
                "• تأكد من عدم استخدام نفس العنصر مرتين (i != j) ومن طباعة الفهرسين مفصولين بمسافة."
            )
        )

    return jsonify({"response": msg, "reply": msg, "hint": msg, "content": msg})


@app.route("/api/agent", methods=["POST"])
def ai_agent_endpoint():
    payload = request.get_json(silent=True) or {}
    result = run_agent_turn(payload)
    return jsonify(result)


# ───────────────────────── PDF ─────────────────────────
@app.route("/api/generate-pdf", methods=["POST"])
def api_generate_pdf():
    data = request.get_json(silent=True) or {}
    student = current_student()

    try:
        if student:
            # مسجّل/زائر: الاسم والتقييم والملاحظات كلها من الداتابيز (مش من الـ request)
            pdf_buffer = pdf_generator.build_competition_pdf(student_id=student["id"])
        else:
            pdf_buffer = pdf_generator.build_competition_pdf(
                student_name=data.get("student_name"),
                rating=data.get("rating"),
                notes=data.get("notes") if isinstance(data.get("notes"), list) else [],
            )
    except ValueError as exc:
        return db_error_response(exc)

    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="AlgoCraft_BATU_ICPC_Reference.pdf",
    )


# ───────────────────────── Bootstrap ─────────────────────────
def bootstrap():
    """ينشئ الجداول، ولو جدول المسائل فاضي بيعمله seed."""
    db.init_db()
    conn = db.get_db()
    try:
        empty = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0] == 0
    finally:
        conn.close()
    if empty:
        import seed_problems
        seed_problems.seed(extra_limit=0, show_report=False)


bootstrap()


if __name__ == "__main__":
    print("ALGOCRAFT Server running on http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
