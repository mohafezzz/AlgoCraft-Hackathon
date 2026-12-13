import json
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from security import check_code_safety, sanitize_for_ai
from database import get_db, init_db
from judge_engine import evaluate_code

app = Flask(__name__)
CORS(app)

# تهيئة قاعدة البيانات والتأكد من وجود طالب تجريبي للاختبار
init_db()


def get_or_create_demo_student():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE id = 1")
    student = cur.fetchone()
    if not student:
        cur.execute(
            "INSERT INTO students (id, email, name, current_rating) VALUES (1, 'student@algocraft.com', 'بطل AlgoCraft', 800)"
        )
        conn.commit()
        cur.execute("SELECT * FROM students WHERE id = 1")
        student = cur.fetchone()
    conn.close()
    return dict(student)


# ==========================================
# 1. الصفحات وروابط جلب البيانات (GET)
# ==========================================


@app.route("/")
def home():
    student = get_or_create_demo_student()
    conn = get_db()
    cur = conn.cursor()

    # منطق التدريب التكيفي: لو الطالب مقفول على موضوع معين (locked_topic) بنجيبله مسائل منه
    if student["locked_topic"]:
        cur.execute(
            "SELECT * FROM problems WHERE topic = ? ORDER BY rating ASC",
            (student["locked_topic"],),
        )
    else:
        cur.execute(
            "SELECT * FROM problems WHERE rating <= ? ORDER BY rating ASC",
            (student["current_rating"],),
        )

    problems = [dict(row) for row in cur.fetchall()]
    conn.close()
    return render_template("index.html", problems=problems, student=student)


@app.route("/api/problems", methods=["GET"])
def api_get_problems():
    """رابط API عشان واجهة عمرو تجيب المسائل ومستوى الطالب كـ JSON"""
    student = get_or_create_demo_student()
    conn = get_db()
    cur = conn.cursor()

    if student["locked_topic"]:
        cur.execute(
            "SELECT id, title, topic, rating, description, input_desc, output_desc, sample_input, sample_output FROM problems WHERE topic = ?",
            (student["locked_topic"],),
        )
    else:
        cur.execute(
            "SELECT id, title, topic, rating, description, input_desc, output_desc, sample_input, sample_output FROM problems WHERE rating <= ?",
            (student["current_rating"],),
        )

    problems = [dict(row) for row in cur.fetchall()]
    conn.close()
    return jsonify({"student": student, "problems": problems})


@app.route("/api/notes", methods=["GET"])
def api_get_notes():
    """جلب ملاحظات والتريكات اللي الطالب اتعلمها"""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM notes WHERE student_id = 1 ORDER BY created_at DESC")
    notes = [dict(row) for row in cur.fetchall()]
    conn.close()
    return jsonify({"notes": notes})


# ==========================================
# 2. إرسال الكود والتصحيح والذكاء الاصطناعي (POST)
# ==========================================


@app.route("/submit", methods=["POST"])
def submit_code():
    data = request.json
    student_code = data.get("code", "")
    language = data.get("language", "python").lower()
    problem_id = data.get("problem_id", 1)

    # 1. خط الدفاع الأول (DevSec): فحص الأمان قبل تشغيل أي كود
    safety = check_code_safety(student_code)
    if not safety["is_safe"]:
        return jsonify({"status": "Blocked", "message": safety["reason"]}), 400

    # 2. جلب بيانات المسألة والـ Test Cases من داتابيز كيرو
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM problems WHERE id = ?", (problem_id,))
    problem = cur.fetchone()

    if not problem:
        conn.close()
        return jsonify({"status": "Error", "message": "المسألة غير موجودة"}), 404

    test_cases = json.loads(problem["test_cases"])

    # 3. تشغيل محرك التصحيح الحقيقي بتاع كيرو (Judge0 + Local Fallback)
    judge_result = evaluate_code(student_code, language, test_cases)
    verdict = judge_result["verdict"]

    # 4. تسجيل المحاولة في جدول submissions
    cur.execute(
        "INSERT INTO submissions (student_id, problem_id, code, language, verdict) VALUES (?, ?, ?, ?, ?)",
        (1, problem_id, student_code, language, verdict),
    )

    # 5. تحديث مستوى الطالب (Adaptive Learning) وتجهيز رد الـ AI Mentor
    student = get_or_create_demo_student()
    safe_code_for_ai = sanitize_for_ai(student_code)  # تغليف الكود بأمان لملف عمرو

    if verdict == "Accepted":
        # لو كان بيتدرب على موضوع مقفول، نزود عداد الحل العلاجي، ولو حل 2 نفتحله باقي المواضيع
        if student["locked_topic"] == problem["topic"]:
            new_remedial = student["remedial_solved"] + 1
            if new_remedial >= 2:
                cur.execute(
                    "UPDATE students SET locked_topic = NULL, remedial_solved = 0, current_rating = current_rating + 100 WHERE id = 1"
                )
            else:
                cur.execute(
                    "UPDATE students SET remedial_solved = ? WHERE id = 1",
                    (new_remedial,),
                )
        else:
            # رفع تقييم الطالب 100 نقطة (بحد أقصى 1100 حسب المسائل المتاحة)
            new_rating = min(1100, student["current_rating"] + 100)
            cur.execute(
                "UPDATE students SET current_rating = ? WHERE id = 1", (new_rating,)
            )

        # هنا هنربط دالة توليد التريكة من ملف عمرو (ai_mentor.py)
        trick_note = f"في مسائل {problem['topic']} مثل ({problem['title']}): راجع شروط الحدود (Edge Cases) وطريقة قراءة المدخلات بدقة."
        cur.execute(
            "INSERT INTO notes (student_id, problem_title, topic, trick_note) VALUES (?, ?, ?, ?)",
            (1, problem["title"], problem["topic"], trick_note),
        )
        ai_hint = f"عاش يا بطل! كودك عدى كل الاختبارات. تم إضافة تريكة جديدة لمفكرتك!"
    else:
        # لو غلط، نقفل الطالب على الموضوع ده عشان يتدرب عليه أكتر
        cur.execute(
            "UPDATE students SET locked_topic = ?, remedial_solved = 0 WHERE id = 1",
            (problem["topic"],),
        )
        # هنا هنربط دالة التلميح الذكي من ملف عمرو باستخدام safe_code_for_ai
        ai_hint = f"النتيجة: {verdict}. السبب: {judge_result['details']}. تم التركيز على موضوع ({problem['topic']}) لمساعدتك تتقنه!"

    conn.commit()
    conn.close()

    return jsonify(
        {
            "judge": judge_result,
            "ai_mentor": ai_hint,
            "adaptive_status": f"المستوى الحالي: {student['current_rating']}",
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
