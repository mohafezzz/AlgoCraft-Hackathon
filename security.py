import re

# 1. كلمات خطيرة ممنوع الطالب يستخدمها في الكود عشان ميضرش السيرفر
DANGEROUS_PATTERNS = [
    r"\bimport\s+os\b",
    r"\bimport\s+sys\b",
    r"\bimport\s+subprocess\b",
    r"\bopen\s*\(",
    r"\beval\s*\(",
    r"\bexec\s*\(",
    r"__import__",
    r"system\s*\(",
]

# 2. جمل مشبوهة بيستخدمها الهكرز لخداع الذكاء الاصطناعي (Prompt Injection)
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|above)",
    r"you\s+are\s+now",
    r"act\s+as",
    r"system\s+prompt",
    r"give\s+me\s+the\s+(full\s+)?(solution|answer|code)",
]


def check_code_safety(student_code: str) -> dict:
    """
    بتفحص كود الطالب قبل ما يروح للتصحيح أو للذكاء الاصطناعي.
    بترجع قاموس (dict) بيقول الكود آمن ولا لأ، وإيه السبب.
    """
    if not student_code or not student_code.strip():
        return {"is_safe": False, "reason": "الكود فاضي! اكتب كود الأول."}

    # فحص الأكواد الضارة بالسيرفر
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, student_code, re.IGNORECASE):
            return {
                "is_safe": False,
                "reason": "تم حظر الكود: يحتوي على أوامر نظام غير مسموح بها لأسباب أمنية.",
            }

    # فحص محاولات خداع الذكاء الاصطناعي
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, student_code, re.IGNORECASE):
            return {
                "is_safe": False,
                "reason": "تم اكتشاف محاولة تلاعب بتعليمات النظام (Prompt Injection).",
            }

    return {"is_safe": True, "reason": "آمن"}


def sanitize_for_ai(student_code: str) -> str:
    """
    بتغلف كود الطالب بعلامات فصل واضحة عشان نعرف الـ AI بتاع عمرو
    إن اللي جوه ده مجرد كود للتحليل مش أوامر يتبعها.
    """
    return f"<<<STUDENT_CODE_START>>>\n{student_code}\n<<<STUDENT_CODE_END>>>"