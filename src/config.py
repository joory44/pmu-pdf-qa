"""
config.py
---------
الإعدادات العامة للمشروع: تحميل المتغيرات من ملف .env، أسماء النماذج،
إعدادات التقسيم والاسترجاع، وبيانات الفريق.
مفتاح API لا يُكتب أبداً داخل الكود، بل يُقرأ من ملف .env أو من Streamlit secrets.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

ASSETS_DIR = BASE_DIR / "assets"
DATA_DIR = BASE_DIR / "data"
INDEX_DIR = DATA_DIR / "indexes"          # فهارس FAISS المحفوظة لكل ملف
DB_PATH = DATA_DIR / "pdf_qa.db"          # قاعدة بيانات SQLite
SAMPLE_PDF = ASSETS_DIR / "sample.pdf"    # الملف الجاهز للتجربة
LOGO_PATH = ASSETS_DIR / "logo.png"

# النماذج المتاحة في الواجهة (يمكن تغيير الافتراضي من ملف .env)
AVAILABLE_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
]


@dataclass
class Settings:
    """كل الإعدادات القابلة للتعديل في مكان واحد."""
    google_api_key: str = field(default_factory=lambda: os.getenv("GOOGLE_API_KEY", "").strip())
    chat_model: str = field(default_factory=lambda: os.getenv("GEMINI_CHAT_MODEL", AVAILABLE_MODELS[0]))
    embedding_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001")
    )
    chunk_size: int = 1000          # حجم المقطع بالحروف
    chunk_overlap: int = 200        # التداخل بين المقاطع حتى لا ينقطع المعنى
    top_k: int = 4                  # عدد المقاطع المسترجعة لكل سؤال
    max_file_mb: int = 20           # أقصى حجم للملف
    max_history_turns: int = 6      # عدد الرسائل السابقة التي تُرسل كذاكرة


TEAM_MEMBERS = [
    ("يارا سعود القاسم", "251000655"),
    ("نوف سلمان العازمي", "251001823"),
    ("جوري خالد الحارثي", "251000002"),
    ("اشواق رباح التميمي", "251002590"),
    ("عواطف مناور الرشيدي", "251003494"),
    ("نوف مسفر الريشي", "251001538"),
]

PROJECT_TITLE_AR = "نظام الإجابة الذكية على أسئلة ملفات PDF"
PROJECT_TITLE_EN = "Intelligent PDF Question Answering System"
COURSE = "أساسيات LangChain"
INSTRUCTOR = "د. محمد صالح الشهري"
UNIVERSITY = "جامعة الأمير مساعد بن عبدالرحمن — الكلية التطبيقية"


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
