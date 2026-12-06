"""
ui_styles.py
------------
تصميم الواجهة (CSS) بالهوية البصرية للمشروع: بنفسجي فاتح + زهري بارد لطيف، وخط Tajawal.
نفس الألوان مستخدمة في العرض التقديمي والتقرير النهائي.
"""
from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

PALETTE = {
    "plum": "#4E3F8F",      # بنفسجي داكن — العناوين
    "violet": "#8B7BD8",    # بنفسجي — اللون الأساسي
    "lilac": "#C9BDF2",     # ليلكي — الحدود
    "lavender": "#EFEAFD",  # بنفسجي فاتح جداً — البطاقات
    "pink": "#EC9EC0",      # زهري بارد — اللون المساند
    "blush": "#FBE3EF",     # زهري فاتح
    "mist": "#FBF9FF",      # الخلفية
    "ink": "#2F2A4A",       # النص
    "muted": "#7C7699",     # النص الثانوي
}


@lru_cache(maxsize=1)
def font_faces(fonts_dir: str) -> str:
    weights = {"Regular": 400, "Medium": 500, "Bold": 700, "ExtraBold": 800}
    css = []
    for name, weight in weights.items():
        path = Path(fonts_dir) / f"Tajawal-{name}.ttf"
        if path.exists():
            b64 = base64.b64encode(path.read_bytes()).decode()
            css.append(
                f"@font-face{{font-family:'Tajawal';font-weight:{weight};font-style:normal;"
                f"src:url(data:font/ttf;base64,{b64}) format('truetype');}}"
            )
    return "\n".join(css)


def image_b64(path: Path) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode() if Path(path).exists() else ""


def build_css(fonts_dir: Path) -> str:
    p = PALETTE
    return f"""
<style>
{font_faces(str(fonts_dir))}

html, body, p, h1, h2, h3, h4, h5, h6, label, li, button, input, textarea, select,
.stMarkdown, .stText, [data-testid="stMarkdownContainer"], [data-baseweb="tab"] {{
    font-family: 'Tajawal', sans-serif !important;
}}
[data-testid="stIconMaterial"], .material-symbols-rounded {{ font-family: 'Material Symbols Rounded' !important; }}

/* بدون شريط جانبي */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {{ display: none !important; }}

/* اتجاه عربي */
[data-testid="stMainBlockContainer"], .block-container {{ direction: rtl; text-align: right; }}
[data-testid="stMainBlockContainer"] {{ padding-top: 1.4rem; max-width: 1200px; }}

/* الخلفية */
[data-testid="stAppViewContainer"] {{
    background:
      radial-gradient(800px 420px at 100% -10%, {p['lavender']} 0%, transparent 60%),
      radial-gradient(700px 400px at -10% 105%, {p['blush']} 0%, transparent 60%),
      {p['mist']};
}}
[data-testid="stHeader"] {{ background: transparent; }}

/* الترويسة */
.hero {{
    position: relative; overflow: hidden;
    background: linear-gradient(120deg, #FFFFFF 0%, {p['lavender']} 60%, {p['blush']} 100%);
    border: 1px solid {p['lilac']}; border-radius: 28px;
    padding: 1.5rem 2rem 1.3rem; margin-bottom: 1rem;
    box-shadow: 0 18px 40px -26px rgba(78,63,143,.55);
}}
.hero-top {{ display: flex; align-items: center; justify-content: space-between; gap: 1.5rem; }}
.hero::after {{ content:''; position:absolute; width:280px; height:280px; border-radius:50%;
    background: radial-gradient(circle, {p['pink']}55 0%, transparent 70%); left:-90px; top:-110px; }}
.hero h1 {{ color: {p['plum']}; font-weight: 800; font-size: 2rem; margin: .2rem 0 .1rem; line-height: 1.35; }}
.hero .en {{ color: {p['violet']}; font-weight: 700; letter-spacing: .3px; direction: ltr; text-align: right; }}
.hero .meta {{ margin-top: .6rem; display:flex; flex-wrap: wrap; gap: .4rem; }}
.pill {{ background: #fff; border: 1px solid {p['lilac']}; color: {p['plum']};
    border-radius: 999px; padding: 4px 12px; font-size: .85rem; font-weight: 500; }}
.pill.dark {{ background: linear-gradient(135deg, {p['violet']}, {p['pink']}); color: #fff; border: none; display:inline-block; }}
.hero img {{ height: 88px; position: relative; z-index: 1; background:#fff; border-radius: 16px; padding: 8px 12px; }}

/* الفريق */
.team {{ display:grid; grid-template-columns: repeat(6, 1fr); gap:.5rem; margin-top: 1.1rem; position: relative; z-index: 1; }}
.member {{ background: rgba(255,255,255,.85); border: 1px solid {p['lilac']}; border-radius: 14px;
    padding: .45rem .6rem; text-align: center; }}
.member b {{ display:block; color: {p['plum']}; font-size: .88rem; font-weight: 700; }}
.member span {{ color: {p['muted']}; font-size: .78rem; direction: ltr; display:block; }}

/* الخطوات */
.stepper {{ display:flex; align-items:center; gap:.4rem; background:#fff; border:1px solid {p['lilac']};
    border-radius: 20px; padding: .8rem 1.1rem; margin: 0 0 1.1rem; }}
.st-item {{ display:flex; align-items:center; gap:.55rem; flex: none; }}
.st-dot {{ width: 34px; height: 34px; border-radius: 50%; display:flex; align-items:center; justify-content:center;
    font-weight: 800; background: {p['lavender']}; color: {p['muted']}; border: 2px solid {p['lilac']}; }}
.st-item.done .st-dot {{ background: {p['violet']}; color:#fff; border-color: {p['violet']}; }}
.st-item.active .st-dot {{ background: #fff; color: {p['plum']}; border-color: {p['pink']};
    box-shadow: 0 0 0 5px {p['blush']}; animation: pulse 1.8s infinite; }}
.st-text b {{ display:block; color: {p['plum']}; font-size: .92rem; }}
.st-text span {{ color: {p['muted']}; font-size: .78rem; }}
.st-item.todo .st-text b {{ color: {p['muted']}; }}
.st-line {{ flex: 1; height: 3px; border-radius: 3px; background: {p['lavender']}; min-width: 20px; }}
.st-line.done {{ background: linear-gradient(90deg, {p['pink']}, {p['violet']}); }}
@keyframes pulse {{ 0%,100% {{ box-shadow: 0 0 0 4px {p['blush']}; }} 50% {{ box-shadow: 0 0 0 9px {p['blush']}88; }} }}

/* البطاقات */
.card {{
    background: #FFFFFF; border: 1px solid {p['lilac']}; border-radius: 22px;
    padding: 1.2rem 1.3rem; box-shadow: 0 10px 30px -24px rgba(78,63,143,.6);
}}
.card h3 {{ color: {p['plum']}; font-weight: 800; font-size: 1.15rem; margin: 0 0 .3rem; }}
.card p {{ color: {p['muted']}; margin: 0; font-size: .95rem; }}
.icon-bubble {{ width: 44px; height: 44px; border-radius: 14px; display:flex; align-items:center; justify-content:center;
    background: linear-gradient(135deg, {p['violet']}, {p['pink']}); color:#fff; font-size: 1.3rem; margin-bottom: .6rem; }}
.section-title {{ color: {p['plum']}; font-weight: 800; font-size: 1.2rem; margin: 1.4rem 0 .6rem; }}

/* شريط معلومات الملف */
.docbar {{ display:flex; flex-wrap: wrap; align-items:center; gap: .6rem; background:#fff; border:1px solid {p['lilac']};
    border-radius: 18px; padding: .7rem 1rem; margin-bottom: .8rem; }}
.docbar .name {{ font-weight: 800; color: {p['plum']}; margin-left: auto; }}
.stat {{ background: {p['lavender']}; color: {p['plum']}; border-radius: 12px; padding: 4px 12px; font-size: .85rem; font-weight: 700; }}

/* الأزرار */
.stButton > button, .stDownloadButton > button, [data-testid="stPopover"] button {{
    border-radius: 14px; border: 1px solid {p['lilac']}; background: #fff; color: {p['plum']};
    font-weight: 700; padding: .55rem 1rem; transition: all .2s ease;
}}
.stButton > button:hover {{ border-color: {p['violet']}; color: {p['violet']}; transform: translateY(-1px);
    box-shadow: 0 8px 18px -12px rgba(139,123,216,.9); }}
.stButton > button[kind="primary"] {{
    background: linear-gradient(135deg, {p['violet']} 0%, {p['pink']} 100%); color: #fff; border: none;
}}
.stButton > button[kind="primary"]:hover {{ color: #fff; filter: brightness(1.05); }}

/* رفع الملفات */
[data-testid="stFileUploaderDropzone"] {{ background: {p['lavender']}; border: 2px dashed {p['violet']}88; border-radius: 18px; }}

/* التبويبات */
.stTabs [data-baseweb="tab-list"] {{ gap: .4rem; background: #fff; padding: .35rem; border-radius: 16px; border: 1px solid {p['lilac']}; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 12px; padding: .4rem 1rem; color: {p['muted']}; font-weight: 700; }}
.stTabs [aria-selected="true"] {{ background: {p['lavender']}; color: {p['plum']} !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* المحادثة */
[data-testid="stChatMessage"] {{ background: #fff; border: 1px solid {p['lilac']}; border-radius: 18px; padding: .8rem 1rem; direction: rtl; }}
[data-testid="stChatInput"] textarea {{ direction: rtl; text-align: right; }}
[data-testid="stChatInput"] > div {{ border-radius: 16px; border-color: {p['lilac']}; }}
.badge {{ display:inline-block; border-radius: 999px; padding: 2px 10px; font-size: .78rem; font-weight: 700; margin: .4rem 0 0 .3rem; }}
.badge.page {{ background: {p['lavender']}; color: {p['plum']}; }}
.badge.high {{ background: #E6F5EF; color: #2E7D5B; }}
.badge.medium {{ background: #FFF3E3; color: #9A5B00; }}
.badge.low {{ background: {p['blush']}; color: #A23D6B; }}

.summary-title {{ color: {p['plum']}; font-weight: 800; font-size: 1.3rem; }}
.topic {{ display:inline-block; background: linear-gradient(135deg, {p['violet']}, {p['pink']}); color:#fff; border-radius: 999px; padding: 3px 12px; margin: 3px; font-size: .85rem; }}

.footer {{ text-align:center; color: {p['muted']}; font-size: .85rem; margin-top: 2rem; padding-top: 1rem; border-top: 1px solid {p['lilac']}; }}
/* الجوال */
@media (max-width: 768px) {{
  .hero {{ padding: 1.1rem 1rem; }}
  .hero-top {{ flex-direction: column-reverse; align-items: flex-start; gap: .8rem; }}
  .hero h1 {{ font-size: 1.45rem; }}
  .hero img {{ height: 64px; }}
  .team {{ grid-template-columns: repeat(2, 1fr); }}
  .stepper {{ flex-wrap: wrap; justify-content: space-between; row-gap: .7rem; }}
  .st-line {{ display: none; }}
  .st-item {{ width: 48%; }}
}}
</style>
"""


STEPS = [
    ("رفع الملف", "ملفك أو الملف التجريبي"),
    ("تجهيز الملف", "تقسيم + Embeddings"),
    ("اطرحي سؤالك", "بالعربي أو الإنجليزي"),
    ("الإجابة والمصدر", "صفحات + درجة ثقة"),
]


def stepper_html(current: int) -> str:
    """ميزة الخطوات: current = رقم الخطوة الحالية (0..4). ما قبلها مكتمل وما بعدها قادم."""
    parts = []
    for i, (title, sub) in enumerate(STEPS):
        state = "done" if i < current else ("active" if i == current else "todo")
        dot = "✓" if state == "done" else str(i + 1)
        parts.append(f'<div class="st-item {state}"><div class="st-dot">{dot}</div>'
                     f'<div class="st-text"><b>{title}</b><span>{sub}</span></div></div>')
        if i < len(STEPS) - 1:
            parts.append(f'<div class="st-line {"done" if i < current else ""}"></div>')
    return f'<div class="stepper">{"".join(parts)}</div>'
