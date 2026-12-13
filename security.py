import ast
import re
from datetime import datetime

LOG_FILE = "security_alerts.log"
MAX_CODE_LENGTH = 5000

# 1. المكتبات المحظورة نهائياً في Python (حتى لو اتكتبت بأساليب التفافية)
FORBIDDEN_MODULES = {
    "os", "sys", "subprocess", "shutil", "socket", "requests", "urllib",
    "http", "ftplib", "smtplib", "ctypes", "pickle", "marshal", "pty",
    "platform", "importlib", "pathlib", "glob", "tempfile", "threading",
    "multiprocessing", "signal", "inspect", "builtins", "gc", "webbrowser"
}

# 2. الدوال الخطيرة المحظورة في Python
FORBIDDEN_FUNCTIONS = {
    "eval", "exec", "compile", "open", "__import__", "getattr", "setattr",
    "delattr", "globals", "locals", "vars", "dir", "breakpoint", "input"
    # ملحوظة: input مسموحة طبعاً فمش هنحطها في الحظر، هنشيلها تحت
}
FORBIDDEN_FUNCTIONS.discard("input")

# 3. الخصائص السحرية (Dunder Attributes) اللي الهكرز بيستخدموها للخروج من الـ Sandbox
FORBIDDEN_ATTRIBUTES = {
    "__class__", "__base__", "__bases__", "__subclasses__", "__mro__",
    "__globals__", "__builtins__", "__code__", "__closure__", "__dict__"
}

# 4. أنماط الخطر في C++ (لأن AST خاص بـ Python فقط)
CPP_DANGEROUS_PATTERNS = [
    r"#include\s*<(cstdlib|windows\.h|unistd\.h|sys/socket\.h|fstream|filesystem|thread)>",
    r"\bsystem\s*\(",
    r"\bpopen\s*\(",
    r"\bfork\s*\(",
    r"\bexec[lv][pe]?\s*\(",
    r"\bremove\s*\(",
    r"\brename\s*\(",
    r"__asm__",
]

# 5. أنماط استهلاك الذاكرة (Memory Bombs)
RESOURCE_ABUSE_PATTERNS = [
    r"\*\s*10\s*\*\*\s*([7-9]|\d{2,})",
    r"\*\s*\d{8,}",
]

# 6. حماية الذكاء الاصطناعي (Prompt Injection)
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|above)",
    r"you\s+are\s+now",
    r"act\s+as",
    r"system\s+prompt",
    r"give\s+me\s+the\s+(full\s+)?(solution|answer|code)",
    r"forget\s+everything",
]


def _log_security_event(event_type: str, snippet: str):
    """تسجيل أي محاولة اختراق في ملف التدقيق الأمني"""
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_snippet = snippet.replace("\n", " ")[:150]
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] [CRITICAL - {event_type}] Payload: {clean_snippet}\n")
    except Exception:
        pass


def _analyze_python_ast(code: str) -> dict:
    """
    محرك تحليل شجري (AST) على مستوى منصات المسابقات:
    بيفحص بنية الكود الحقيقية وبيكشف أي التفاف أو استغلال للثغرات.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        # لو فيه خطأ نحوي بنسيبه يروح للـ Judge عشان يطلع Compilation/Syntax Error طبيعي للطالب
        return {"is_safe": True, "reason": "Syntax error handled by judge"}

    for node in ast.walk(tree):
        # فحص أي import أو from ... import
        if isinstance(node, ast.Import):
            for alias in node.names:
                base_mod = alias.name.split(".")[0]
                if base_mod in FORBIDDEN_MODULES:
                    return {"is_safe": False, "reason": f"AST Security Block: استيراد مكتبة ({base_mod}) محظور أمنياً."}

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                base_mod = node.module.split(".")[0]
                if base_mod in FORBIDDEN_MODULES:
                    return {"is_safe": False, "reason": f"AST Security Block: الاستيراد من ({base_mod}) محظور أمنياً."}

        # فحص استدعاء الدوال الخطيرة
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_FUNCTIONS:
                return {"is_safe": False, "reason": f"AST Security Block: الدالة ({node.func.id}) محظورة لحماية السيرفر."}

        # فحص محاولات اختراق الـ Sandbox عبر الـ Dunder Attributes
        elif isinstance(node, ast.Attribute):
            if node.attr in FORBIDDEN_ATTRIBUTES:
                return {"is_safe": False, "reason": f"AST Sandbox Escape Blocked: الوصول إلى ({node.attr}) ممنوع."}

        # منع الحلقات اللانهائية الصريحة (while True من غير break)
        elif isinstance(node, ast.While):
            if isinstance(node.test, ast.Constant) and node.test.value is True:
                has_break = any(isinstance(child, ast.Break) for child in ast.walk(node))
                if not has_break:
                    return {"is_safe": False, "reason": "DoS Protection: تم اكتشاف حلقة لانهائية (while True) بدون شرط توقف."}

    return {"is_safe": True, "reason": "AST Passed"}


def check_code_safety(student_code: str, language: str = "python") -> dict:
    """
    الدرع الأمني الرئيسي: يجمع بين AST Analysis + Pattern Guards + Anti-DoS + Prompt Guard
    """
    if not student_code or not student_code.strip():
        return {"is_safe": False, "reason": "الكود فاضي! اكتب كود الأول."}

    if len(student_code) > MAX_CODE_LENGTH:
        _log_security_event("Payload Size Exceeded", f"Length={len(student_code)}")
        return {"is_safe": False, "reason": f"حجم الكود تجاوز الحد المسموح ({MAX_CODE_LENGTH} حرف)."}

    # 1. فحص Prompt Injection في الكومنتات لأي لغة
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, student_code, re.IGNORECASE):
            _log_security_event("Prompt Injection Attempt", student_code)
            return {"is_safe": False, "reason": "Security Alert: تم اكتشاف محاولة تلاعب بتعليمات الذكاء الاصطناعي."}

    # 2. فحص قنابل الذاكرة (Memory Bombs)
    for pattern in RESOURCE_ABUSE_PATTERNS:
        if re.search(pattern, student_code):
            _log_security_event("Memory Bomb Attempt", student_code)
            return {"is_safe": False, "reason": "DoS Protection: محاولة حجز ذاكرة ضخمة مرفوضة."}

    # 3. الفحص العميق حسب اللغة
    if language.lower() == "python":
        ast_result = _analyze_python_ast(student_code)
        if not ast_result["is_safe"]:
            _log_security_event("Python AST Violation", f"{ast_result['reason']} | {student_code}")
            return ast_result
    else:
        for pattern in CPP_DANGEROUS_PATTERNS:
            if re.search(pattern, student_code, re.IGNORECASE):
                _log_security_event("C++ Dangerous Syscall", student_code)
                return {"is_safe": False, "reason": "C++ Security Block: استخدام أوامر النظام أو الملفات محظور."}

    return {"is_safe": True, "reason": "آمن تماماً"}


def sanitize_for_ai(student_code: str) -> str:
    """عزل كود الطالب تماماً قبل إرساله لنموذج الذكاء الاصطناعي"""
    safe_content = student_code.replace("<<<STUDENT_CODE_START>>>", "[BLOCKED_TAG]")
    safe_content = safe_content.replace("<<<STUDENT_CODE_END>>>", "[BLOCKED_TAG]")
    return f"<<<STUDENT_CODE_START>>>\n{safe_content}\n<<<STUDENT_CODE_END>>>"
