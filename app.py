"""
app.py — واجهة Streamlit لنظام الإجابة الذكية على أسئلة ملفات PDF
تشغيل:  streamlit run app.py
"""
from __future__ import annotations

import os

import streamlit as st

from src.config import (
    AVAILABLE_MODELS, COURSE, DB_PATH, INDEX_DIR, INSTRUCTOR, LOGO_PATH, PROJECT_TITLE_AR,
    PROJECT_TITLE_EN, SAMPLE_PDF, TEAM_MEMBERS, UNIVERSITY, ASSETS_DIR, Settings, ensure_dirs,
)
from src.database import ChatDatabase
from src.document_processor import process_pdf
from src.errors import DatabaseUnavailableError, PDFQAError
from src.qa_chain import PDFQAService, build_llm
import streamlit.components.v1 as components

from src.demo_animation import demo_html
from src.ui_styles import build_css, image_b64, stepper_html
from src.vector_store import build_or_load_index, make_retriever

st.set_page_config(
    page_title="PDF QA | الكلية التطبيقية",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(build_css(ASSETS_DIR / "fonts"), unsafe_allow_html=True)
ensure_dirs()

STEP_SLOT = None
CONF_LABELS = {"high": "ثقة عالية", "medium": "ثقة متوسطة", "low": "ثقة منخفضة"}


# ---------------------------------------------------------------- الحالة
def init_state() -> None:
    defaults = {"doc": None, "doc_id": None, "service": None, "messages": [],
                "suggestions": [], "summary": None, "pending_question": None}
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


@st.cache_resource
def get_db():
    try:
        return ChatDatabase(DB_PATH)
    except DatabaseUnavailableError as exc:
        return exc  # نعيد الخطأ لعرضه بدل إيقاف التطبيق


def get_api_key(typed: str) -> str:
    if typed.strip():
        return typed.strip()
    try:
        if "GOOGLE_API_KEY" in st.secrets:
            return str(st.secrets["GOOGLE_API_KEY"]).strip()
    except Exception:
        pass
    return os.getenv("GOOGLE_API_KEY", "").strip()


def show_error(exc: PDFQAError) -> None:
    st.error(f"**{exc.message}**")
    if exc.hint:
        st.caption(f"💡 {exc.hint}")


# ---------------------------------------------------------------- الإعدادات (بدل الشريط الجانبي)
def settings_panel(settings: Settings, db) -> Settings:
    """زر إعدادات في أعلى الصفحة: اختيار النموذج وعدد المقاطع ومفتاح API وإحصائيات قاعدة البيانات."""
    left, right = st.columns([5, 1.3])
    with right.popover("⚙️ الإعدادات", use_container_width=True):
        default_idx = AVAILABLE_MODELS.index(settings.chat_model) if settings.chat_model in AVAILABLE_MODELS else 0
        settings.chat_model = st.selectbox("النموذج اللغوي (Gemini)", AVAILABLE_MODELS, index=default_idx)
        settings.top_k = st.slider("عدد المقاطع المسترجعة", 2, 8, settings.top_k)
        typed_key = ""
        if not settings.google_api_key:
            typed_key = st.text_input("مفتاح Gemini API", type="password",
                                      help="يُفضّل وضعه في ملف .env. هذا الحقل للجلسة الحالية فقط ولا يُحفظ.")
        settings.google_api_key = get_api_key(typed_key) or settings.google_api_key
        if isinstance(db, ChatDatabase):
            s = db.stats()
            st.caption(f"📁 {s['documents']} ملفات · 💬 {s['questions']} سؤال محفوظ")
    status = "✅ مفتاح API جاهز" if settings.google_api_key else "⚠️ لا يوجد مفتاح API — افتحي الإعدادات"
    left.markdown(f'<span class="pill">{status}</span> <span class="pill">النموذج: {settings.chat_model}</span>',
                  unsafe_allow_html=True)
    return settings


# ---------------------------------------------------------------- الترويسة
def header() -> None:
    logo = image_b64(LOGO_PATH)
    img = f'<img src="data:image/png;base64,{logo}" alt="logo"/>' if logo else ""
    team = "".join(f'<div class="member"><b>{n}</b><span>{i}</span></div>' for n, i in TEAM_MEMBERS)
    st.markdown(
        f"""
<div class="hero">
 <div class="hero-top">
  <div style="position:relative;z-index:1">
    <div class="pill dark">مشروع مادة {COURSE}</div>
    <h1>{PROJECT_TITLE_AR}</h1>
    <div class="en">{PROJECT_TITLE_EN}</div>
    <div class="meta">
      <span class="pill">{UNIVERSITY}</span><span class="pill">إشراف: {INSTRUCTOR}</span>
      <span class="pill">LangChain · Gemini · FAISS · SQLite</span>
    </div>
  </div>
  {img}
 </div>
 <div class="team">{team}</div>
</div>""",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------- معالجة الملف
def load_document(file_name: str, data: bytes, settings: Settings, db) -> None:
    if not settings.google_api_key:
        st.error("**لم يتم العثور على مفتاح Gemini API.**")
        st.caption("💡 أضيفي GOOGLE_API_KEY في ملف .env أو اكتبيه من زر الإعدادات.")
        return
    if STEP_SLOT is not None:
        STEP_SLOT.markdown(stepper_html(1), unsafe_allow_html=True)  # الخطوة 2: تجهيز الملف
    try:
        with st.status("جاري تجهيز الملف…", expanded=True) as status:
            st.write("📄 قراءة الملف وتقسيمه إلى مقاطع (PyPDFLoader + TextSplitter)")
            doc = process_pdf(file_name, data, settings.chunk_size, settings.chunk_overlap, settings.max_file_mb)
            st.write(f"🧠 إنشاء Embeddings وتخزينها في FAISS ({doc.chunk_count} مقطع)")
            store = build_or_load_index(doc.chunks, doc.file_hash, INDEX_DIR,
                                        settings.google_api_key, settings.embedding_model)
            llm = build_llm(settings.google_api_key, settings.chat_model)
            service = PDFQAService(llm, make_retriever(store, settings.top_k), settings.max_history_turns)
            st.write("✨ اقتراح أسئلة من محتوى الملف")
            suggestions = service.suggest_questions(doc.chunks)
            status.update(label="الملف جاهز للأسئلة ✅", state="complete", expanded=False)
    except PDFQAError as exc:
        show_error(exc)
        return

    doc_id, messages = None, []
    if isinstance(db, ChatDatabase):
        try:
            doc_id = db.upsert_document(doc.file_name, doc.file_hash, doc.page_count, doc.chunk_count)
            messages = db.get_messages(doc_id)
        except Exception:
            st.warning("تعذّر حفظ الملف في قاعدة البيانات، سيعمل النظام بدون حفظ السجل.")

    st.session_state.update(doc=doc, doc_id=doc_id, service=service, messages=messages,
                            suggestions=suggestions, summary=None, model_used=settings.chat_model)
    st.rerun()


def upload_screen(settings: Settings, db) -> None:
    col_up, col_demo = st.columns([1.35, 1], gap="large")
    with col_up:
        st.markdown('<div class="card"><div class="icon-bubble">⤒</div><h3>ارفعي ملف PDF</h3>'
                    '<p>اسحبي الملف هنا أو اختاريه من جهازك، ثم اسألي أي سؤال عن محتواه.</p></div>',
                    unsafe_allow_html=True)
        uploaded = st.file_uploader("اختيار ملف", type=None, label_visibility="collapsed",
                                    help="PDF نصي حتى 20 ميجابايت")
        if uploaded is not None and st.button("تحليل الملف", type="primary", use_container_width=True):
            load_document(uploaded.name, uploaded.getvalue(), settings, db)
    with col_demo:
        st.markdown('<div class="card"><div class="icon-bubble">✦</div><h3>جرّبي ملفاً جاهزاً</h3>'
                    '<p>ملف تجريبي بعنوان «مقدمة في نماذج اللغة الكبيرة و LangChain» (4 صفحات) '
                    'لتجربة النظام مباشرة بدون رفع أي ملف.</p></div>', unsafe_allow_html=True)
        st.write("")
        if st.button("تشغيل الملف التجريبي", use_container_width=True):
            if SAMPLE_PDF.exists():
                load_document(SAMPLE_PDF.name, SAMPLE_PDF.read_bytes(), settings, db)
            else:
                st.error("الملف التجريبي غير موجود في مجلد assets.")

    st.markdown('<div class="section-title">🎬 عرض توضيحي متحرك: كيف يعمل النظام؟</div>', unsafe_allow_html=True)
    components.html(demo_html(ASSETS_DIR / "fonts"), height=465)


# ---------------------------------------------------------------- المحادثة
def render_answer_meta(pages, confidence) -> None:
    badges = "".join(f'<span class="badge page">صفحة {p}</span>' for p in pages)
    if confidence:
        badges += f'<span class="badge {confidence}">{CONF_LABELS.get(confidence, confidence)}</span>'
    if badges:
        st.markdown(badges, unsafe_allow_html=True)


def chat_tab(db) -> None:
    service: PDFQAService = st.session_state.service

    if st.session_state.suggestions and not st.session_state.messages:
        st.caption("أسئلة مقترحة من محتوى الملف:")
        cols = st.columns(2)
        for i, q in enumerate(st.session_state.suggestions):
            if cols[i % 2].button(q, key=f"sug{i}", use_container_width=True):
                st.session_state.pending_question = q
                st.rerun()

    for m in st.session_state.messages:
        with st.chat_message(m["role"], avatar="🌸" if m["role"] == "assistant" else "👩‍🎓"):
            st.markdown(m["content"])
            if m["role"] == "assistant":
                render_answer_meta(m.get("pages", []), m.get("confidence"))

    typed = st.chat_input("اكتبي سؤالك عن الملف…")
    question = typed or st.session_state.pop("pending_question", None)
    if not question:
        return

    with st.chat_message("user", avatar="👩‍🎓"):
        st.markdown(question)
    history = [(m["role"], m["content"]) for m in st.session_state.messages]

    with st.chat_message("assistant", avatar="🌸"):
        try:
            with st.spinner("أبحث في الملف…"):
                result = service.ask(question, history)
        except PDFQAError as exc:
            show_error(exc)
            return
        ans = result.answer
        st.markdown(ans.answer)
        render_answer_meta(ans.source_pages, ans.confidence)
        with st.expander("المقاطع التي اعتمدت عليها الإجابة"):
            if result.standalone_question != question:
                st.caption(f"السؤال بعد إعادة الصياغة: {result.standalone_question}")
            for d in result.sources:
                st.markdown(f"**صفحة {d.metadata.get('page')}**")
                st.caption(d.page_content[:600] + ("…" if len(d.page_content) > 600 else ""))

    st.session_state.messages += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": ans.answer, "pages": ans.source_pages, "confidence": ans.confidence},
    ]
    if isinstance(db, ChatDatabase) and st.session_state.doc_id:
        try:
            db.add_message(st.session_state.doc_id, "user", question)
            db.add_message(st.session_state.doc_id, "assistant", ans.answer, ans.source_pages, ans.confidence)
        except Exception:
            st.toast("تعذّر حفظ المحادثة في قاعدة البيانات")


def summary_tab() -> None:
    service: PDFQAService = st.session_state.service
    doc = st.session_state.doc
    if st.button("توليد ملخص الملف", type="primary"):
        try:
            with st.spinner("جاري تلخيص الملف…"):
                st.session_state.summary = service.summarize(doc.pages)
        except PDFQAError as exc:
            show_error(exc)
    s = st.session_state.summary
    if s:
        points = "".join(f"<li>{p}</li>" for p in s.key_points)
        topics = "".join(f'<span class="topic">{t}</span>' for t in s.topics)
        st.markdown(
            f'<div class="card"><div class="summary-title">{s.title}</div><p style="color:#3D1428;margin:.6rem 0">{s.summary}</p>'
            f'<h3>أهم النقاط</h3><ul>{points}</ul><div>{topics}</div></div>',
            unsafe_allow_html=True,
        )


def history_tab(db) -> None:
    if not isinstance(db, ChatDatabase):
        show_error(db)
        return
    docs = db.list_documents()
    if not docs:
        st.info("لا توجد ملفات محفوظة بعد.")
        return
    st.dataframe(
        [{"الملف": d["file_name"], "الصفحات": d["page_count"], "المقاطع": d["chunk_count"],
          "عدد الأسئلة": d["questions"], "آخر استخدام": d["uploaded_at"]} for d in docs],
        use_container_width=True, hide_index=True,
    )


def document_screen(db) -> None:
    doc = st.session_state.doc
    st.markdown(
        f'<div class="docbar"><span class="name">📄 {doc.file_name}</span>'
        f'<span class="stat">{doc.page_count} صفحات</span><span class="stat">{doc.chunk_count} مقطع</span>'
        f'<span class="stat">{st.session_state.get("model_used", "")}</span></div>',
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns([1, 1, 4])
    if c1.button("ملف جديد", use_container_width=True):
        for k in ("doc", "doc_id", "service", "summary"):
            st.session_state[k] = None
        st.session_state.messages, st.session_state.suggestions = [], []
        st.rerun()
    if c2.button("مسح المحادثة", use_container_width=True):
        st.session_state.messages = []
        if isinstance(db, ChatDatabase) and st.session_state.doc_id:
            db.clear_chat(st.session_state.doc_id)
        st.rerun()
    if st.session_state.messages:
        transcript = "\n\n".join(f"{'السؤال' if m['role']=='user' else 'الإجابة'}: {m['content']}"
                                 for m in st.session_state.messages)
        c3.download_button("تصدير المحادثة", transcript, file_name="chat.txt")

    t1, t2, t3 = st.tabs(["المحادثة", "ملخص الملف", "سجل الملفات"])
    with t1:
        chat_tab(db)
    with t2:
        summary_tab()
    with t3:
        history_tab(db)


# ---------------------------------------------------------------- ميزة الخطوات
def current_step() -> int:
    """يحدد الخطوة الحالية حسب حالة الجلسة: 0 رفع، 2 السؤال، 4 اكتملت كل الخطوات."""
    if st.session_state.doc is None:
        return 0
    if not st.session_state.messages:
        return 2
    return 4


# ---------------------------------------------------------------- التشغيل
def main() -> None:
    init_state()
    db = get_db()
    header()
    settings = settings_panel(Settings(), db)
    global STEP_SLOT
    STEP_SLOT = st.empty()  # ميزة الخطوات: تُحدَّث أثناء التشغيل وفي نهايته
    STEP_SLOT.markdown(stepper_html(current_step()), unsafe_allow_html=True)
    if isinstance(db, DatabaseUnavailableError):
        st.warning(f"{db.message} {db.hint}")
    if st.session_state.doc is None:
        upload_screen(settings, db)
    else:
        document_screen(db)
    STEP_SLOT.markdown(stepper_html(current_step()), unsafe_allow_html=True)
    st.markdown(
        '<div class="footer">' + " · ".join(n for n, _ in TEAM_MEMBERS) +
        f'<br>{UNIVERSITY} — {COURSE} — {INSTRUCTOR}</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
