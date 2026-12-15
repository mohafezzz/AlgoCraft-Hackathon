import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

from database import DatabaseManager
from ai_mentor import AIMentor
from judge_engine import JudgeEngine
from security import SecurityGuard
from pdf_generator import PDFExporter

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "algocraft_batu_secret_2026")

UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB max

db = DatabaseManager()
mentor = AIMentor()

# إنشاء حساب تجريبي تلقائي لو قاعدة البيانات فاضية عشان تقدر تدخل فوراً
def ensure_demo_user():
    if not db.get_user_by_username("batu_student"):
        db.create_user(
            username="batu_student",
            password_hash=generate_password_hash("123456"),
            full_name="BATU Developer",
            level="Level 1 - IT"
        )

ensure_demo_user()

# ================= PAGES ROUTES =================

@app.route("/")
def index():
    user = None
    if "user_id" in session:
        user = db.get_user_by_id(session["user_id"])
    return render_template("index.html", user=user)

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("index"))
    user = db.get_user_by_id(session["user_id"])
    stats = db.get_user_stats(session["user_id"])
    return render_template("dashboard.html", user=user, stats=stats)

@app.route("/arena")
def arena():
    if "user_id" not in session:
        return redirect(url_for("index"))
    user = db.get_user_by_id(session["user_id"])
    return render_template("arena.html", user=user)

@app.route("/notebook")
def notebook():
    if "user_id" not in session:
        return redirect(url_for("index"))
    user = db.get_user_by_id(session["user_id"])
    notes = db.get_user_notes(session["user_id"])
    return render_template("notebook.html", user=user, notes=notes)

# ================= AUTH API =================

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.json or {}
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    user = db.get_user_by_username(username)
    if user and check_password_hash(user["password_hash"], password):
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return jsonify({"status": "success", "redirect": "/dashboard"})
    return jsonify({"status": "error", "message": "Invalid username or password"}), 401

@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.json or {}
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    full_name = data.get("full_name", username).strip()

    if not username or not password:
        return jsonify({"status": "error", "message": "Username and password required"}), 400

    if db.get_user_by_username(username):
        return jsonify({"status": "error", "message": "Username already exists"}), 400

    user_id = db.create_user(username, generate_password_hash(password), full_name)
    session["user_id"] = user_id
    session["username"] = username
    return jsonify({"status": "success", "redirect": "/dashboard"})

@app.route("/api/demo_login", methods=["POST"])
def api_demo_login():
    user = db.get_user_by_username("batu_student")
    if user:
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return jsonify({"status": "success", "redirect": "/dashboard"})
    return jsonify({"status": "error"}), 500

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

# ================= CORE AI & JUDGE API =================

@app.route("/api/solve", methods=["POST"])
def api_solve():
    text_prompt = request.form.get("problem_text", "")
    language = request.form.get("language", "Arabic")
    image_url = None
    saved_path = None

    if "problem_image" in request.files:
        file = request.files["problem_image"]
        if file and file.filename:
            filename = secure_filename(f"{datetime.now().timestamp()}_{file.filename}")
            saved_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(saved_path)
            image_url = f"/static/uploads/{filename}"

    solution = mentor.analyze_and_solve(text_prompt, saved_path, language)
    solution["uploaded_image"] = image_url

    if "user_id" in session:
        topic = solution.get("topic", "General")
        db.log_performance(session["user_id"], topic, is_solved=False)

    return jsonify(solution)

@app.route("/api/generate_problem", methods=["POST"])
def api_generate_problem():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.json or {}
    topic = data.get("topic", "Arrays")
    difficulty = data.get("difficulty", "Easy")
    language = data.get("language", "English")

    stats = db.get_user_stats(session["user_id"])
    weakness = stats.get("weakest_topic", "General")

    prob_data = mentor.generate_problem(topic, difficulty, weakness, language)
    prob_id = db.save_problem(
        title=prob_data.get("title", "Untitled"),
        topic=prob_data.get("topic", topic),
        difficulty=prob_data.get("difficulty", difficulty),
        description=prob_data.get("description", ""),
        starter_code=prob_data.get("starter_code", ""),
        test_cases=json.dumps(prob_data.get("test_cases", []))
    )
    prob_data["id"] = prob_id
    return jsonify(prob_data)

@app.route("/api/submit", methods=["POST"])
def api_submit():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.json or {}
    problem_id = data.get("problem_id")
    code = data.get("code", "")
    language = data.get("language", "python")

    test_cases = []
    topic = "General"

    if problem_id:
        prob = db.get_problem(problem_id)
        if prob:
            topic = prob.get("topic", "General")
            try:
                test_cases = json.loads(prob.get("test_cases", "[]"))
            except Exception:
                test_cases = []

    result = JudgeEngine.run_test_cases(code, language, test_cases)

    if problem_id:
        db.save_submission(
            user_id=session["user_id"],
            problem_id=problem_id,
            code=code,
            language=language,
            status=result.get("status", "ERROR")
        )

    if result.get("status") == "ACCEPTED":
        db.log_performance(session["user_id"], topic, is_solved=True)
        db.add_xp(session["user_id"], 50)
    else:
        db.log_performance(session["user_id"], topic, is_solved=False)

    return jsonify(result)

@app.route("/api/review", methods=["POST"])
def api_review():
    data = request.json or {}
    code = data.get("code", "")
    language = data.get("language", "python")
    context = data.get("context", "")
    review = mentor.review_code(code, language, context)
    return jsonify(review)

# ================= NOTES & PDF EXPORT =================

@app.route("/api/notes", methods=["GET", "POST", "DELETE"])
def api_notes():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]

    if request.method == "POST":
        data = request.json or {}
        db.add_note(
            user_id=user_id,
            title=data.get("title", "Untitled Note"),
            content=data.get("content", ""),
            topic=data.get("topic", "General"),
            code_snippet=data.get("code_snippet", "")
        )
        return jsonify({"status": "saved"})

    elif request.method == "DELETE":
        note_id = request.args.get("id")
        if note_id:
            db.delete_note(note_id, user_id)
        return jsonify({"status": "deleted"})

    notes = db.get_user_notes(user_id)
    return jsonify(notes)

@app.route("/api/export_pdf")
def api_export_pdf():
    if "user_id" not in session:
        return redirect(url_for("index"))

    user = db.get_user_by_id(session["user_id"])
    notes = db.get_user_notes(session["user_id"])
    pdf_path = PDFExporter.generate_study_guide(user, notes)
    return send_file(pdf_path, as_attachment=True, download_name="AlgoCraft_Study_Notes.pdf")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
