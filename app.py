import io
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from engine.costing_engine import price_curriculum_from_catalog, run_10_year_projection
from engine.defaults import get_default_catalog, get_default_competitors, get_default_curriculum, get_default_staff
from engine.parser import parse_uploaded_curriculum

st.set_page_config(page_title="Tanzania Course Micro-Costing & Tariff Engine", page_icon="🎓", layout="wide")

for key, fn in [("catalog_df", get_default_catalog), ("curriculum_df", get_default_curriculum), ("staff_df", get_default_staff)]:
    if key not in st.session_state:
        st.session_state[key] = fn()

st.title("🎓 Tanzania Academic Program Micro-Costing & 10-Year Tariff Engine")
st.markdown("**Lead Health Economist Decision Support System** — Raw Curriculum Auto-Parser (PDF/Word/Excel/CSV), Teaching & Non-Teaching Payroll, Multi-Facility Appraisal, and 10-Year Tariff Optimization.")

with st.sidebar:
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
    avg_private_comp = priv_peers.mean() if not priv_peers.empty else proposed_yr1_tuition

    s_col1, s_col2 = st.columns(2)
    with s_col1:
        target_margin = st.slider("1. Fluctuate Target Profit Margin (%)", 1, 50, 20, 1) / 100.0
    with s_col2:
        comp_undercut = st.slider("2. Undercut Private Competitors By (%)", 2, 25, 8, 1) / 100.0

    # Option 1: Basic Operating Cost (Excl. Non-Cash Building Depreciation) + Fluctuating Profit Margin
    basic_cash_unit_cost = steady_row["Unit_Cost_Owned_TZS"] * 0.78
    tariff_basic = round((basic_cash_unit_cost / (1.0 - target_margin)), -4)
    profit_basic = tariff_basic - basic_cash_unit_cost
    margin_basic_pct = (profit_basic / tariff_basic) * 100 if tariff_basic > 0 else 0.0
    vs_comp_1 = ((tariff_basic - avg_private_comp) / avg_private_comp) * 100

    # Option 2: Below Competitors + Positive Profit (Incremental / Marginal Cost Basis + Scale Target)
    tariff_comp = round(avg_private_comp * (1.0 - comp_undercut), -4)
    # Direct marginal cost per student (consumables, clinical host, exams, QA, utilities)
    incremental_unit_cost = (
        results["priced_curriculum"]["Total_Module_Direct_Cost_Per_Student_TZS"].sum() / program_years
    ) * (1.18 if include_input_vat else 1.0) + 145_000
    profit_comp = tariff_comp - incremental_unit_cost
    margin_comp_pct = (profit_comp / tariff_comp) * 100 if tariff_comp > 0 else 0.0
    # Students needed for full fixed-cost profit at this competitive tariff
    fixed_pool = max(0.0, (basic_cash_unit_cost - incremental_unit_cost) * steady_row["Active_Students"])
    scale_students_needed = int(round((fixed_pool / max(1.0, profit_comp * (1.0 - target_margin)))))

    # Option 3: Full Capital & New Construction Cost + Fluctuating Profit Margin
    tariff_build = round((steady_row["Unit_Cost_NewBuild_TZS"] / (1.0 - target_margin)), -4)
    profit_build = tariff_build - steady_row["Unit_Cost_NewBuild_TZS"]
    margin_build_pct = (profit_build / tariff_build) * 100 if tariff_build > 0 else 0.0
    vs_comp_3 = ((tariff_build - avg_private_comp) / avg_private_comp) * 100

    def render_kpi_card(title, tariff, unit_cost, profit_tzs, margin_pct, comp_note, scale_note, accent_hex):
        badge_bg = "#dcfce7" if margin_pct >= 0 else "#fee2e2"
        badge_fg = "#166534" if margin_pct >= 0 else "#991b1b"
        st.markdown(
            f"""
            <div style="background:#ffffff; border-left:6px solid {accent_hex}; border-radius:12px; padding:18px; box-shadow:0 4px 12px rgba(0,0,0,0.08); margin-bottom:12px;">
                <div style="font-size:13px; font-weight:700; color:#475569; text-transform:uppercase;">{title}</div>
                <div style="font-size:26px; font-weight:800; color:#0f172a; margin:6px 0;">TZS {tariff:,.0f} <span style="font-size:13px; font-weight:500; color:#64748b;">/ yr</span></div>
                <div style="display:inline-block; background:{badge_bg}; color:{badge_fg}; font-weight:700; font-size:13px; padding:4px 10px; border-radius:20px; margin-bottom:10px;">
                    PROFIT: {margin_pct:+.1f}% Margin (TZS {profit_tzs:,.0f}/student)
                </div>
                <div style="font-size:13px; color:#334155; line-height:1.5;">
                    • <b>Cost Base:</b> TZS {unit_cost:,.0f} / student<br>
                    • <b>Competitor Link:</b> {comp_note}<br>
                    • <b>Strategic Insight:</b> {scale_note}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    c1, c2, c3 = st.columns(3)
    with c1:
        render_kpi_card("1. Basic Operating Cost + Profit", tariff_basic, basic_cash_unit_cost, profit_basic, margin_basic_pct, f"{vs_comp_1:+.1f}% vs. Private Peers", f"Guaranteed {target_margin*100:.0f}% cash profit at current intake", "#2563eb")
    with c2:
        render_kpi_card("2. Below Competitors + Positive Profit", tariff_comp, incremental_unit_cost, profit_comp, margin_comp_pct, f"-{comp_undercut*100:.0f}% Below Peers (Avg TZS {avg_private_comp:,.0f})", f"Full fixed-cost profit at {scale_students_needed} active students", "#16a34a")
    with c3:
        render_kpi_card("3. Full New-Build + Profit", tariff_build, steady_row["Unit_Cost_NewBuild_TZS"], profit_build, margin_build_pct, f"{vs_comp_3:+.1f}% vs. Private Peers", f"Covers new construction + {target_margin*100:.0f}% profit", "#d97706")

    g1, g2, g3 = st.columns(3)
    for col_box, lbl, m_val, bar_col in [
        (g1, "1. Basic Cost Margin (%)", margin_basic_pct, "#2563eb"),
        (g2, "2. Competitive Margin (%)", margin_comp_pct, "#16a34a"),
        (g3, "3. New-Build Margin (%)", margin_build_pct, "#d97706"),
    ]:
        fig_g = go.Figure(go.Indicator(
            mode="gauge+number", value=m_val, number={"suffix": "%", "font": {"size": 24}},
            title={"text": lbl, "font": {"size": 14}},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": bar_col}},
        ))
        fig_g.update_layout(height=210, margin=dict(l=20, r=20, t=40, b=10))
        col_box.plotly_chart(fig_g, use_container_width=True)

    bench_df = pd.concat([comp_df[["Institution", "Category", "Annual_Tuition_TZS"]], pd.DataFrame([
        {"Institution": "OUR LOCAL TARIFF (Yr 1)", "Category": "Our Tariff", "Annual_Tuition_TZS": proposed_yr1_tuition},
        {"Institution": "1. Basic Cost + Profit Tariff", "Category": "Recommended Options", "Annual_Tuition_TZS": tariff_basic},
        {"Institution": "2. Below Competitors (+Profit)", "Category": "Recommended Options", "Annual_Tuition_TZS": tariff_comp},
        {"Institution": "Break-Even (Owned)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Owned_TZS"]},
        {"Institution": "Break-Even (Rented)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_Rented_TZS"]},
        {"Institution": "Break-Even (New Build)", "Category": "Cost Floor", "Annual_Tuition_TZS": steady_row["Unit_Cost_NewBuild_TZS"]},
    ])], ignore_index=True)
    st.plotly_chart(px.bar(bench_df.sort_values("Annual_Tuition_TZS"), x="Annual_Tuition_TZS", y="Institution", color="Category", orientation="h", title="Market Tariff Positioning vs. Internal Cost Floors (TZS)"), use_container_width=True)


