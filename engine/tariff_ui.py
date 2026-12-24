import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from engine.defaults import get_default_competitors

def render_tab5(results: dict, steady_row: pd.Series, proposed_yr1_tuition: float, program_years: int, include_input_vat: bool):
    st.subheader("🎯 Tanzania Market Tariff Positioning & Dynamic Profit Simulator")
    comp_df = st.data_editor(get_default_competitors(), num_rows="dynamic", use_container_width=True)

    priv_peers = comp_df[comp_df["Category"] == "Private"]["Annual_Tuition_TZS"]
    avg_private_comp = priv_peers.mean() if not priv_peers.empty else proposed_yr1_tuition

    s1, s2 = st.columns(2)
    with s1:
        target_margin = st.slider("1. Fluctuate Target Profit Margin (%)", 1, 50, 20, 1) / 100.0
    with s2:
        comp_undercut = st.slider("2. Undercut Private Competitors By (%)", 2, 25, 8, 1) / 100.0

    # Option 1: Basic Cash Operating Cost + Fluctuating Profit Margin
    basic_cash_unit = steady_row["Unit_Cost_Owned_TZS"] * 0.78
    tariff_basic = round((basic_cash_unit / (1.0 - target_margin)), -4)
    profit_basic = tariff_basic - basic_cash_unit
    margin_basic_pct = (profit_basic / tariff_basic) * 100 if tariff_basic > 0 else 0.0
    vs_comp_1 = ((tariff_basic - avg_private_comp) / avg_private_comp) * 100

    # Option 2: Below Competitors + Positive Profit (Incremental Cost + Scale Target)
    tariff_comp = round(avg_private_comp * (1.0 - comp_undercut), -4)
    inc_unit = (results["priced_curriculum"]["Total_Module_Direct_Cost_Per_Student_TZS"].sum() / program_years) * (1.18 if include_input_vat else 1.0) + 145_000
    profit_comp = tariff_comp - inc_unit
    margin_comp_pct = (profit_comp / tariff_comp) * 100 if tariff_comp > 0 else 0.0
    fixed_pool = max(0.0, (basic_cash_unit - inc_unit) * steady_row["Active_Students"])
    scale_n = int(round(fixed_pool / max(1.0, profit_comp * (1.0 - target_margin))))

    # Option 3: Full New-Build Cost + Fluctuating Profit Margin
    tariff_build = round((steady_row["Unit_Cost_NewBuild_TZS"] / (1.0 - target_margin)), -4)
    profit_build = tariff_build - steady_row["Unit_Cost_NewBuild_TZS"]
    margin_build_pct = (profit_build / tariff_build) * 100 if tariff_build > 0 else 0.0
    vs_comp_3 = ((tariff_build - avg_private_comp) / avg_private_comp) * 100

    def card(title, tariff, cost_base, prof, m_pct, c_note, s_note, hex_col):
        bg, fg = ("#dcfce7", "#166534") if m_pct >= 0 else ("#fee2e2", "#991b1b")
        st.markdown(
            f'<div style="background:#fff;border-left:6px solid {hex_col};border-radius:12px;padding:16px;box-shadow:0 4px 12px rgba(0,0,0,0.08);margin-bottom:10px;">'
            f'<div style="font-size:12px;font-weight:700;color:#475569;text-transform:uppercase;">{title}</div>'
            f'<div style="font-size:24px;font-weight:800;color:#0f172a;margin:4px 0;">TZS {tariff:,.0f} <span style="font-size:12px;color:#64748b;">/ yr</span></div>'
            f'<div style="display:inline-block;background:{bg};color:{fg};font-weight:700;font-size:12px;padding:3px 10px;border-radius:20px;margin-bottom:8px;">PROFIT: {m_pct:+.1f}% (TZS {prof:,.0f}/student)</div>'
            f'<div style="font-size:12px;color:#334155;line-height:1.5;">• <b>Cost Base:</b> TZS {cost_base:,.0f}<br>• <b>Market:</b> {c_note}<br>• <b>Scale Insight:</b> {s_note}</div></div>',
            unsafe_allow_html=True,
        )

    c1, c2, c3 = st.columns(3)
    with c1:
        card("1. Basic Operating + Profit", tariff_basic, basic_cash_unit, profit_basic, margin_basic_pct, f"{vs_comp_1:+.1f}% vs. Peers", f"Guaranteed {target_margin*100:.0f}% cash profit", "#2563eb")
    with c2:
        card("2. Below Peers + Profit", tariff_comp, inc_unit, profit_comp, margin_comp_pct, f"-{comp_undercut*100:.0f}% Below Peers (TZS {avg_private_comp:,.0f})", f"Full fixed profit at {scale_n} students", "#16a34a")
    with c3:
        card("3. Full New-Build + Profit", tariff_build, steady_row["Unit_Cost_NewBuild_TZS"], profit_build, margin_build_pct, f"{vs_comp_3:+.1f}% vs. Peers", f"Covers new build + {target_margin*100:.0f}% profit", "#d97706")

    g1, g2, g3 = st.columns(3)
    for col_box, lbl, m_val, b_col in [(g1, "1. Basic Margin (%)", margin_basic_pct, "#2563eb"), (g2, "2. Competitive Margin (%)", margin_comp_pct, "#16a34a"), (g3, "3. New-Build Margin (%)", margin_build_pct, "#d97706")]:
        fig_g = go.Figure(go.Indicator(mode="gauge+number", value=m_val, number={"suffix": "%", "font": {"size": 22}}, title={"text": lbl, "font": {"size": 13}}, gauge={"axis": {"range": [0, 100]}, "bar": {"color": b_col}}))
        fig_g.update_layout(height=200, margin=dict(l=15, r=15, t=35, b=10))
        col_box.plotly_chart(fig_g, use_container_width=True)

    bench_df = pd.concat([comp_df[["Institution", "Category", "Annual_Tuition_TZS"]], pd.DataFrame([
        {"Institution": "OUR LOCAL TARIFF (Yr 1)", "Category": "Our Tariff", "Annual_Tuition_TZS": proposed_yr1_tuition},
        {"Institution": "1. Basic Cost + Profit", "Category": "Recommended Options", "Annual_Tuition_TZS": tariff_basic},
        {"Institution": "2. Below Peers (+Profit)", "Category": "Recommended Options", "Annual_Tuition_TZS": tariff_comp},
        {"Institution": "Break-Even (Owned)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Owned_TZS"]},
        {"Institution": "Break-Even (Rented)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Rented_TZS"]},
        {"Institution": "Break-Even (New Build)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_NewBuild_TZS"]},
    ])], ignore_index=True)
    st.plotly_chart(px.bar(bench_df.sort_values("Annual_Tuition_TZS"), x="Annual_Tuition_TZS", y="Institution", color="Category", orientation="h", title="Market Tariff Positioning vs. Internal Cost Floors (TZS)"), use_container_width=True)
