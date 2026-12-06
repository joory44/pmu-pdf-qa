"""
qa_chain.py
-----------
قلب النظام: سلاسل LangChain (LCEL Chains) التي تربط Gemini بالمسترجع.

خط الإجابة (Conversational RAG):
  سؤال + ذاكرة المحادثة
      -> سلسلة إعادة الصياغة (Condense Chain)  : سؤال مستقل
      -> Retriever (FAISS)                     : أقرب المقاطع
      -> QA Prompt + Gemini + Structured Output : إجابة منظمة (Pydantic)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from operator import itemgetter
from typing import List, Literal, Sequence, Tuple

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from .errors import InvalidInputError, MissingAPIKeyError, translate_llm_error
from .prompts import CONDENSE_QUESTION_PROMPT, QA_PROMPT, SUGGEST_PROMPT, SUMMARY_PROMPT, format_docs


# ---------- مخططات المخرجات المنظمة (Structured Output) ----------
class QAAnswer(BaseModel):
    answer: str = Field(description="الإجابة النهائية للمستخدم بتنسيق Markdown")
    source_pages: List[int] = Field(default_factory=list, description="أرقام الصفحات التي اعتمدت عليها الإجابة")
    confidence: Literal["high", "medium", "low"] = Field(description="درجة الثقة في الإجابة")
    found_in_document: bool = Field(description="هل وُجدت الإجابة داخل الملف؟")


class DocumentSummary(BaseModel):
    title: str = Field(description="عنوان مناسب للملف")
    summary: str = Field(description="ملخص في فقرة واحدة")
    key_points: List[str] = Field(description="أهم النقاط")
    topics: List[str] = Field(description="كلمات مفتاحية")


class SuggestedQuestions(BaseModel):
    questions: List[str] = Field(description="أسئلة مقترحة من محتوى الملف")


@dataclass
class QAResult:
    question: str
    standalone_question: str
    answer: QAAnswer
    sources: List[Document]


# ---------- أدوات مساعدة ----------
_ARABIC = re.compile(r"[؀-ۿ]")


def detect_language(text: str) -> str:
    return "العربية" if _ARABIC.search(text or "") else "English"


def validate_question(question: str) -> str:
    q = (question or "").strip()
    if not q:
        raise InvalidInputError("الرجاء كتابة سؤال أولاً.")
    if len(q) < 3:
        raise InvalidInputError("السؤال قصير جداً.", "اكتبي سؤالاً أوضح من كلمة واحدة.")
    if len(q) > 1000:
        raise InvalidInputError("السؤال طويل جداً (أكثر من 1000 حرف).", "اختصري السؤال وركزي على المطلوب.")
    return q


def to_messages(history: Sequence[Tuple[str, str]], max_turns: int) -> List[BaseMessage]:
    """تحويل سجل المحادثة (role, content) إلى رسائل LangChain — هذه هي ذاكرة المحادثة."""
    msgs: List[BaseMessage] = []
    for role, content in list(history)[-max_turns:]:
        msgs.append(HumanMessage(content) if role == "user" else AIMessage(content))
    return msgs


def build_llm(api_key: str, model: str) -> ChatGoogleGenerativeAI:
    if not api_key:
        raise MissingAPIKeyError(
            "لم يتم العثور على مفتاح Gemini API.",
            "أنشئي ملف .env في مجلد المشروع واكتبي فيه: GOOGLE_API_KEY=المفتاح",
        )
    return ChatGoogleGenerativeAI(model=model, google_api_key=api_key, max_retries=2)


# ---------- خدمة الأسئلة والأجوبة ----------
class PDFQAService:
    """يجمع كل السلاسل في كائن واحد تستخدمه الواجهة."""

    def __init__(self, llm: ChatGoogleGenerativeAI, retriever, max_history_turns: int = 6):
        self.llm = llm
        self.retriever = retriever
        self.max_history_turns = max_history_turns

        # سلسلة إعادة الصياغة: Prompt | LLM | Output Parser
        self.condense_chain = CONDENSE_QUESTION_PROMPT | llm | StrOutputParser()

        # سلسلة الإجابة المنظمة
        self.answer_chain = QA_PROMPT | llm.with_structured_output(QAAnswer)
        # سلسلة احتياطية نصية إذا فشل النموذج في إرجاع JSON صحيح
        self.fallback_chain = QA_PROMPT | llm | StrOutputParser()

        # سلسلة الاسترجاع الكاملة (LCEL)
        self.retrieval_chain = (
            RunnablePassthrough.assign(standalone_question=RunnableLambda(self._condense))
            | RunnablePassthrough.assign(docs=itemgetter("standalone_question") | retriever)
            | RunnablePassthrough.assign(context=lambda x: format_docs(x["docs"]))
        )

    def _condense(self, inputs: dict) -> str:
        if not inputs.get("chat_history"):
            return inputs["question"]
        try:
            rewritten = self.condense_chain.invoke(inputs).strip()
            return rewritten or inputs["question"]
        except Exception:
            return inputs["question"]  # لا نوقف النظام بسبب خطوة إعادة الصياغة

    def ask(self, question: str, history: Sequence[Tuple[str, str]] = ()) -> QAResult:
        question = validate_question(question)
        chat_history = to_messages(history, self.max_history_turns)

        try:
            state = self.retrieval_chain.invoke({"question": question, "chat_history": chat_history})
        except Exception as exc:
            raise translate_llm_error(exc) from exc

        payload = {"question": question, "chat_history": chat_history, "context": state["context"]}
        answer = self._answer(payload)

        # التحقق من أرقام الصفحات: نقبل فقط الصفحات التي استُرجعت فعلاً
        retrieved_pages = sorted({int(d.metadata.get("page", 0)) for d in state["docs"]})
        pages = [p for p in answer.source_pages if p in retrieved_pages]
        if answer.found_in_document and not pages:
            pages = retrieved_pages
        answer.source_pages = sorted(set(pages))

        return QAResult(question, state["standalone_question"], answer, state["docs"])

    def _answer(self, payload: dict) -> QAAnswer:
        try:
            result = self.answer_chain.invoke(payload)
            if isinstance(result, QAAnswer) and result.answer.strip():
                return result
        except Exception as exc:
            if _is_service_error(exc):
                raise translate_llm_error(exc) from exc
        # إجابة غير مناسبة/غير منظمة من النموذج -> نستخدم السلسلة النصية
        try:
            text = self.fallback_chain.invoke(payload).strip()
        except Exception as exc:
            raise translate_llm_error(exc) from exc
        if not text:
            text = "عذراً، لم يتمكن النموذج من توليد إجابة مناسبة. حاولي إعادة صياغة السؤال."
        return QAAnswer(answer=text, source_pages=[], confidence="low", found_in_document=True)

    def summarize(self, pages: Sequence[Document], max_chars: int = 60000) -> DocumentSummary:
        content = "\n\n".join(f"[صفحة {p.metadata.get('page')}]\n{p.page_content}" for p in pages)[:max_chars]
        chain = SUMMARY_PROMPT | self.llm.with_structured_output(DocumentSummary)
        try:
            return chain.invoke({"content": content, "language": detect_language(content)})
        except Exception as exc:
            raise translate_llm_error(exc) from exc

    def suggest_questions(self, chunks: Sequence[Document]) -> List[str]:
        if not chunks:
            return []
        step = max(1, len(chunks) // 6)
        sample = "\n\n".join(c.page_content for c in list(chunks)[::step][:6])
        chain = SUGGEST_PROMPT | self.llm.with_structured_output(SuggestedQuestions)
        try:
            result = chain.invoke({"content": sample, "language": detect_language(sample)})
            return [q.strip() for q in result.questions if q.strip()][:4]
        except Exception:
            return []  # الاقتراحات ميزة إضافية، فشلها لا يوقف النظام


def _is_service_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(k in text for k in ("api key", "permission", "quota", "429", "401", "403", "404", "timeout", "connection", "503"))
