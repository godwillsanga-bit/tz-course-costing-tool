import io
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from engine.costing_engine import price_curriculum_from_catalog, run_10_year_projection
from engine.defaults import get_default_catalog, get_default_competitors, get_default_curriculum, get_default_staff
from engine.parser import parse_uploaded_curriculum
from engine.github_sync import load_from_github_or_default, save_df_to_github

st.set_page_config(page_title="HEPIA EduCost | Program Costing & Tariff Portal", page_icon="🏛️", layout="wide")

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if not st.session_state.authenticated:
    _, col_login, _ = st.columns([1, 2, 1])
    with col_login:
        st.markdown(
            '<div style="background:linear-gradient(135deg,#0f172a 0%,#1e3a8a 100%);border-radius:16px;padding:30px 24px;box-shadow:0 10px 25px rgba(15,23,42,0.18);text-align:center;margin-top:28px;margin-bottom:14px;">'
            '<div style="font-size:12px;font-weight:700;color:#93c5fd;letter-spacing:2px;text-transform:uppercase;">HEPIA STRATEGIC FINANCE SUITE</div>'
            '<div style="font-size:28px;font-weight:800;color:#ffffff;margin:8px 0;">🏛️ HEPIA EduCost</div>'
            '<div style="font-size:14px;color:#e2e8f0;font-weight:400;">Smart Academic Program Costing &amp; 10-Year Tuition Optimizer</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        with st.form("hepia_login_form"):
            admin_user = st.text_input("Admin Username", placeholder="hepia_admin")
            admin_pwd = st.text_input("Admin Password", type="password", placeholder="••••••••")
            if st.form_submit_button("Access HEPIA EduCost Portal →", use_container_width=True):
                if admin_user.strip().lower() == "hepia_admin" and admin_pwd == "HEPIA2026":
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.error("Invalid HEPIA Admin credentials. Please try again.")
    st.stop()




for key, path, fn in [
    ("catalog_df", "data/price_catalog.csv", get_default_catalog),
    ("curriculum_df", "data/curriculum_template.csv", get_default_curriculum),
    ("staff_df", "data/staff_roster.csv", get_default_staff),
]:
    if key not in st.session_state:
        st.session_state[key] = load_from_github_or_default(path, fn)

st.title("🏛️ HEPIA EduCost — Academic Program Costing & Tariff Portal")

st.markdown("**Lead Health Economist Decision Support System** — Raw Curriculum Auto-Parser (PDF/Word/Excel/CSV), Teaching & Non-Teaching Payroll, Multi-Facility Appraisal, and 10-Year Tariff Optimization.")

with st.sidebar:
    st.divider()
    if st.button("☁️ Save All Changes Permanently", use_container_width=True):
        ok1 = save_df_to_github(edited_curriculum, "data/curriculum_template.csv", "Auto-save curriculum")
        ok2 = save_df_to_github(edited_staff, "data/staff_roster.csv", "Auto-save staff roster")
        ok3 = save_df_to_github(edited_catalog, "data/price_catalog.csv", "Auto-save price catalog")
        if ok1 and ok2 and ok3:
            st.success("Saved permanently to GitHub Cloud!")
        else:
            st.warning("Add GITHUB_TOKEN in Streamlit Secrets to enable cloud save.")

    if st.button("☁️ Save All Changes Permanently", use_container_width=True):
        ok1 = save_df_to_github(edited_curriculum, "data/curriculum_template.csv", "Auto-save curriculum")
        ok2 = save_df_to_github(edited_staff, "data/staff_roster.csv", "Auto-save staff roster")
        ok3 = save_df_to_github(edited_catalog, "data/price_catalog.csv", "Auto-save price catalog")
        if ok1 and ok2 and ok3:
            st.success("Saved permanently to GitHub Cloud!")
        else:
            st.warning("Add GITHUB_TOKEN in Streamlit Secrets to enable cloud save.")

    st.header("1. Program & Enrollment")
    program_name = st.text_input("Course Title", "BSc / Diploma in Applied Health Economics")
    regulator = st.selectbox("Regulatory Body", ["NACTVET (NTA Levels 4–6)", "TCU (UQF Levels 7–9)"])
    program_years = st.slider("Program Duration (Years)", 1, 4, 2)
    annual_intake = st.number_input("Target Annual Intake", 15, 500, 60, 5)
    attrition_rate = st.slider("Annual Attrition (%)", 0.0, 20.0, 5.0, 0.5) / 100.0
    ssr = st.number_input("Regulatory Staff-to-Student Ratio (1:N)", 10, 60, 25)

    st.header("2. Dual-Tier Tariff Strategy")
    proposed_yr1_tuition = st.number_input("Local Tariff Yr 1 (TZS)", 500_000, 15_000_000, 2_450_000, 50_000)
    intl_student_share = st.slider("International Share (%)", 0.0, 30.0, 5.0, 1.0) / 100.0
    intl_yr1_tuition_usd = st.number_input("International Tariff Yr 1 (USD)", 500, 10_000, 1_800, 100)
    usd_to_tzs_rate = st.number_input("Exchange Rate (TZS / USD)", 2000, 3500, 2650, 25)
    stepped_pricing = st.checkbox("3-Year Stepped Tariff Adjustment", True)
    step_increase_pct = st.slider("Step Increase Every 3 Yrs (%)", 5.0, 25.0, 14.0, 1.0) / 100.0
    fee_leakage_rate = st.slider("Fee Default / Bursary Leakage (%)", 0.0, 15.0, 4.0, 0.5) / 100.0

    st.header("3. Tanzania Macro & Statutory")
    discount_rate = st.slider("BoT Discount Rate (%)", 3.0, 12.0, 6.25, 0.25) / 100.0
    inf_salary = st.slider("Salary Escalation (%/yr)", 2.0, 12.0, 5.5, 0.5) / 100.0
    inf_imported = st.slider("Imported Goods Inflation (%/yr)", 3.0, 15.0, 7.0, 0.5) / 100.0
    inf_local = st.slider("Local CPI / Utilities (%/yr)", 2.0, 10.0, 4.2, 0.2) / 100.0
    include_input_vat = st.checkbox("Include Non-Recoverable 18% Input VAT", True)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📚 1. Curriculum", "👥 2. Staff Payroll", "🏢 3. Facilities", "📊 4. 10-Yr Model & NPV", "🎯 5. Competitors", "🏷️ 6. TZ Price Catalog"])

with tab6:
    st.subheader("Master Tanzania Unit Price Catalog (MSD, GPSA & Hospital MoU Benchmarks)")
    cat_up = st.file_uploader("Upload Price Catalog CSV", type=["csv"], key="cat_up")
    if cat_up:
        st.session_state.catalog_df = pd.read_csv(cat_up)
    edited_catalog = st.data_editor(st.session_state.catalog_df, num_rows="dynamic", use_container_width=True, key="cat_ed")

lab_codes = edited_catalog[edited_catalog["Resource_Category"] == "Lab_Consumables"]["Package_Code"].tolist()
field_codes = edited_catalog[edited_catalog["Resource_Category"] == "Field_Clinical"]["Package_Code"].tolist()

with tab1:
    st.subheader("Upload Raw Curriculum (PDF, Word, Excel, or CSV) — Auto-Extracts & Tags Modules")
    curr_up = st.file_uploader("Drop Raw Curriculum Document Here", type=["pdf", "docx", "xlsx", "xls", "csv"], key="curr_up")
    if curr_up:
        parsed_df = parse_uploaded_curriculum(curr_up)
        if not parsed_df.empty:
            st.session_state.curriculum_df = parsed_df
            st.success(f"Auto-extracted and classified {len(parsed_df)} modules from {curr_up.name}!")
        else:
            st.warning("Could not detect standard module tables automatically—edit rows manually below or upload as CSV/Excel.")

    edited_curriculum = st.data_editor(
        st.session_state.curriculum_df, num_rows="dynamic", use_container_width=True, key="curr_ed",
        column_config={"Lab_Package": st.column_config.SelectboxColumn("Lab_Package", options=lab_codes), "Field_Package": st.column_config.SelectboxColumn("Field_Package", options=field_codes)},
    )
    priced_preview = price_curriculum_from_catalog(edited_curriculum, edited_catalog)
    with st.expander("🔍 View Auto-Calculated Direct Module Costs (From Tab 6 Catalog)", expanded=True):
        st.dataframe(priced_preview[["Module_Code", "Module_Name", "Lab_Practical_Hrs", "Lab_Package", "Auto_Lab_Cost_Per_Student_TZS", "Field_Clinical_Hrs", "Field_Package", "Auto_Field_Host_Cost_Per_Student_TZS", "Total_Module_Direct_Cost_Per_Student_TZS"]], use_container_width=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        curriculum_dev_workshop_cost = st.number_input("Curriculum Dev Workshops (TZS)", value=18_000_000, step=1_000_000)
        regulator_accreditation_fee = st.number_input("NACTVET/TCU Accreditation (TZS)", value=12_000_000, step=1_000_000)
        professional_council_fee = st.number_input("Professional Council Fee (TZS)", value=5_000_000, step=500_000)
    with c2:
        part_time_share = st.slider("Part-Time Teaching Share (%)", 0, 60, 20) / 100.0
        part_time_hourly_rate = st.number_input("Part-Time Rate / Hr (TZS)", value=35_000, step=5_000)
        supervision_per_diem = st.number_input("Field Supervision Per Diem (TZS)", value=120_000, step=10_000)
    with c3:
        equipment_it_capex = st.number_input("Lab & ICT Equipment CAPEX (TZS)", value=85_000_000, step=5_000_000)
        equipment_useful_life = st.slider("Equipment Life (Yrs)", 3, 10, 5)
        central_admin_overhead_base = st.number_input("Shared Central Admin (TZS/yr)", value=24_000_000, step=2_000_000)
        marketing_launch_budget = st.number_input("Yrs 1–2 Marketing (TZS/yr)", value=15_000_000, step=1_000_000)

with tab2:
    st.subheader("Explicit Full-Time & Part-Time Payroll (Teaching, Support & Central Admin)")
    tot_contact = (edited_curriculum["Lecture_Hrs"] + edited_curriculum["Tutorial_Hrs"] + edited_curriculum["Lab_Practical_Hrs"]).sum()
    rec_lecturers = max(3, int(round(tot_contact / 380.0)))
    pt_split = st.slider("Target Part-Time Teaching Share for Auto-Fill (%)", 0, 50, 20)
    st.info(f"Curriculum Diagnostic: **{int(tot_contact)} total contact hours** → Recommends **{rec_lecturers} Total Teaching FTEs** (split between Full-Time salaried faculty and Part-Time hourly specialists) plus Support & Central Admin.")
    if st.button("⚡ Auto-Populate Full-Time & Part-Time Roster from Curriculum"):
        pt_hrs = round(tot_contact * (pt_split / 100.0))
        ft_ftes = max(2, int(round((tot_contact - pt_hrs) / 380.0)))
        auto_rows = [
            {"Category": "Teaching", "Employment_Type": "Full-Time", "Role_Title": "Senior Lecturer / Coordinator", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 4_100_000, "Monthly_Allowances_TZS": 500_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
            {"Category": "Teaching", "Employment_Type": "Full-Time", "Role_Title": "Lecturer (Full-Time)", "Headcount": max(1, ft_ftes - 1), "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 2_900_000, "Monthly_Allowances_TZS": 300_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
            {"Category": "Teaching", "Employment_Type": "Part-Time", "Role_Title": "Visiting Specialist / Part-Time Lecturer", "Headcount": max(1, int(round(pt_hrs / 60.0))), "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 0, "Monthly_Allowances_TZS": 0, "Annual_Contact_Hrs": 60, "Hourly_Rate_TZS": 45_000},
        ] + get_default_staff()[get_default_staff()["Category"] != "Teaching"].to_dict("records")
        st.session_state.staff_df = pd.DataFrame(auto_rows)
        st.rerun()
    edited_staff = st.data_editor(
        st.session_state.staff_df, num_rows="dynamic", use_container_width=True, key="staff_ed",
        column_config={
            "Category": st.column_config.SelectboxColumn("Category", options=["Teaching", "Program-Support", "Central-Admin"]),
            "Employment_Type": st.column_config.SelectboxColumn("Employment_Type", options=["Full-Time", "Part-Time"]),
        },
    )


with tab3:
    st.subheader("Multi-Facility Costing (Owned vs. Rented vs. New Construction)")
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        lecture_m2_per_student = st.number_input("Lecture m² / Student", value=1.8, step=0.1)
        lab_m2_per_student = st.number_input("Lab m² / Student", value=3.2, step=0.2)
        space_utilization_share = st.slider("Time Utilization (%)", 20, 100, 65) / 100.0
        building_useful_life = st.slider("Building Life (Yrs)", 20, 50, 40)
    with f2:
        owned_replacement_cost_per_m2 = st.number_input("Owned Replacement / m² (TZS)", value=1_100_000, step=50_000)
    with f3:
        monthly_rent_per_m2 = st.number_input("Monthly Lease / m² (TZS)", value=18_000, step=1_000)
    with f4:
        new_build_classroom_per_m2 = st.number_input("New Classroom / m² (TZS)", value=1_250_000, step=50_000)
        new_build_lab_per_m2 = st.number_input("New Lab / m² (TZS)", value=1_650_000, step=50_000)
        debt_financed_share = st.slider("Loan Share (%)", 0, 100, 50) / 100.0
        loan_interest_rate = st.slider("Loan Interest (%)", 8.0, 20.0, 14.0, 0.5) / 100.0

params = {
    "program_years": program_years, "annual_intake": annual_intake, "attrition_rate": attrition_rate, "staff_student_ratio": ssr,
    "proposed_yr1_tuition": proposed_yr1_tuition, "intl_student_share": intl_student_share, "intl_yr1_tuition_usd": intl_yr1_tuition_usd,
    "usd_to_tzs_rate": usd_to_tzs_rate, "stepped_pricing": stepped_pricing, "step_increase_pct": step_increase_pct, "fee_leakage_rate": fee_leakage_rate,
    "discount_rate": discount_rate, "inf_salary": inf_salary, "inf_imported": inf_imported, "inf_local": inf_local, "include_input_vat": include_input_vat,
    "nssf_psssf_rate": 0.10, "sdl_rate": 0.035, "wcf_rate": 0.005, "curriculum_dev_workshop_cost": curriculum_dev_workshop_cost,
    "regulator_accreditation_fee": regulator_accreditation_fee, "professional_council_fee": professional_council_fee, "part_time_share": part_time_share,
    "part_time_hourly_rate": part_time_hourly_rate, "supervision_per_diem": supervision_per_diem, "external_examiner_base": 6_000_000,
    "exam_printing_per_student": 25_000, "equipment_it_capex": equipment_it_capex, "equipment_useful_life": equipment_useful_life, "equipment_maint_rate": 0.07,
    "central_admin_overhead_base": central_admin_overhead_base, "marketing_launch_budget": marketing_launch_budget, "marketing_steady_budget": marketing_launch_budget * 0.4,
    "student_support_per_head": 65_000, "regulator_qa_fee_per_student": 20_000, "contingency_buffer_rate": 0.05, "lecture_m2_per_student": lecture_m2_per_student,
    "lab_m2_per_student": lab_m2_per_student, "space_utilization_share": space_utilization_share, "building_useful_life": building_useful_life,
    "annual_utilities_base": 14_000_000, "utilities_per_student": 35_000, "owned_replacement_cost_per_m2": owned_replacement_cost_per_m2,
    "monthly_rent_per_m2": monthly_rent_per_m2, "new_build_classroom_per_m2": new_build_classroom_per_m2, "new_build_lab_per_m2": new_build_lab_per_m2,
    "debt_financed_share": debt_financed_share, "loan_interest_rate": loan_interest_rate,
}

results = run_10_year_projection(edited_curriculum, edited_catalog, edited_staff, params)
proj_df, steady_row, be, appr = results["projections"], results["projections"].iloc[min(program_years - 1, 9)], results["breakeven"], results["appraisal"]

with tab4:
    st.subheader(f"Steady-State Unit Cost, Break-Even & 10-Yr NPV (Year {int(steady_row['Year'])} — {steady_row['Active_Students']:.0f} Students)")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Local Tariff (Yr 1–3)", f"TZS {proposed_yr1_tuition:,.0f}", f"Yr 10: TZS {proj_df.iloc[-1]['Local_Tuition_TZS']:,.0f}")
    m2.metric("Unit Cost: Owned (A)", f"TZS {steady_row['Unit_Cost_Owned_TZS']:,.0f}", f"Break-Even: {int(be['BreakEven_Students_Owned'])} students")
    m3.metric("Unit Cost: Rented (B)", f"TZS {steady_row['Unit_Cost_Rented_TZS']:,.0f}", f"Break-Even: {int(be['BreakEven_Students_Rented'])} students")
    m4.metric("Unit Cost: New Build (C)", f"TZS {steady_row['Unit_Cost_NewBuild_TZS']:,.0f}", f"Break-Even: {int(be['BreakEven_Students_NewBuild'])} students")
    a1, a2, a3 = st.columns(3)
    a1.metric("Owned 10-Yr NPV", f"TZS {appr['NPV_Owned_TZS']:,.0f}", f"IRR: {appr['IRR_Owned_%']:.1f}%")
    a2.metric("Rented 10-Yr NPV", f"TZS {appr['NPV_Rented_TZS']:,.0f}", f"IRR: {appr['IRR_Rented_%']:.1f}%")
    a3.metric("New Build 10-Yr NPV", f"TZS {appr['NPV_NewBuild_TZS']:,.0f}", f"IRR: {appr['IRR_NewBuild_%']:.1f}%")

    fig_unit = go.Figure()
    for col, name, color, dash in [("Local_Tuition_TZS", "Local Tuition", "#1f77b4", "solid"), ("Unit_Cost_Owned_TZS", "Unit Cost (Owned)", "#2ca02c", "dash"), ("Unit_Cost_Rented_TZS", "Unit Cost (Rented)", "#ff7f0e", "dash"), ("Unit_Cost_NewBuild_TZS", "Unit Cost (New Build)", "#d62728", "dash")]:
        fig_unit.add_trace(go.Scatter(x=proj_df["Year"], y=proj_df[col], name=name, line=dict(color=color, dash=dash)))
    st.plotly_chart(fig_unit, use_container_width=True)
    st.dataframe(proj_df, use_container_width=True)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        proj_df.to_excel(writer, sheet_name="10Yr_Projections", index=False)
        results["priced_curriculum"].to_excel(writer, sheet_name="AutoPriced_Curriculum", index=False)
        edited_catalog.to_excel(writer, sheet_name="TZ_Price_Catalog", index=False)
        edited_staff.to_excel(writer, sheet_name="Staff_Payroll", index=False)
    st.download_button("📥 Download Complete Board Pack (.xlsx)", buf.getvalue(), "Tanzania_Course_MicroCosting_BoardPack.xlsx")

with tab5:
    st.subheader("🎯 Tanzania Market Tariff Positioning & Dynamic Profit Simulator")
    comp_df = st.data_editor(get_default_competitors(), num_rows="dynamic", use_container_width=True)
    priv_peers = comp_df[comp_df["Category"] == "Private"]["Annual_Tuition_TZS"]
    avg_comp = priv_peers.mean() if not priv_peers.empty else proposed_yr1_tuition

    s1, s2 = st.columns(2)
    target_margin = s1.slider("1. Fluctuate Target Profit Margin (%)", 1, 50, 20, 1) / 100.0
    comp_undercut = s2.slider("2. Undercut Private Competitors By (%)", 2, 25, 8, 1) / 100.0

    basic_cost = steady_row["Unit_Cost_Owned_TZS"] * 0.78
    tariff_1 = round((basic_cost / (1.0 - target_margin)), -4)
    prof_1 = tariff_1 - basic_cost
    m_1 = (prof_1 / tariff_1) * 100 if tariff_1 > 0 else 0.0

    tariff_2 = round(avg_comp * (1.0 - comp_undercut), -4)
    inc_u = (results["priced_curriculum"]["Total_Module_Direct_Cost_Per_Student_TZS"].sum() / program_years) * (1.18 if include_input_vat else 1.0) + 145_000
    f_pool = max(0.0, (basic_cost - inc_u) * steady_row["Active_Students"])
    req_n = int(np.ceil(f_pool / max(1.0, (tariff_2 * (1.0 - target_margin)) - inc_u)))
    opt_u2 = inc_u + (f_pool / max(1, req_n))
    prof_2 = tariff_2 - opt_u2
    m_2 = (prof_2 / tariff_2) * 100 if tariff_2 > 0 else 0.0

    tariff_3 = round((steady_row["Unit_Cost_NewBuild_TZS"] / (1.0 - target_margin)), -4)
    prof_3 = tariff_3 - steady_row["Unit_Cost_NewBuild_TZS"]
    m_3 = (prof_3 / tariff_3) * 100 if tariff_3 > 0 else 0.0

    def kpi_box(col, title, t_val, c_val, p_val, m_val, note1, note2, hex_c):
        bg, fg = ("#dcfce7", "#166534") if m_val >= 0 else ("#fee2e2", "#991b1b")
        col.markdown(f'<div style="background:#fff;border-left:6px solid {hex_c};border-radius:12px;padding:16px;box-shadow:0 4px 12px rgba(0,0,0,0.08);margin-bottom:10px;"><div style="font-size:12px;font-weight:700;color:#475569;">{title}</div><div style="font-size:24px;font-weight:800;color:#0f172a;">TZS {t_val:,.0f} / yr</div><div style="display:inline-block;background:{bg};color:{fg};font-weight:700;font-size:12px;padding:3px 10px;border-radius:20px;margin:6px 0;">NET PROFIT: {m_val:+.1f}% (TZS {p_val:,.0f}/student)</div><div style="font-size:12px;color:#334155;">• <b>Cost Base:</b> TZS {c_val:,.0f}<br>• <b>Market:</b> {note1}<br>• <b>Insight:</b> {note2}</div></div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    kpi_box(c1, "1. BASIC OPERATING + PROFIT", tariff_1, basic_cost, prof_1, m_1, f"{((tariff_1-avg_comp)/avg_comp)*100:+.1f}% vs. Peers", f"Guaranteed {target_margin*100:.0f}% cash profit", "#2563eb")
    kpi_box(c2, "2. BELOW PEERS + TRUE NET PROFIT", tariff_2, opt_u2, prof_2, m_2, f"-{comp_undercut*100:.0f}% Below Peers (TZS {avg_comp:,.0f})", f"Full net profit at {req_n} students ({int(np.ceil(req_n/program_years))}/yr)", "#16a34a")
    kpi_box(c3, "3. FULL NEW-BUILD + PROFIT", tariff_3, steady_row["Unit_Cost_NewBuild_TZS"], prof_3, m_3, f"{((tariff_3-avg_comp)/avg_comp)*100:+.1f}% vs. Peers", f"Covers new build + {target_margin*100:.0f}% profit", "#d97706")

    g1, g2, g3 = st.columns(3)
    for box, lbl, val, clr in [(g1, "1. Basic Margin (%)", m_1, "#2563eb"), (g2, "2. Competitive Net Margin (%)", m_2, "#16a34a"), (g3, "3. New-Build Margin (%)", m_3, "#d97706")]:
        fig = go.Figure(go.Indicator(mode="gauge+number", value=val, number={"suffix": "%", "font": {"size": 22}}, title={"text": lbl, "font": {"size": 13}}, gauge={"axis": {"range": [0, 100]}, "bar": {"color": clr}}))
        fig.update_layout(height=200, margin=dict(l=15, r=15, t=35, b=10))
        box.plotly_chart(fig, use_container_width=True)

    bench_df = pd.concat([comp_df[["Institution", "Category", "Annual_Tuition_TZS"]], pd.DataFrame([
        {"Institution": "OUR LOCAL TARIFF (Yr 1)", "Category": "Our Tariff", "Annual_Tuition_TZS": proposed_yr1_tuition},
        {"Institution": "1. Basic Cost + Profit", "Category": "Recommended Options", "Annual_Tuition_TZS": tariff_1},
        {"Institution": "2. Below Peers (+Net Profit)", "Category": "Recommended Options", "Annual_Tuition_TZS": tariff_2},
        {"Institution": "Break-Even (Owned)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Owned_TZS"]},
        {"Institution": "Break-Even (Rented)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Rented_TZS"]},
        {"Institution": "Break-Even (New Build)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_NewBuild_TZS"]},
    ])], ignore_index=True)
    st.plotly_chart(px.bar(bench_df.sort_values("Annual_Tuition_TZS"), x="Annual_Tuition_TZS", y="Institution", color="Category", orientation="h", title="Market Tariff Positioning vs. Internal Cost Floors (TZS)"), use_container_width=True)
    from engine.report_gen import build_layperson_table, generate_word_brief
    st.markdown("### 📋 Plain-Language Management Interpretation Table")
    lay_df = build_layperson_table(program_name, steady_row, tariff_1, prof_1, m_1, tariff_2, prof_2, m_2, req_n, program_years, tariff_3, prof_3, m_3, avg_comp)
    st.table(lay_df)

    word_bytes = generate_word_brief(program_name, regulator, proj_df, lay_df, appr)
    st.download_button(
        label="📄 Download Executive Policy Brief (.docx Word Report)",
        data=word_bytes,
        file_name="Tanzania_Course_Tariff_Executive_Brief.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
