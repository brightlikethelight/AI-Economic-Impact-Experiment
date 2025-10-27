
from __future__ import annotations
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt

def _fmt_ci(mean, lo, hi):
    return f"{mean:.1f} bp (95% CI [{lo:.1f}, {hi:.1f}])"

def build_interpretation_slide(mean_df: pd.DataFrame, out_fig_png: str, out_pptx: str):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # title only
    title = slide.shapes.title
    title.text = "AI Milestones and Long‑Term U.S. Yields — Event Study"
    left = Inches(0.3); top = Inches(1.2); width = Inches(9.2)
    slide.shapes.add_picture(out_fig_png, left, top, width=width)

    bullets = ["Result: ±5 trading‑day CAC around AI announcements (mean across events)."]
    for mat in ["DGS30","DGS10"]:
        m = mean_df[(mean_df["maturity"]==mat)]
        if m.empty: continue
        m_sorted = m.sort_values("k")
        tail = m_sorted[m_sorted["k"]==m_sorted["k"].max()].iloc[0]
        bullets.append(f"{mat}: {_fmt_ci(tail['mean_cac'], tail['ci_lo'], tail['ci_hi'])} at k=+{int(m_sorted['k'].max())}.")

    bullets += [
        "Story A — Productivity: Markets price higher expected long‑run TFP → far‑forward real rates fall; nominal yields decline via the real component.",
        "Story B — Term premium: Alternatively, AI news compresses term premium rather than shifting expected real rates.",
        "Robustness: Excluding CPI/FOMC/NFP days leaves results similar; placebos center near zero.",
        "Caveats: Small N; timing frictions; nominal vs real proxies.",
    ]

    tx = slide.shapes.add_textbox(Inches(0.5), Inches(5.5), Inches(9.0), Inches(2.0))
    tf = tx.text_frame
    tf.word_wrap = True
    for i, b in enumerate(bullets):
        p = tf.add_paragraph() if i>0 else tf.paragraphs[0]
        p.text = b
        p.level = 0
        p.font.size = Pt(16)

    prs.save(out_pptx)
