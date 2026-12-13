from flask import Flask, render_template, request, jsonify
from security import check_code_safety, sanitize_for_ai

app = Flask(__name__)

# ==========================================
# 1. بيانات تجريبية (مؤقتة لحد ما كيرو يرفع الداتابيز)
# ==========================================
MOCK_PROBLEMS = [
    {
        "id": 1,
        "title": "جمع رقمين (Sum of Two Numbers)",
        "difficulty": "Easy",
        "description": "اكتب برنامج يقرأ رقمين صحيحين ويطبع مجموعهم.",
        "sample_input": "3 5",
        "sample_output": "8",
    },
    {
        "id": 2,
        "title": "الرقم الزوجي والفردي (Even or Odd)",
        "difficulty": "Easy",
        "description": "اكتب برنامج يقرأ رقم ويطبع Even لو زوجي و Odd لو فردي.",
        "sample_input": "4",
        "sample_output": "Even",
    },
]

# ==========================================
# 2. روابط الصفحات (Routes)
# ==========================================


@app.route("/")
def home():
    # الصفحة الرئيسية بتعرض المسائل (هتتربط بواجهة عمرو)
    return render_template("index.html", problems=MOCK_PROBLEMS)


@app.route("/submit", methods=["POST"])
def submit_code():
    data = request.json
    student_code = data.get("code", "")
    problem_id = data.get("problem_id")

    # أول خطوة: طبقة الأمان بتاعتك (DevSec) بتفحص الكود قبل أي حاجة
    safety = check_code_safety(student_code)
    if not safety["is_safe"]:
        return jsonify({"status": "Blocked", "message": safety["reason"]}), 400

    # تاني خطوة: هنا هنربط محرك التصحيح بتاع كيرو (judge.py)
    # حالياً ده رد تجريبي بيحاكي شغل كيرو
    if "print" in student_code:
        judge_result = {"status": "Accepted", "output": "Passed all test cases!"}
        ai_hint = "عاش! الكود سليم وحقق كل شروط المسألة."
    else:
        judge_result = {
            "status": "Wrong Answer",
            "error": "No output produced (نسيت تطبع الناتج)",
        }

        # تالت خطوة: بنغلف الكود بالأمان بتاعك ونبعته لـ AI عمرو
        safe_code = sanitize_for_ai(student_code)
        ai_hint = "تلميح: تأكد إنك بتستخدم دالة print عشان تطبع الناتج النهائي."

    return jsonify({"judge": judge_result, "ai_mentor": ai_hint})


if __name__ == "__main__":
    app.run(debug=True)