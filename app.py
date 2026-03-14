import streamlit as st
import time
import plotly.graph_objects as go

# ─── PAGE CONFIG ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NutriVision — AI Meal Tracker",
    page_icon=":material/restaurant:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── NUTRITION DATABASE (per 100 g) ───────────────────────────────────────────
NUTRITION_DB = {
    "Chicken Breast": {"icon": '<i class="fa-solid fa-drumstick-bite" style="color:#fb923c;font-size:1.75rem;"></i>', "calories": 165, "protein": 31.0, "carbs":  0.0, "fat": 3.6},
    "White Rice":     {"icon": '<i class="fa-solid fa-bowl-rice"       style="color:#fbbf24;font-size:1.75rem;"></i>', "calories": 130, "protein":  2.7, "carbs": 28.2, "fat": 0.3},
    "Broccoli":       {"icon": '<i class="fa-solid fa-seedling"        style="color:#4ade80;font-size:1.75rem;"></i>', "calories":  34, "protein":  2.8, "carbs":  6.6, "fat": 0.4},
}
DEFAULT_PORTIONS = {"Chicken Breast": 150, "White Rice": 200, "Broccoli": 80}

# ─── SESSION STATE ────────────────────────────────────────────────────────────
if "analyzed"       not in st.session_state: st.session_state.analyzed       = False
if "analyze_count"  not in st.session_state: st.session_state.analyze_count  = 0

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def calc_nutrition(portions: dict) -> dict:
    t = dict(calories=0.0, protein=0.0, carbs=0.0, fat=0.0)
    for name, g in portions.items():
        f = g / 100.0
        for k in t:
            t[k] += NUTRITION_DB[name][k] * f
    return {k: round(v, 1) for k, v in t.items()}

def macro_bar_html(label: str, value: float, total: float, color: str) -> str:
    pct = min(int(value / total * 100), 100) if total > 0 else 0
    return f"""
    <div style="margin:.55rem 0;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:.3rem;">
        <span style="color:#9ca3af;font-size:.82rem;font-weight:500;">{label}</span>
        <span style="color:#f1f5f9;font-weight:700;font-size:.92rem;">{value} g &nbsp;<span style="color:#6b7280;font-weight:400;font-size:.75rem;">({pct}%)</span></span>
      </div>
      <div style="background:#1e293b;border-radius:6px;height:7px;overflow:hidden;">
        <div style="background:{color};border-radius:6px;height:7px;width:{pct}%;"></div>
      </div>
    </div>"""

# ─── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }

.stApp { background: #0d1117; }

.block-container {
  padding-top: 1.5rem !important;
  padding-bottom: 2rem !important;
  max-width: 1280px !important;
}

/* ── Header ─────────────────────────────────────────────── */
.nv-header {
  background: linear-gradient(135deg, #0f2027 0%, #1a3a4a 55%, #1e4d6b 100%);
  border-radius: 18px;
  padding: 1.6rem 2.2rem;
  margin-bottom: 1.4rem;
  border: 1px solid rgba(99,179,237,.18);
  box-shadow: 0 8px 32px rgba(0,0,0,.45);
}

/* ── Workflow bar ────────────────────────────────────────── */
.nv-flow {
  display: flex;
  align-items: center;
  background: #111827;
  border: 1px solid #1f2937;
  border-radius: 12px;
  padding: .55rem 1.2rem;
  margin-bottom: 1.4rem;
  flex-wrap: wrap;
  gap: .15rem;
}
.nv-step {
  display: flex; align-items: center;
  font-size: .78rem; color: #4b5563;
  padding: .25rem .5rem; border-radius: 6px;
}
.nv-step.active { color: #93c5fd; font-weight: 700; background: rgba(59,130,246,.1); }
.nv-step.done   { color: #6ee7b7; }
.nv-step-num {
  width: 20px; height: 20px; border-radius: 50%;
  background: #1f2937; color: #6b7280;
  font-size: .65rem; font-weight: 700;
  display: inline-flex; align-items: center; justify-content: center;
  margin-right: .35rem; flex-shrink: 0;
}
.nv-step.active .nv-step-num { background: #3b82f6; color: #fff; }
.nv-step.done   .nv-step-num { background: #064e3b; color: #6ee7b7; }
.nv-divider { color: #374151; padding: 0 .15rem; font-size: .85rem; }

/* ── Section titles ──────────────────────────────────────── */
.nv-sec {
  font-size: 1rem; font-weight: 700; color: #e2e8f0;
  margin-bottom: .85rem; padding-bottom: .5rem;
  border-bottom: 1.5px solid #1f2937;
  display: flex; align-items: center; gap: .5rem;
}
.nv-badge {
  background: rgba(72,187,120,.1); border: 1px solid rgba(72,187,120,.35);
  color: #6ee7b7; font-size: .68rem; font-weight: 700;
  padding: .15rem .55rem; border-radius: 20px; letter-spacing: .06em;
}

/* ── Calorie + macro cards ───────────────────────────────── */
.nv-calorie-box {
  text-align: center;
  background: rgba(52,211,153,.06);
  border: 1px solid rgba(52,211,153,.22);
  border-radius: 14px;
  padding: 1.25rem;
  margin-bottom: 1rem;
}
.nv-macro-row {
  display: grid; grid-template-columns: repeat(3,1fr);
  gap: .5rem; margin-bottom: 1rem;
}
.nv-macro-card {
  background: #111827; border: 1px solid #1f2937;
  border-radius: 10px; padding: .7rem; text-align: center;
}
.nv-macro-val { font-size: 1.25rem; font-weight: 800; }
.nv-macro-lbl {
  font-size: .68rem; color: #6b7280;
  text-transform: uppercase; letter-spacing: .07em; margin-top: .15rem;
}

/* ── Placeholder panel ───────────────────────────────────── */
.nv-placeholder {
  background: #111827; border: 2px dashed #1f2937;
  border-radius: 16px; padding: 2.5rem 1.5rem;
  text-align: center; min-height: 420px;
  display: flex; flex-direction: column;
  align-items: center; justify-content: center;
}

/* ── Buttons ─────────────────────────────────────────────── */
.stButton > button {
  background: linear-gradient(135deg, #1d4ed8, #3b82f6) !important;
  color: #fff !important; border: none !important;
  border-radius: 10px !important; padding: .6rem 1.25rem !important;
  font-size: .9rem !important; font-weight: 700 !important;
  width: 100% !important;
  box-shadow: 0 2px 12px rgba(59,130,246,.25) !important;
  transition: all .2s ease !important;
}
.stButton > button:hover {
  background: linear-gradient(135deg, #1e40af, #2563eb) !important;
  box-shadow: 0 4px 22px rgba(59,130,246,.5) !important;
  transform: translateY(-1px) !important;
}

/* ── Number inputs ───────────────────────────────────────── */
.stNumberInput > div > div > input {
  background: #111827 !important; border: 1px solid #374151 !important;
  color: #f1f5f9 !important; border-radius: 8px !important;
  font-size: .9rem !important; font-weight: 600 !important;
  text-align: center !important;
}
.stNumberInput > div > div > input:focus {
  border-color: #3b82f6 !important;
  box-shadow: 0 0 0 2px rgba(59,130,246,.2) !important;
}

/* ── File uploader ───────────────────────────────────────── */
[data-testid="stFileUploader"] {
  background: #111827 !important;
  border: 2px dashed #1f2937 !important;
  border-radius: 12px !important;
}
[data-testid="stFileUploader"]:hover {
  border-color: #3b82f6 !important;
}

/* ── Image display ───────────────────────────────────────── */
[data-testid="stImage"] img {
  border-radius: 12px;
  border: 1px solid #1f2937;
}

/* ── Hide Streamlit chrome ───────────────────────────────── */
#MainMenu, footer, header, .stDeployButton { visibility: hidden !important; }

/* ── HR ──────────────────────────────────────────────────── */
hr { border-color: #1f2937 !important; margin: .35rem 0 !important; }
</style>
""", unsafe_allow_html=True)

# ─── ICON LIBRARY (Font Awesome 6 Free via cdnjs) ─────────────────────────────
st.markdown('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">', unsafe_allow_html=True)

# ─── HEADER ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="nv-header">
  <div style="display:flex;align-items:center;gap:1.2rem;">
    <span style="width:3rem;display:inline-flex;align-items:center;justify-content:center;">
      <i class="fa-solid fa-utensils" style="color:#4ade80;font-size:2.1rem;"></i>
    </span>
    <div>
      <div style="font-size:1.9rem;font-weight:800;color:#fff;letter-spacing:-.02em;line-height:1.1;">
        NutriVision
        <span style="font-size:.82rem;font-weight:400;color:#93c5fd;letter-spacing:0;">&nbsp; Prototype</span>
      </div>
      <div style="font-size:.88rem;color:#7dd3fc;margin-top:.3rem;">
        AI Meal Recognition &amp; Nutrition Tracking
      </div>
    </div>
    <div style="margin-left:auto;text-align:right;">
      <div style="font-size:.68rem;color:#4b5563;letter-spacing:.06em;text-transform:uppercase;">Demo Mode</div>
      <div style="font-size:.8rem;color:#93c5fd;font-weight:600;margin-top:.15rem;">Static Analysis</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ─── WORKFLOW PROGRESS BAR ────────────────────────────────────────────────────
analyzed = st.session_state.analyzed

_steps = [
    ("1", "Upload Photo",    "done"        if analyzed else "active"),
    ("2", "Preview",         "done"        if analyzed else "not-started"),
    ("3", "AI Analysis",     "done"        if analyzed else "not-started"),
    ("4", "Edit Portions",   "active"      if analyzed else "not-started"),
    ("5", "Nutrition Report","active"      if analyzed else "not-started"),
]
_flow = '<div class="nv-flow">'
for i, (num, label, state) in enumerate(_steps):
    icon = "✓" if state == "done" else num
    _flow += f'<div class="nv-step {state}"><span class="nv-step-num">{icon}</span>{label}</div>'
    if i < len(_steps) - 1:
        _flow += '<span class="nv-divider">›</span>'
_flow += "</div>"
st.markdown(_flow, unsafe_allow_html=True)

# ─── MAIN COLUMNS ─────────────────────────────────────────────────────────────
left_col, right_col = st.columns([1, 1.1], gap="large")

# ── LEFT: Upload + Preview ────────────────────────────────────────────────────
with left_col:
    st.markdown('<div class="nv-sec"><i class="fa-solid fa-camera" style="color:#93c5fd;margin-right:.45rem;"></i>Meal Photo</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Upload meal image",
        type=["jpg", "jpeg", "png", "webp"],
        label_visibility="collapsed",
        help="Drag & drop or click to upload your meal photo (JPG · PNG · WEBP)",
    )

    if uploaded:
        st.image(uploaded, use_container_width=True)
        st.markdown('<div style="height:.6rem;"></div>', unsafe_allow_html=True)

        btn_c1, btn_c2 = st.columns([3, 1])
        with btn_c1:
            analyze_btn = st.button("Analyze Meal", use_container_width=True)
        with btn_c2:
            reset_btn = st.button("↺ Reset", use_container_width=True, help="Start over")

        if analyze_btn:
            with st.spinner(""):
                bar = st.progress(0,  text="Scanning food items in image…")
                time.sleep(0.75)
                bar.progress(33, text="Estimating portion sizes…")
                time.sleep(0.8)
                bar.progress(66, text="Fetching nutritional data…")
                time.sleep(0.7)
                bar.progress(100, text="Analysis complete!")
                time.sleep(0.45)
                bar.empty()
            st.session_state.analyzed      = True
            st.session_state.analyze_count += 1
            st.rerun()

        if reset_btn:
            st.session_state.analyzed = False
            st.rerun()
    else:
        st.markdown("""
        <div style="background:#111827;border:2px dashed #1f2937;border-radius:12px;
                    padding:4rem 1.5rem;text-align:center;margin-top:.4rem;">
          <div style="margin-bottom:.75rem;"><i class="fa-solid fa-camera" style="color:#374151;font-size:3rem;"></i></div>
          <div style="color:#d1d5db;font-weight:600;font-size:.95rem;margin-top:.15rem;">
            Drop your meal photo here
          </div>
          <div style="color:#4b5563;font-size:.8rem;margin-top:.4rem;">
            Supports JPG · PNG · WEBP
          </div>
        </div>
        """, unsafe_allow_html=True)

# ── RIGHT: Analysis Results ───────────────────────────────────────────────────
with right_col:
    if not analyzed:
        # ── Placeholder state ──────────────────────────────────────────────────
        st.markdown("""
        <div class="nv-placeholder">
          <div style="margin-bottom:1rem;"><i class="fa-solid fa-robot" style="color:#374151;font-size:3rem;"></i></div>
          <div style="color:#e2e8f0;font-weight:700;font-size:1.05rem;">Ready to analyze</div>
          <div style="color:#6b7280;font-size:.83rem;margin-top:.5rem;max-width:260px;line-height:1.65;">
            Upload a meal photo, then click
            <strong style="color:#60a5fa;">Analyze Meal</strong>
            to detect food items and view your full nutrition breakdown.
          </div>
          <div style="margin-top:1.6rem;padding:1rem 1.2rem;background:#0d1117;
                      border-radius:10px;width:100%;max-width:290px;border:1px solid #1f2937;">
            <div style="font-size:.68rem;color:#4b5563;font-weight:700;
                        letter-spacing:.1em;text-transform:uppercase;margin-bottom:.65rem;">
              What you'll get
            </div>
            <div style="font-size:.82rem;color:#9ca3af;line-height:2.3;">
              <i class="fa-solid fa-circle-check" style="color:#60a5fa;font-size:.75rem;"></i> &nbsp;AI-detected food items<br>
              <i class="fa-solid fa-circle-check" style="color:#60a5fa;font-size:.75rem;"></i> &nbsp;Editable portion weights<br>
              <i class="fa-solid fa-circle-check" style="color:#60a5fa;font-size:.75rem;"></i> &nbsp;Calories &amp; macronutrients<br>
              <i class="fa-solid fa-circle-check" style="color:#60a5fa;font-size:.75rem;"></i> &nbsp;Protein · Carbs · Fat chart
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

    else:
        # ── Detected Foods ────────────────────────────────────────────────────
        st.markdown(
            '<div class="nv-sec"><i class="fa-solid fa-magnifying-glass" style="color:#93c5fd;margin-right:.45rem;"></i>Detected Foods '
            '<span class="nv-badge">AI DETECTED</span></div>',
            unsafe_allow_html=True,
        )

        # Explanation note
        st.markdown(
            '<div style="background:rgba(59,130,246,.07);border:1px solid rgba(59,130,246,.18);'
            'border-radius:8px;padding:.55rem .9rem;font-size:.78rem;color:#93c5fd;margin-bottom:.85rem;">'
            '<i class="fa-solid fa-pen" style="margin-right:.4rem;"></i>You can edit the gram values below — nutrition recalculates instantly.</div>',
            unsafe_allow_html=True,
        )

        ac = st.session_state.analyze_count  # used to reset widget state on re-analysis
        portions: dict[str, float] = {}

        for food, default_g in DEFAULT_PORTIONS.items():
            db = NUTRITION_DB[food]
            fc, ic = st.columns([3, 2])
            with fc:
                st.markdown(f"""
                <div style="display:flex;align-items:center;padding-top:.4rem;padding-bottom:.2rem;">
                  <span style="margin-right:.65rem;display:inline-flex;align-items:center;width:2.2rem;">{db['icon']}</span>
                  <div>
                    <div style="font-weight:600;color:#f1f5f9;font-size:.9rem;">{food}</div>
                    <div style="color:#6b7280;font-size:.7rem;">{db['calories']} kcal per 100 g</div>
                  </div>
                </div>""", unsafe_allow_html=True)
            with ic:
                g = st.number_input(
                    f"grams_{food}",
                    min_value=0, max_value=2000,
                    value=default_g, step=5,
                    key=f"inp_{food}_{ac}",
                    label_visibility="collapsed",
                )
                st.markdown(
                    '<div style="text-align:center;color:#6b7280;font-size:.68rem;margin-top:-.4rem;">grams</div>',
                    unsafe_allow_html=True,
                )
            portions[food] = g
            st.markdown("<hr>", unsafe_allow_html=True)

        # ── Nutrition Summary ─────────────────────────────────────────────────
        n            = calc_nutrition(portions)
        total_macros = n["protein"] + n["carbs"] + n["fat"]

        st.markdown(
            '<div class="nv-sec" style="margin-top:.9rem;"><i class="fa-solid fa-chart-pie" style="color:#93c5fd;margin-right:.45rem;"></i>Nutrition Summary</div>',
            unsafe_allow_html=True,
        )

        # Total calories
        st.markdown(f"""
        <div class="nv-calorie-box">
          <div style="font-size:2.9rem;font-weight:800;color:#34d399;line-height:1;">{n['calories']}</div>
          <div style="font-size:.72rem;font-weight:700;color:#34d399;letter-spacing:.14em;margin-top:.3rem;">
            TOTAL CALORIES · KCAL
          </div>
        </div>
        """, unsafe_allow_html=True)

        # Macro summary cards
        st.markdown(f"""
        <div class="nv-macro-row">
          <div class="nv-macro-card">
            <div class="nv-macro-val" style="color:#60a5fa;">{n['protein']} g</div>
            <div class="nv-macro-lbl">Protein</div>
          </div>
          <div class="nv-macro-card">
            <div class="nv-macro-val" style="color:#4ade80;">{n['carbs']} g</div>
            <div class="nv-macro-lbl">Carbs</div>
          </div>
          <div class="nv-macro-card">
            <div class="nv-macro-val" style="color:#fb923c;">{n['fat']} g</div>
            <div class="nv-macro-lbl">Fat</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        # Progress bars
        if total_macros > 0:
            st.markdown(macro_bar_html("Protein",       n["protein"], total_macros, "#60a5fa"), unsafe_allow_html=True)
            st.markdown(macro_bar_html("Carbohydrates", n["carbs"],   total_macros, "#4ade80"), unsafe_allow_html=True)
            st.markdown(macro_bar_html("Fat",           n["fat"],     total_macros, "#fb923c"), unsafe_allow_html=True)

        # Donut chart
        if total_macros > 0:
            fig = go.Figure(data=[go.Pie(
                labels=["Protein", "Carbs", "Fat"],
                values=[n["protein"], n["carbs"], n["fat"]],
                hole=0.60,
                marker=dict(
                    colors=["#60a5fa", "#4ade80", "#fb923c"],
                    line=dict(color="#0d1117", width=3),
                ),
                textinfo="label+percent",
                textfont=dict(size=11, color="#e2e8f0"),
                hovertemplate="%{label}: %{value} g (%{percent})<extra></extra>",
                pull=[0.02, 0.02, 0.02],
            )])
            fig.update_layout(
                showlegend=False,
                margin=dict(t=10, b=10, l=10, r=10),
                height=195,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                annotations=[dict(
                    text=f"<b>{total_macros:.0f} g</b>",
                    x=0.5, y=0.5,
                    font=dict(size=15, color="#f1f5f9"),
                    showarrow=False,
                )],
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        # Footer note
        st.markdown(
            '<div style="text-align:center;color:#374151;font-size:.72rem;margin-top:.5rem;">'
            'Nutritional values are estimates based on standard 100 g references.</div>',
            unsafe_allow_html=True,
        )
