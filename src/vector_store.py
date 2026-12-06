"""
vector_store.py
---------------
تحويل المقاطع إلى Embeddings عبر Gemini وتخزينها في FAISS.
يُحفظ الفهرس على القرص باسم بصمة الملف (SHA-256)، فإذا رُفع نفس الملف مرة ثانية
يُحمّل الفهرس مباشرة بدون إعادة حساب الـ Embeddings (توفير وقت وتكلفة).
"""
from __future__ import annotations

from pathlib import Path
from typing import List

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from .errors import translate_llm_error


def get_embeddings(api_key: str, model: str) -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(model=model, google_api_key=api_key)


def build_or_load_index(
    chunks: List[Document],
    file_hash: str,
    index_dir: Path,
    api_key: str,
    embedding_model: str,
) -> FAISS:
    embeddings = get_embeddings(api_key, embedding_model)
    target = index_dir / file_hash[:24]

    if (target / "index.faiss").exists():
        try:
            # الفهرس أنشأه النظام نفسه، لذلك التحميل آمن
            return FAISS.load_local(str(target), embeddings, allow_dangerous_deserialization=True)
        except Exception:
            pass  # فهرس تالف: نعيد بناءه

    try:
        store = FAISS.from_documents(chunks, embeddings)
    except Exception as exc:
        raise translate_llm_error(exc) from exc

    try:
        target.mkdir(parents=True, exist_ok=True)
        store.save_local(str(target))
    except OSError:
        pass  # الحفظ تحسين فقط؛ النظام يعمل بدونه
    return store


def make_retriever(store: FAISS, k: int):
    """Retriever يعيد أقرب k مقاطع للسؤال (بحث دلالي)."""
    return store.as_retriever(search_type="similarity", search_kwargs={"k": k})
