"""
document_processor.py
---------------------
المرحلة الأولى في خط RAG:
1) التحقق من الملف (النوع، الحجم، أنه PDF حقيقي)
2) تحميله بـ PyPDFLoader (Document Loader من LangChain)
3) تنظيف النص وتقسيمه إلى مقاطع بـ RecursiveCharacterTextSplitter
"""
from __future__ import annotations

import hashlib
import re
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .errors import EmptyDocumentError, UnsupportedFileError


@dataclass
class ProcessedDocument:
    file_name: str
    file_hash: str
    pages: List[Document]
    chunks: List[Document]

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def chunk_count(self) -> int:
        return len(self.chunks)

    @property
    def char_count(self) -> int:
        return sum(len(p.page_content) for p in self.pages)


def file_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_pdf(file_name: str, data: bytes, max_mb: int) -> None:
    """يرفض أي ملف ليس PDF أو حجمه كبير أو فارغ."""
    if not file_name.lower().endswith(".pdf"):
        ext = Path(file_name).suffix or "بدون امتداد"
        raise UnsupportedFileError(
            f"نوع الملف ({ext}) غير مدعوم.",
            "النظام يقبل ملفات PDF فقط.",
        )
    if not data:
        raise UnsupportedFileError("الملف فارغ.", "اختاري ملف PDF يحتوي على نص.")
    if len(data) > max_mb * 1024 * 1024:
        raise UnsupportedFileError(
            f"حجم الملف أكبر من {max_mb} ميجابايت.",
            "جربي ملفاً أصغر أو قسّمي الملف.",
        )
    # كل ملف PDF حقيقي يبدأ بالتوقيع %PDF- (حماية من ملف أُعيدت تسميته فقط)
    if not data[:1024].lstrip().startswith(b"%PDF-"):
        raise UnsupportedFileError(
            "الملف يحمل امتداد PDF لكنه ليس ملف PDF صالحاً.",
            "قد يكون الملف تالفاً أو تمت إعادة تسميته.",
        )


_WS = re.compile(r"[ \t ]+")
_NL = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    # كثير من ملفات PDF العربية تخزن الحروف بأشكالها المتصلة (Presentation Forms مثل ﻣﻘﺪﻣﺔ)
    # التطبيع NFKC يعيدها لحروف عربية عادية فيتحسن البحث الدلالي بشكل واضح
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\x00", "").replace("ـ", "")  # حذف التطويل ـ
    text = _WS.sub(" ", text)
    text = _NL.sub("\n\n", text)
    return text.strip()


def load_pdf(file_name: str, data: bytes) -> List[Document]:
    """يحفظ الملف مؤقتاً ثم يحمّله صفحة صفحة باستخدام PyPDFLoader."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        loader = PyPDFLoader(tmp_path)
        raw_pages = loader.load()
    except Exception as exc:  # ملف تالف أو محمي بكلمة مرور
        raise UnsupportedFileError(
            "تعذّرت قراءة ملف PDF.",
            f"قد يكون الملف تالفاً أو محمياً بكلمة مرور. ({type(exc).__name__})",
        ) from exc
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    pages: List[Document] = []
    for doc in raw_pages:
        content = clean_text(doc.page_content)
        if not content:
            continue
        page_no = int(doc.metadata.get("page", 0)) + 1
        pages.append(Document(page_content=content, metadata={"source": file_name, "page": page_no}))

    if sum(len(p.page_content) for p in pages) < 50:
        raise EmptyDocumentError(
            "لم يتم العثور على نص قابل للقراءة داخل الملف.",
            "يبدو أن الملف صور ممسوحة ضوئياً (Scanned). النظام يحتاج ملف PDF نصي.",
        )
    return pages


def split_documents(pages: List[Document], chunk_size: int, chunk_overlap: int) -> List[Document]:
    """تقسيم الصفحات إلى مقاطع متداخلة مع الحفاظ على رقم الصفحة لكل مقطع."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", "؟", "?", "،", ",", " ", ""],
    )
    chunks = splitter.split_documents(pages)
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i
    return chunks


def process_pdf(file_name: str, data: bytes, chunk_size: int, chunk_overlap: int, max_mb: int) -> ProcessedDocument:
    validate_pdf(file_name, data, max_mb)
    pages = load_pdf(file_name, data)
    chunks = split_documents(pages, chunk_size, chunk_overlap)
    return ProcessedDocument(file_name=file_name, file_hash=file_sha256(data), pages=pages, chunks=chunks)
