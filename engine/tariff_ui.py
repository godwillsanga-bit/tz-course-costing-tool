import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from engine.defaults import get_default_competitors
from engine.report_gen import build_layperson_table, generate_word_brief

def render_tab5(results, steady_row, proposed_yr1_tuition, program_years, include_input_vat, program_name, regulator, proj_df, appr):
    st.subheader("🎯 Tanzania Market Tariff Positioning & Dynamic Profit Simulator")
    comp_df = st.data_editor(get_default_competitors(), num_rows="dynamic", use_container_width=True, key="comp_ed")
    priv = comp_df[comp_df["Category"] == "Private"]["Annual_Tuition_TZS"]
    avg_c = priv.mean() if not priv.empty else proposed_yr1_tuition

    s1, s2 = st.columns(2)
    t_m = s1.slider("1. Fluctuate Target Profit Margin (%)", 1, 50, 20, 1) / 100.0
    c_u = s2.slider("2. Undercut Private Competitors By (%)", 2, 25, 8, 1) / 100.0

    b_cost = steady_row["Unit_Cost_Owned_TZS"] * 0.78
    t1 = round((b_cost / (1.0 - t_m)), -4)
    p1, m1 = t1 - b_cost, ((t1 - b_cost) / t1) * 100 if t1 > 0 else 0.0

    t2 = round(avg_c * (1.0 - c_u), -4)
    inc_u = (results["priced_curriculum"]["Total_Module_Direct_Cost_Per_Student_TZS"].sum() / program_years) * (1.18 if include_input_vat else 1.0) + 145_000
    f_pool = max(0.0, (b_cost - inc_u) * steady_row["Active_Students"])
    req_n = int(np.ceil(f_pool / max(1.0, (t2 * (1.0 - t_m)) - inc_u)))
    u2 = inc_u + (f_pool / max(1, req_n))
    p2, m2 = t2 - u2, ((t2 - u2) / t2) * 100 if t2 > 0 else 0.0

    t3 = round((steady_row["Unit_Cost_NewBuild_TZS"] / (1.0 - t_m)), -4)
    p3, m3 = t3 - steady_row["Unit_Cost_NewBuild_TZS"], ((t3 - steady_row["Unit_Cost_NewBuild_TZS"]) / t3) * 100 if t3 > 0 else 0.0

    def kpi(col, title, tv, cv, pv, mv, n1, n2, hc):
        bg, fg = ("#dcfce7", "#166534") if mv >= 0 else ("#fee2e2", "#991b1b")
        col.markdown(f'<div style="background:#fff;border-left:6px solid {hc};border-radius:12px;padding:16px;box-shadow:0 4px 12px rgba(0,0,0,0.08);margin-bottom:10px;"><div style="font-size:12px;font-weight:700;color:#475569;">{title}</div><div style="font-size:24px;font-weight:800;color:#0f172a;">TZS {tv:,.0f} / yr</div><div style="display:inline-block;background:{bg};color:{fg};font-weight:700;font-size:12px;padding:3px 10px;border-radius:20px;margin:6px 0;">NET PROFIT: {mv:+.1f}% (TZS {pv:,.0f}/student)</div><div style="font-size:12px;color:#334155;">• <b>Cost Base:</b> TZS {cv:,.0f}<br>• <b>Market:</b> {n1}<br>• <b>Insight:</b> {n2}</div></div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    kpi(c1, "1. BASIC OPERATING + PROFIT", t1, b_cost, p1, m1, f"{((t1-avg_c)/avg_c)*100:+.1f}% vs. Peers", f"Guaranteed {t_m*100:.0f}% cash profit", "#2563eb")
    kpi(c2, "2. BELOW PEERS + TRUE NET PROFIT", t2, u2, p2, m2, f"-{c_u*100:.0f}% Below Peers (TZS {avg_c:,.0f})", f"Full net profit at {req_n} students ({int(np.ceil(req_n/program_years))}/yr)", "#16a34a")
    kpi(c3, "3. FULL NEW-BUILD + PROFIT", t3, steady_row["Unit_Cost_NewBuild_TZS"], p3, m3, f"{((t3-avg_c)/avg_c)*100:+.1f}% vs. Peers", f"Covers new build + {t_m*100:.0f}% profit", "#d97706")

    g1, g2, g3 = st.columns(3)
    for box, lbl, val, clr in [(g1, "1. Basic Margin (%)", m1, "#2563eb"), (g2, "2. Competitive Net Margin (%)", m2, "#16a34a"), (g3, "3. New-Build Margin (%)", m3, "#d97706")]:
        fig = go.Figure(go.Indicator(mode="gauge+number", value=val, number={"suffix": "%", "font": {"size": 22}}, title={"text": lbl, "font": {"size": 13}}, gauge={"axis": {"range": [0, 100]}, "bar": {"color": clr}}))
        fig.update_layout(height=200, margin=dict(l=15, r=15, t=35, b=10))
        box.plotly_chart(fig, use_container_width=True)

    bench = pd.concat([comp_df[["Institution", "Category", "Annual_Tuition_TZS"]], pd.DataFrame([
        {"Institution": "OUR LOCAL TARIFF (Yr 1)", "Category": "Our Tariff", "Annual_Tuition_TZS": proposed_yr1_tuition},
        {"Institution": "1. Basic Cost + Profit", "Category": "Recommended Options", "Annual_Tuition_TZS": t1},
        {"Institution": "2. Below Peers (+Net Profit)", "Category": "Recommended Options", "Annual_Tuition_TZS": t2},
        {"Institution": "Break-Even (Owned)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Owned_TZS"]},
        {"Institution": "Break-Even (Rented)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Rented_TZS"]},
        {"Institution": "Break-Even (New Build)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_NewBuild_TZS"]},
    ])], ignore_index=True)
    st.plotly_chart(px.bar(bench.sort_values("Annual_Tuition_TZS"), x="Annual_Tuition_TZS", y="Institution", color="Category", orientation="h", title="Market Tariff Positioning vs. Internal Cost Floors (TZS)"), use_container_width=True)

    st.markdown("### 📋 Plain-Language Management Interpretation Table")
    lay_df = build_layperson_table(program_name, steady_row, t1, p1, m1, t2, p2, m2, req_n, program_years, t3, p3, m3, avg_c)
    st.table(lay_df)
    st.download_button("📄 Download Executive Policy Brief (.docx Word Report)", generate_word_brief(program_name, regulator, proj_df, lay_df, appr), "Tanzania_Course_Tariff_Executive_Brief.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
