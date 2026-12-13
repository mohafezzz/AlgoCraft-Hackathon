import json
import time
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from database import get_db, init_db
from judge_engine import evaluate_code
from security import check_code_safety, sanitize_for_ai

app = Flask(__name__)
CORS(app)

last_submit_time = {}

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    name = data.get("name", "Student").strip()

    if not email:
        return jsonify({"error": "Email is required"}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE email = ?", (email,))
    student = cur.fetchone()

    if not student:
        cur.execute(
            "INSERT INTO students (email, name, current_rating) VALUES (?, ?, 800)",
            (email, name)
        )
        conn.commit()
        cur.execute("SELECT * FROM students WHERE email = ?", (email,))
        student = cur.fetchone()

    conn.close()
    return jsonify(dict(student))

@app.route("/api/problem/<email>", methods=["GET"])
def get_next_problem(email):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM students WHERE email = ?", (email.lower(),))
    student = cur.fetchone()
    if not student:
        conn.close()
        return jsonify({"error": "Student not found"}), 404

    cur.execute(
        "SELECT DISTINCT problem_id FROM submissions WHERE student_id = ? AND verdict = 'Accepted'",
        (student["id"],)
    )
    solved_ids = [row["problem_id"] for row in cur.fetchall()]

    query = "SELECT * FROM problems WHERE 1=1"
    params = []

    if student["locked_topic"]:
        query += " AND topic = ?"
        params.append(student["locked_topic"])
    else:
        query += " AND rating = ?"
        params.append(student["current_rating"])

    if solved_ids:
        placeholders = ",".join("?" * len(solved_ids))
        query += f" AND id NOT IN ({placeholders})"
        params.extend(solved_ids)

    query += " LIMIT 1"
    cur.execute(query, params)
    prob = cur.fetchone()

    if not prob:
        cur.execute("SELECT * FROM problems WHERE rating = ? LIMIT 1", (student["current_rating"],))
        prob = cur.fetchone()

    conn.close()

    if not prob:
        return jsonify({"message": "No problems available"}), 404

    prob_dict = dict(prob)
    prob_dict.pop("test_cases", None)

    return jsonify({
        "student": dict(student),
        "problem": prob_dict
    })

@app.route("/api/submit", methods=["POST"])
def submit_code():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    problem_id = data.get("problem_id")
    code = data.get("code", "")
    language = data.get("language", "cpp")

    now = time.time()
    if email in last_submit_time and now - last_submit_time[email] < 3:
        return jsonify({"error": "Too many requests, wait a moment."}), 429
    last_submit_time[email] = now

    if not email or not problem_id or not code.strip():
        return jsonify({"error": "Missing required fields"}), 400

    # 🛡️ خط الدفاع الأول (DevSec): فحص الكود قبل التنفيذ
    safety = check_code_safety(code)
    if not safety["is_safe"]:
        return jsonify({"status": "Blocked", "error": safety["reason"]}), 400

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM students WHERE email = ?", (email,))
    student = cur.fetchone()
    cur.execute("SELECT * FROM problems WHERE id = ?", (problem_id,))
    problem = cur.fetchone()

    if not student or not problem:
        conn.close()
        return jsonify({"error": "Invalid student or problem"}), 404

    test_cases = json.loads(problem["test_cases"])
    result = evaluate_code(code, language, test_cases)
    verdict = result["verdict"]

    cur.execute(
        "INSERT INTO submissions (student_id, problem_id, code, language, verdict) VALUES (?, ?, ?, ?, ?)",
        (student["id"], problem["id"], code, language, verdict)
    )

    new_rating = student["current_rating"]
    locked_topic = student["locked_topic"]
    remedial_solved = student["remedial_solved"]
    coach_msg = ""

    # تغليف الكود بأمان جاهز للربط مع AI عمرو
    safe_code_for_ai = sanitize_for_ai(code)

    if verdict == "Accepted":
        if locked_topic and problem["topic"] == locked_topic:
            remedial_solved += 1
            if remedial_solved >= 2:
                locked_topic = None
                remedial_solved = 0
                coach_msg = f"Great job! You mastered {problem['topic']} and unlocked your regular path."
            else:
                coach_msg = f"Nice! Solve {2 - remedial_solved} more {locked_topic} problem(s) to unlock progression."
        else:
            new_rating = min(1100, new_rating + 100)
            coach_msg = f"Accepted! Rating increased to {new_rating}."
    else:
        cur.execute("""
            SELECT s.verdict FROM submissions s
            JOIN problems p ON s.problem_id = p.id
            WHERE s.student_id = ? AND p.topic = ?
            ORDER BY s.id DESC LIMIT 2
        """, (student["id"], problem["topic"]))
        recent = [r["verdict"] for r in cur.fetchall()]

        if len(recent) == 2 and all(v != "Accepted" for v in recent):
            locked_topic = problem["topic"]
            remedial_solved = 0
            new_rating = max(800, new_rating - 100)
            coach_msg = f"2 consecutive fails in {locked_topic}. Level locked for remedial practice."
        else:
            coach_msg = f"{verdict}. Check your logic and edge cases."

    cur.execute("""
        UPDATE students
        SET current_rating = ?, locked_topic = ?, remedial_solved = ?
        WHERE id = ?
    """, (new_rating, locked_topic, remedial_solved, student["id"]))

    conn.commit()
    conn.close()

    return jsonify({
        "verdict": verdict,
        "details": result["details"],
        "coach_message": coach_msg,
        "current_rating": new_rating,
        "locked_topic": locked_topic,
        "remedial_solved": remedial_solved
    })

@app.route("/api/notes", methods=["POST"])
def add_note():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    problem_title = data.get("problem_title", "").strip()
    topic = data.get("topic", "General").strip()
    trick_note = data.get("trick_note", "").strip()

    if not email or not trick_note:
        return jsonify({"error": "Email and note are required"}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM students WHERE email = ?", (email,))
    student = cur.fetchone()
    if not student:
        conn.close()
        return jsonify({"error": "Student not found"}), 404

    cur.execute(
        "INSERT INTO notes (student_id, problem_title, topic, trick_note) VALUES (?, ?, ?, ?)",
        (student["id"], problem_title, topic, trick_note)
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "saved"})

@app.route("/api/notes/<email>", methods=["GET"])
def get_notes(email):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM students WHERE email = ?", (email.lower(),))
    student = cur.fetchone()
    if not student:
        conn.close()
        return jsonify([])

    cur.execute(
        "SELECT problem_title, topic, trick_note, created_at FROM notes WHERE student_id = ? ORDER BY id DESC",
        (student["id"],)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
