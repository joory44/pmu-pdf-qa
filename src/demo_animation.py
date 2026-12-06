"""
demo_animation.py
-----------------
عرض توضيحي متحرك (HTML + CSS فقط، بدون استدعاء النموذج) يشرح للمستخدم طريقة عمل النظام:
رفع الملف -> تجهيزه -> السؤال -> الإجابة مع المصدر. يتكرر تلقائياً كل 16 ثانية.
"""
from __future__ import annotations

from pathlib import Path

from .ui_styles import PALETTE as P
from .ui_styles import font_faces

CYCLE = 16  # مدة الدورة بالثواني


def _appear(name: str, at: float) -> str:
    return (f"@keyframes {name}{{0%,{at}%{{opacity:0;transform:translateY(10px)}}"
            f"{at + 2.5}%,94%{{opacity:1;transform:none}}98%,100%{{opacity:0}}}}")


def _window(name: str, start: float, end: float) -> str:
    return (f"@keyframes {name}{{0%,{start}%{{opacity:0}}{start + 2}%,{end - 2}%{{opacity:1}}"
            f"{end}%,100%{{opacity:0}}}}")


def _dot(name: str, start: float) -> str:
    return (f"@keyframes {name}{{0%,{start}%{{background:#fff;color:{P['muted']};border-color:{P['lilac']}}}"
            f"{start + 2}%,95%{{background:{P['violet']};color:#fff;border-color:{P['violet']}}}"
            f"100%{{background:#fff;color:{P['muted']};border-color:{P['lilac']}}}}}")


def demo_html(fonts_dir: Path) -> str:
    starts = [2, 14, 44, 64]  # بداية كل خطوة (% من الدورة)
    captions = [
        "١. ارفعي ملف PDF أو اختاري الملف التجريبي",
        "٢. النظام يقسم الملف ويحوّله إلى Embeddings ويخزنها في FAISS",
        "٣. اكتبي سؤالك بالعربي أو الإنجليزي",
        "٤. Gemini يجيب من الملف فقط مع رقم الصفحة ودرجة الثقة",
    ]
    ends = starts[1:] + [97]
    kfs = [
        _appear("a_file", 2), _appear("a_q", 44), _appear("a_ans", 66),
        _appear("a_l1", 69), _appear("a_l2", 72), _appear("a_l3", 75), _appear("a_badge", 80),
        _window("a_think", 58, 66), _window("a_ready", 40, 97), _window("a_proc", 13, 40),
        "@keyframes a_prog{0%,13%{width:0}40%,100%{width:100%}}",
        "@keyframes a_type{0%,46%{width:0}58%,100%{width:205px}}",
        "@keyframes blink{0%,100%{opacity:.25}50%{opacity:1}}",
    ]
    kfs += [_dot(f"a_dot{i}", s) for i, s in enumerate(starts)]
    kfs += [_window(f"a_cap{i}", s, e) for i, (s, e) in enumerate(zip(starts, ends))]

    dots = "".join(
        f'<div class="sd"><i style="animation:a_dot{i} {CYCLE}s infinite">{i + 1}</i><span>{t}</span></div>'
        + ('<div class="sl"></div>' if i < 3 else "")
        for i, t in enumerate(["الرفع", "التجهيز", "السؤال", "الإجابة"])
    )
    caps = "".join(f'<div class="cap" style="animation:a_cap{i} {CYCLE}s infinite">{c}</div>' for i, c in enumerate(captions))

    return f"""<!DOCTYPE html><html dir="rtl"><head><meta charset="utf-8"><style>
{font_faces(str(fonts_dir))}
*{{box-sizing:border-box}} body{{margin:0;font-family:'Tajawal',sans-serif;background:transparent}}
{''.join(kfs)}
.win{{background:#fff;border:1px solid {P['lilac']};border-radius:22px;overflow:hidden;box-shadow:0 16px 36px -26px rgba(78,63,143,.6)}}
.bar{{display:flex;align-items:center;gap:6px;padding:10px 14px;background:linear-gradient(90deg,{P['lavender']},{P['blush']})}}
.bar b{{color:{P['plum']};font-size:14px;margin-right:6px}} .bar i{{width:10px;height:10px;border-radius:50%;background:#fff;display:inline-block}}
.steps{{display:flex;align-items:center;gap:6px;padding:12px 18px 4px}}
.sd{{display:flex;align-items:center;gap:6px;font-size:13px;color:{P['plum']};font-weight:700}}
.sd i{{font-style:normal;width:26px;height:26px;border-radius:50%;border:2px solid {P['lilac']};display:flex;align-items:center;justify-content:center;font-size:12px}}
.sl{{flex:1;height:2px;background:{P['lavender']}}}
.body{{padding:12px 18px 6px;height:292px}}
.file{{display:flex;align-items:center;gap:12px;background:{P['lavender']};border-radius:16px;padding:10px 14px;animation:a_file {CYCLE}s infinite}}
.file .ic{{width:40px;height:46px;border-radius:8px;background:linear-gradient(135deg,{P['violet']},{P['pink']});color:#fff;font-weight:800;font-size:11px;display:flex;align-items:flex-end;justify-content:center;padding-bottom:6px}}
.file .t{{flex:1}} .file b{{color:{P['plum']};font-size:14px}}
.prog{{height:6px;border-radius:6px;background:#fff;margin-top:6px;overflow:hidden}}
.prog div{{height:100%;background:linear-gradient(90deg,{P['pink']},{P['violet']});animation:a_prog {CYCLE}s infinite}}
.st{{position:relative;height:16px;font-size:12px;color:{P['muted']};margin-top:3px}}
.st span{{position:absolute;right:0;top:0}}
.q{{margin:12px 0 0 auto;width:fit-content;max-width:70%;background:{P['blush']};color:{P['ink']};border-radius:16px 4px 16px 16px;padding:8px 14px;font-size:14px;animation:a_q {CYCLE}s infinite}}
.q span{{display:inline-block;overflow:hidden;white-space:nowrap;vertical-align:bottom;animation:a_type {CYCLE}s steps(22) infinite}}
.think{{margin-top:10px;font-size:20px;color:{P['violet']};letter-spacing:3px;animation:a_think {CYCLE}s infinite;height:0;overflow:visible}}
.think b{{animation:blink 1s infinite}} .think b:nth-child(2){{animation-delay:.2s}} .think b:nth-child(3){{animation-delay:.4s}}
.ans{{margin-top:10px;max-width:82%;background:#fff;border:1px solid {P['lilac']};border-radius:4px 16px 16px 16px;padding:10px 14px;font-size:13.5px;color:{P['ink']};line-height:1.7;animation:a_ans {CYCLE}s infinite}}
.ans div{{opacity:0}} .l1{{animation:a_l1 {CYCLE}s infinite}} .l2{{animation:a_l2 {CYCLE}s infinite}} .l3{{animation:a_l3 {CYCLE}s infinite}}
.bd{{animation:a_badge {CYCLE}s infinite;margin-top:4px}}
.bd span{{display:inline-block;border-radius:999px;padding:1px 10px;font-size:11.5px;font-weight:700;margin-left:4px}}
.capw{{position:relative;height:42px;background:linear-gradient(90deg,{P['violet']},{P['pink']})}}
.cap{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;font-size:14.5px;opacity:0}}
</style></head><body>
<div class="win">
  <div class="bar"><i></i><i></i><i></i><b>عرض توضيحي — كيف يعمل النظام؟</b></div>
  <div class="steps">{dots}</div>
  <div class="body">
    <div class="file"><div class="ic">PDF</div><div class="t"><b>sample.pdf</b>
      <div class="prog"><div></div></div>
      <div class="st"><span style="animation:a_proc {CYCLE}s infinite">جاري التقسيم وإنشاء Embeddings…</span>
      <span style="animation:a_ready {CYCLE}s infinite;color:#2E7D5B;font-weight:700">✓ جاهز · 4 صفحات · 7 مقاطع</span></div></div></div>
    <div class="q"><span>ما هي مراحل نظام RAG؟</span></div>
    <div class="think"><b>●</b><b>●</b><b>●</b></div>
    <div class="ans">
      <div class="l1">يمر نظام RAG بخمس مراحل:</div>
      <div class="l2">تحميل المستند ← تقسيمه إلى مقاطع ← تحويلها إلى Embeddings</div>
      <div class="l3">← تخزينها في Vector Store ← استرجاع أقرب المقاطع للسؤال.</div>
      <div class="bd"><span style="background:{P['lavender']};color:{P['plum']}">صفحة 2</span><span style="background:#E6F5EF;color:#2E7D5B">ثقة عالية</span></div>
    </div>
  </div>
  <div class="capw">{caps}</div>
</div></body></html>"""
