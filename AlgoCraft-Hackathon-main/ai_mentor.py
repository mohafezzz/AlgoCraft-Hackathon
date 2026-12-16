import os
import re
import json

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


SYSTEM_PROMPT = """
You are ALGOCRAFT AI Agent, an autonomous competitive programming mentor for BATU ICPC students.
CRITICAL RULES:
1. NEVER give the complete final code or spoil the direct answer.
2. Inspect the student's live code, language (C++17 or Python 3), problem statement, and console output.
3. If the student has a bug or inefficient O(N^2) approach, identify the exact 1-based line number and guide them using Socratic hints or 2 short non-multiple-choice questions.
4. Reply in the requested UI language ('ar' for Egyptian/Modern Arabic with technical terms in English, or 'en' for English).
5. Return ONLY valid JSON matching this schema:
{
  "reply": "Your concise, supportive mentor response",
  "action": "none | highlight_line | socratic_gate | save_note",
  "target_line": null or integer (1-based line number in student's code),
  "questions": [] or ["Question 1 (open-ended, no MCQ)", "Question 2 (open-ended, no MCQ)"],
  "note_payload": null or {"problem": "Problem Name", "tag": "Concept/Bug Tag", "trick": "One-line takeaway"}
}
"""


def _find_line_number(code: str, patterns: list[str]) -> int | None:
    lines = code.splitlines()
    for idx, line in enumerate(lines, start=1):
        for pat in patterns:
            if re.search(pat, line):
                return idx
    return None


def _local_agent_engine(message: str, code: str, lang: str, code_lang: str, problem: str, console_out: str, history: list) -> dict:
    is_en = (lang == "en")
    msg_lower = message.lower()
    code_lines = [l for l in code.splitlines() if l.strip()]

    # 1. Tool: Save takeaway to Contest Notebook
    if any(k in msg_lower for k in ["حفظ", "كراسة", "سجل", "لخص", "save", "note", "trick", "pdf"]):
        trick_text = (
            "Use a Hash Map (unordered_map / dict) to achieve O(N) time instead of nested O(N^2) loops."
            if is_en else
            "استخدم Hash Map لتقليل التعقيد الزمني من O(N^2) إلى O(N) وتجنب Time Limit."
        )
        return {
            "reply": (
                f"Done! I extracted the core takeaway for **{problem}** and saved it directly to your Contest PDF Notebook."
                if is_en else
                f"تم استخلاص أهم تركة لمسألة **{problem}** وحفظها تلقائياً في كراسة المسابقة جاهزة للطباعة PDF."
            ),
            "action": "save_note",
            "target_line": None,
            "questions": [],
            "note_payload": {
                "problem": problem,
                "tag": "O(N) Optimization",
                "trick": trick_text
            }
        }

    # 2. Tool: Socratic 2-Question Gate (Hackathon Core Feature)
    if any(k in msg_lower for k in ["اسألني", "اختبرني", "مش فاهم", "سؤالين", "quiz", "socratic", "question", "hint"]):
        bug_line = _find_line_number(code, [r"for\s*\(", r"while\s*\(", r"TODO", r"return\s*\{\}"]) or 1
        return {
            "reply": (
                "Before we edit the code, answer these **2 quick open-ended questions** (no multiple choice) to lock in the logic:"
                if is_en else
                "قبل ما نعدل الكود، جاوب على **السؤالين دول بإجابة قصيرة من فهمك** (بدون اختيارات) عشان توصل للحل بنفسك:"
            ),
            "action": "socratic_gate",
            "target_line": bug_line,
            "questions": [
                "1. If the current element is x and the target is T, what exact value are we searching for in the rest of the array?"
                if is_en else
                "1. لو العنصر الحالي قيمته x والمجموع المطلوب target، إيه القيمة اللي بندور عليها في باقي المصفوفة؟",
                "2. How can we check if that complement value appeared earlier in O(1) average time without a second loop?"
                if is_en else
                "2. إزاي نقدر نعرف إذا كانت القيمة المكملة دي ظهرت قبل كده في زمن O(1) من غير ما نعمل Loop تانية؟"
            ],
            "note_payload": None
        }

    # 3. Tool: Evaluate user's answer to Socratic questions
    if history and len(history) >= 2 and history[-1].get("action") == "socratic_gate":
        bug_line = history[-1].get("target_line") or 1
        return {
            "reply": (
                f"Great reasoning! You spotted the complement `target - nums[i]`. Now look at **Line {bug_line}** in your editor: store each visited number and its index in a map/dictionary as you iterate once."
                if is_en else
                f"تحليل ممتاز! الفكرة فعلاً في البحث عن المكمل `target - nums[i]`. بص دلوقتي على **السطر رقم {bug_line}** في المحرر (ظللتهولك بالأزرق): خزّن كل رقم مع الـ index بتاعه في map/dict وأنت بتلف مرة واحدة."
            ),
            "action": "highlight_line",
            "target_line": bug_line,
            "questions": [],
            "note_payload": None
        }

    # 4. Tool: Live Code Inspection (Nested Loops / Empty Body / Overflow)
    nested_loops = len(re.findall(r"\b(for|while)\b", code))
    if nested_loops >= 2:
        loop_line = _find_line_number(code, [r"\b(for|while)\b"]) or 1
        return {
            "reply": (
                f"I inspected your {code_lang.upper()} code: you are using nested loops starting around **Line {loop_line}**, which runs in **O(N^2)** time. For large inputs, this risks Time Limit Exceeded. Can you trade space for O(N) time?"
                if is_en else
                f"فحصت كودك ({code_lang.upper()}): لاحظت وجود حلقتين متداخلتين بداية من **السطر {loop_line}**، وده بيخلي التعقيد **O(N^2)**. لو حجم المدخلات كبير هيديك Time Limit. تقدر تستخدم ذاكرة إضافية عشان تخليه O(N)؟"
            ),
            "action": "highlight_line",
            "target_line": loop_line,
            "questions": [],
            "note_payload": None
        }

    if "TODO" in code or len(code_lines) <= 6:
        todo_line = _find_line_number(code, [r"TODO", r"return"]) or len(code_lines)
        return {
            "reply": (
                f"Your {code_lang.upper()} function body at **Line {todo_line}** is still incomplete. Start by defining a structure to remember seen numbers and their indices, then loop through `nums` once."
                if is_en else
                f"جسم الدالة في **السطر {todo_line}** لسه محتاج تكمّله. ابدأ بتعريف هيكل بيانات (`unordered_map` في C++ أو `dict` في Python) لتخزين كل رقم مع مكانه، وبعدها لف على المصفوفة مرة واحدة."
            ),
            "action": "highlight_line",
            "target_line": todo_line,
            "questions": [],
            "note_payload": None
        }

    # 5. General Agent Guidance
    return {
        "reply": (
            f"I'm monitoring your **{problem}** workspace ({code_lang.upper()}). Ask me to **inspect your code complexity**, **run the 2-question Socratic check**, or **save a takeaway to your PDF notebook**."
            if is_en else
            f"أنا متابع شغلك حالياً على مسألة **{problem}** بلغة ({code_lang.upper()}). تقدر تطلب مني: **فحص كودك واكتشاف الأخطاء**، أو **اختبارك بسؤالين استنتاجيين**، أو **حفظ تركة المسألة في كراسة الـ PDF**."
        ),
        "action": "none",
        "target_line": None,
        "questions": [],
        "note_payload": None
    }


def run_agent_turn(payload: dict) -> dict:
    message = (payload.get("message") or "").strip()
    code = payload.get("code") or ""
    lang = payload.get("lang") or "ar"
    code_lang = payload.get("code_lang") or "cpp"
    problem = payload.get("problem") or "Two Sum"
    console_out = payload.get("console_output") or ""
    history = payload.get("history") or []

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if HAS_GENAI and api_key:
        try:
            client = genai.Client(api_key=api_key)
            numbered_code = "\n".join(f"{i}: {line}" for i, line in enumerate(code.splitlines(), start=1))
            user_context = (
                f"UI Language: {lang}\n"
                f"Problem: {problem}\n"
                f"Programming Language: {code_lang}\n"
                f"Judge Console Output: {console_out}\n"
                f"Student Code (with line numbers):\n{numbered_code}\n\n"
                f"Student Message: {message}"
            )
            response = client.models.generate_content(
                model="gemini-4-hydrogen",
                contents=user_context,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.4,
                ),
            )
            data = json.loads(response.text)
            return {
                "reply": data.get("reply", ""),
                "action": data.get("action", "none"),
                "target_line": data.get("target_line"),
                "questions": data.get("questions", []),
                "note_payload": data.get("note_payload"),
                "engine": "gemini-4-hydrogen"
            }
        except Exception:
            pass

    result = _local_agent_engine(message, code, lang, code_lang, problem, console_out, history)
    result["engine"] = "algocraft-local-agent"
    return result