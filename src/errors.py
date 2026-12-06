"""
errors.py
---------
أخطاء مخصصة للنظام، ودالة تحوّل أخطاء Gemini/الشبكة إلى رسائل عربية واضحة للمستخدم.
"""


class PDFQAError(Exception):
    """الأب لكل أخطاء النظام. الرسالة فيها نص عربي جاهز للعرض."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.message = message
        self.hint = hint


class MissingAPIKeyError(PDFQAError):
    pass


class LLMServiceError(PDFQAError):
    pass


class UnsupportedFileError(PDFQAError):
    pass


class EmptyDocumentError(PDFQAError):
    pass


class DatabaseUnavailableError(PDFQAError):
    pass


class InvalidInputError(PDFQAError):
    pass


def translate_llm_error(exc: Exception) -> LLMServiceError:
    """يقرأ نص الخطأ القادم من Gemini ويعيد رسالة مفهومة."""
    text = f"{type(exc).__name__}: {exc}".lower()

    if any(k in text for k in ("api key not valid", "api_key_invalid", "invalid api key", "permission_denied", "401", "403")):
        return LLMServiceError(
            "مفتاح Gemini API غير صالح أو لا يملك صلاحية.",
            "تأكدي من نسخ المفتاح كاملاً من Google AI Studio ووضعه في ملف .env باسم GOOGLE_API_KEY.",
        )
    if any(k in text for k in ("429", "resource_exhausted", "quota", "rate limit")):
        return LLMServiceError(
            "تم تجاوز حد الاستخدام المسموح لمفتاح Gemini مؤقتاً.",
            "انتظري دقيقة ثم أعيدي المحاولة، أو اختاري نموذجاً أخف مثل Flash-Lite.",
        )
    if any(k in text for k in ("404", "not found", "is not supported")):
        return LLMServiceError(
            "النموذج المختار غير متاح لهذا المفتاح.",
            "اختاري نموذجاً آخر من القائمة الجانبية.",
        )
    if any(k in text for k in ("timeout", "timed out", "connection", "unavailable", "503", "500", "network")):
        return LLMServiceError(
            "تعذّر الاتصال بخدمة Gemini حالياً.",
            "تحققي من اتصال الإنترنت ثم أعيدي المحاولة.",
        )
    return LLMServiceError("حدث خطأ غير متوقع أثناء التواصل مع النموذج اللغوي.", str(exc)[:300])
