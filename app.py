import pandas as pd
import streamlit as st
from engine.costing_engine import price_curriculum_from_catalog, run_10_year_projection
from engine.defaults import get_default_catalog, get_default_curriculum, get_default_staff
from engine.github_sync import load_from_github_or_default, save_df_to_github
from engine.parser import parse_raw_curriculum_text, parse_uploaded_curriculum
from engine.tariff_ui import render_tab5

st.set_page_config(page_title="HEPIA EduCost | Program Costing & Tariff Portal", page_icon="🏛️", layout="wide")


def render_tab1(edited_catalog):
    lab_codes = edited_catalog[edited_catalog["Resource_Category"] == "Lab_Consumables"]["Package_Code"].tolist()
    field_codes = edited_catalog[edited_catalog["Resource_Category"] == "Field_Clinical"]["Package_Code"].tolist()
    st.subheader("Upload or Paste Raw Curriculum (PDF, Word, Excel, CSV, or Plain Text)")
    up_col, paste_col = st.columns([1, 1])
    with up_col:
        curr_up = st.file_uploader("Drop Raw Curriculum Document Here", type=["pdf", "docx", "xlsx", "xls", "csv"], key="curr_up")
        if curr_up is not None and st.session_state.get("last_uploaded_curr") != curr_up.name:
            parsed_df, msg = parse_uploaded_curriculum(curr_up)
            st.session_state["last_uploaded_curr"] = curr_up.name
            if not parsed_df.empty:
                st.session_state.curriculum_df = parsed_df
                st.success(f"Auto-extracted {len(parsed_df)} modules from {curr_up.name}!")
                st.rerun()
            else:
                st.warning(msg)
    with paste_col:
        raw_curr_text = st.text_area("Or Paste Raw Curriculum Text Here (as-is)", height=130)
        if st.button("⚡ Extract Modules from Pasted Text", use_container_width=True):
            parsed_paste = parse_raw_curriculum_text(raw_curr_text)
            if not parsed_paste.empty:
                st.session_state.curriculum_df = parsed_paste
                st.success(f"Auto-extracted {len(parsed_paste)} modules from pasted text!")
                st.rerun()
            else:
                st.warning("No module codes detected in pasted text.")
    edited_curriculum = st.data_editor(
        st.session_state.curriculum_df,
        num_rows="dynamic",
        use_container_width=True,
        key="curr_ed",
        column_config={
            "Lab_Package": st.column_config.SelectboxColumn("Lab_Package", options=lab_codes),
            "Field_Package": st.column_config.SelectboxColumn("Field_Package", options=field_codes),
        },
    )
    priced_preview = price_curriculum_from_catalog(edited_curriculum, edited_catalog)
    with st.expander("🔍 View Auto-Calculated Direct Module Costs (From Tab 6 Catalog)", expanded=True):
        st.dataframe(
            priced_preview[
                [
                    "Module_Code",
                    "Module_Name",
                    "Lab_Practical_Hrs",
                    "Lab_Package",
                    "Auto_Lab_Cost_Per_Student_TZS",
                    "Field_Clinical_Hrs",
                    "Field_Package",
                    "Auto_Field_Host_Cost_Per_Student_TZS",
                    "Total_Module_Direct_Cost_Per_Student_TZS",
                ]
            ],
            use_container_width=True,
        )
    c1, c2, c3 = st.columns(3)
    with c1:
        curriculum_dev_workshop_cost = st.number_input("Curriculum Dev Workshops (TZS)", value=18_000_000, step=1_000_000)
        regulator_accreditation_fee = st.number_input("NACTVET/TCU Accreditation (TZS)", value=12_000_000, step=1_000_000)
        professional_council_fee = st.number_input("Professional Council Fee (TZS)", value=5_000_000, step=500_000)
    with c2:
        part_time_share = st.slider("Extra Part-Time Teaching Share (%)", 0, 60, 0) / 100.0
        part_time_hourly_rate = st.number_input("Part-Time Rate / Hr (TZS)", value=35_000, step=5_000)
        supervision_per_diem = st.number_input("Field Supervision Per Diem (TZS)", value=120_000, step=10_000)
    with c3:
        equipment_it_capex = st.number_input("Lab & ICT Equipment CAPEX (TZS)", value=85_000_000, step=5_000_000)
        equipment_useful_life = st.slider("Equipment Life (Yrs)", 3, 10, 5)
        central_admin_overhead_base = st.number_input("Non-Salary Central Admin (TZS/yr)", value=12_000_000, step=2_000_000)
        marketing_launch_budget = st.number_input("Yrs 1–2 Marketing (TZS/yr)", value=15_000_000, step=1_000_000)
    return edited_curriculum, {
        "curriculum_dev_workshop_cost": curriculum_dev_workshop_cost,
        "regulator_accreditation_fee": regulator_accreditation_fee,
        "professional_council_fee": professional_council_fee,
        "part_time_share": part_time_share,
        "part_time_hourly_rate": part_time_hourly_rate,
        "supervision_per_diem": supervision_per_diem,
        "equipment_it_capex": equipment_it_capex,
        "equipment_useful_life": equipment_useful_life,
        "central_admin_overhead_base": central_admin_overhead_base,
        "marketing_launch_budget": marketing_launch_budget,
        "marketing_steady_budget": marketing_launch_budget * 0.4,
    }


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
    import io
    import plotly.graph_objects as go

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


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if not st.session_state.authenticated:
    _, col_login, _ = st.columns([1, 2, 1])
    with col_login:
        st.markdown('<div style="background:linear-gradient(135deg,#0f172a 0%,#1e3a8a 100%);border-radius:16px;padding:30px 24px;box-shadow:0 10px 25px rgba(15,23,42,0.18);text-align:center;margin-top:28px;margin-bottom:14px;"><div style="font-size:12px;font-weight:700;color:#93c5fd;letter-spacing:2px;">HEPIA STRATEGIC FINANCE SUITE</div><div style="font-size:28px;font-weight:800;color:#ffffff;margin:8px 0;">🏛️ HEPIA EduCost</div><div style="font-size:14px;color:#e2e8f0;">Smart Academic Program Costing &amp; 10-Year Tuition Optimizer</div></div>', unsafe_allow_html=True)
        with st.form("hepia_login_form"):
