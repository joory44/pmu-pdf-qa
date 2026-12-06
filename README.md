# نظام الإجابة الذكية على أسئلة ملفات PDF
**Intelligent PDF Question Answering System** — مشروع مادة أساسيات LangChain
جامعة الأمير مساعد بن عبدالرحمن — الكلية التطبيقية — إشراف د. محمد صالح الشهري

| الاسم | الرقم الأكاديمي |
|---|---|
| يارا سعود القاسم | 251000655 |
| نوف سلمان العازمي | 251001823 |
| جوري خالد الحارثي | 251000002 |
| اشواق رباح التميمي | 251002590 |
| عواطف مناور الرشيدي | 251003494 |
| نوف مسفر الريشي | 251001538 |

## هيكل المشروع
```
pdf_qa_system/
├── app.py                    واجهة Streamlit
├── PDF_QA_System.ipynb       بناء النظام خطوة بخطوة مع الاختبارات
├── requirements.txt          المكتبات المطلوبة
├── .env.example              نموذج ملف المفاتيح (انسخيه باسم .env)
├── .streamlit/config.toml    ألوان الواجهة
├── assets/                   الشعار + الخط Tajawal + الملف التجريبي sample.pdf
└── src/
    ├── config.py             الإعدادات وبيانات الفريق
    ├── document_processor.py تحميل PDF والتحقق منه وتقسيمه
    ├── vector_store.py       Embeddings + FAISS + Retriever
    ├── prompts.py            Prompt Templates
    ├── qa_chain.py           سلاسل LCEL + Structured Output + الذاكرة
    ├── database.py           قاعدة بيانات SQLite
    ├── errors.py             معالجة الأخطاء
    └── ui_styles.py          تصميم الواجهة
```

## الحصول على مفتاح Gemini API (مجاني)
1. ادخلي على https://aistudio.google.com/apikey بحساب Google.
2. اضغطي **Create API key** وانسخي المفتاح.
3. انسخي ملف `.env.example` باسم `.env` وضعي المفتاح:
   `GOOGLE_API_KEY=المفتاح`
4. لا ترسلي ملف `.env` لأي أحد ولا ترفعيه على GitHub (موجود في `.gitignore`).

## التشغيل
```bash
python -m venv venv
venv\Scripts\activate          # ويندوز   |   source venv/bin/activate  (ماك)
pip install -r requirements.txt
streamlit run app.py
```

## النشر على Streamlit Community Cloud (لرابط الباركود)
1. ارفعي المجلد على GitHub (بدون ملف `.env`).
2. من https://share.streamlit.io اختاري **Create app** ثم المستودع وملف `app.py`.
3. في خانة **App URL** اكتبي: `pmu-smart-pdf` ليصبح الرابط `https://pmu-smart-pdf.streamlit.app` (نفس رابط الباركود في العرض والتقرير).
4. من **Advanced settings → Secrets** أضيفي: `GOOGLE_API_KEY = "المفتاح"`.

## المكتبات الخارجية المستخدمة
LangChain (core, community, text-splitters, google-genai) · Google Gemini API · FAISS (Meta) · pypdf · Streamlit · SQLite · Pydantic · python-dotenv · خط Tajawal (رخصة OFL).
