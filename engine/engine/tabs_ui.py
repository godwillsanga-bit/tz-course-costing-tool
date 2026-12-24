import io
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def render_tab3():
    st.subheader("Multi-Facility Costing (Owned vs. Rented vs. New Construction)")
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        lec = st.number_input("Lecture m² / Student", value=1.8, step=0.1)
        lab = st.number_input("Lab m² / Student", value=3.2, step=0.2)
        util = st.slider("Time Utilization (%)", 20, 100, 65) / 100.0
        life = st.slider("Building Life (Yrs)", 20, 50, 40)
    with f2:
        own_m2 = st.number_input("Owned Replacement / m² (TZS)", value=1_100_000, step=50_000)
    with f3:
        rent_m2 = st.number_input("Monthly Lease / m² (TZS)", value=18_000, step=1_000)
    with f4:
        bld_cls = st.number_input("New Classroom / m² (TZS)", value=1_250_000, step=50_000)
        bld_lab = st.number_input("New Lab / m² (TZS)", value=1_650_000, step=50_000)
        debt = st.slider("Loan Share (%)", 0, 100, 50) / 100.0
        rate = st.slider("Loan Interest (%)", 8.0, 20.0, 14.0, 0.5) / 100.0
    return {
        "lecture_m2_per_student": lec,
        "lab_m2_per_student": lab,
        "space_utilization_share": util,
        "building_useful_life": life,
        "owned_replacement_cost_per_m2": own_m2,
        "monthly_rent_per_m2": rent_m2,
        "new_build_classroom_per_m2": bld_cls,
        "new_build_lab_per_m2": bld_lab,
        "debt_financed_share": debt,
        "loan_interest_rate": rate,
    }


def render_tab4(results, steady_row, proposed_yr1_tuition, edited_catalog, edited_staff):
    proj_df, be, appr = results["projections"], results["breakeven"], results["appraisal"]
    st.subheader(
        f"Steady-State Unit Cost, Break-Even & 10-Yr NPV "
        f"(Year {int(steady_row['Year'])} — {steady_row['Active_Students']:.0f} Students)"
    )
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Local Tariff (Yr 1–3)", f"TZS {proposed_yr1_tuition:,.0f}", f"Yr 10: TZS {proj_df.iloc[-1]['Local_Tuition_TZS']:,.0f}")
    m2.metric("Unit Cost: Owned (A)", f"TZS {steady_row['Unit_Cost_Owned_TZS']:,.0f}", f"Break-Even: {int(be['BreakEven_Students_Owned'])} students")
    m3.metric("Unit Cost: Rented (B)", f"TZS {steady_row['Unit_Cost_Rented_TZS']:,.0f}", f"Break-Even: {int(be['BreakEven_Students_Rented'])} students")
    m4.metric("Unit Cost: New Build (C)", f"TZS {steady_row['Unit_Cost_NewBuild_TZS']:,.0f}", f"Break-Even: {int(be['BreakEven_Students_NewBuild'])} students")

    a1, a2, a3 = st.columns(3)
    a1.metric("Owned 10-Yr NPV", f"TZS {appr['NPV_Owned_TZS']:,.0f}", f"IRR: {appr['IRR_Owned_%']:.1f}%")
    a2.metric("Rented 10-Yr NPV", f"TZS {appr['NPV_Rented_TZS']:,.0f}", f"IRR: {appr['IRR_Rented_%']:.1f}%")
    a3.metric("New Build 10-Yr NPV", f"TZS {appr['NPV_NewBuild_TZS']:,.0f}", f"IRR: {appr['IRR_NewBuild_%']:.1f}%")

    fig = go.Figure()
    for col, name, clr, dsh in [
        ("Local_Tuition_TZS", "Local Tuition", "#1f77b4", "solid"),
        ("Unit_Cost_Owned_TZS", "Unit Cost (Owned)", "#2ca02c", "dash"),
        ("Unit_Cost_Rented_TZS", "Unit Cost (Rented)", "#ff7f0e", "dash"),
        ("Unit_Cost_NewBuild_TZS", "Unit Cost (New Build)", "#d62728", "dash"),
    ]:
        fig.add_trace(go.Scatter(x=proj_df["Year"], y=proj_df[col], name=name, line=dict(color=clr, dash=dsh)))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(proj_df, use_container_width=True)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        proj_df.to_excel(writer, sheet_name="10Yr_Projections", index=False)
        results["priced_curriculum"].to_excel(writer, sheet_name="AutoPriced_Curriculum", index=False)
        edited_catalog.to_excel(writer, sheet_name="TZ_Price_Catalog", index=False)
        edited_staff.to_excel(writer, sheet_name="Staff_Payroll", index=False)
    st.download_button(
        "📥 Download Complete Board Pack (.xlsx)",
        buf.getvalue(),
        "Tanzania_Course_MicroCosting_BoardPack.xlsx",
    )
