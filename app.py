import io
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from engine.costing_engine import price_curriculum_from_catalog, run_10_year_projection

st.set_page_config(
    page_title="Tanzania Course Micro-Costing & Tariff Engine",
    page_icon="🎓",
    layout="wide",
)

# --- DEFAULT DATASETS ---
DEFAULT_CATALOG = pd.DataFrame(
    [
        {"Package_Code": "LAB-NONE", "Resource_Category": "Lab_Consumables", "Package_Description": "Pure Theory and Classroom Only", "Tanzanian_Price_Source": "College Framework", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 0},
        {"Package_Code": "LAB-COMP", "Resource_Category": "Lab_Consumables", "Package_Description": "Computer and Statistical Software Lab (Stata/R/SPSS)", "Tanzanian_Price_Source": "ICT Procurement Quote", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 1200},
        {"Package_Code": "LAB-WET-BASIC", "Resource_Category": "Lab_Consumables", "Package_Description": "Basic Wet and Skills Lab (Reagents Gloves Disposables)", "Tanzanian_Price_Source": "MSD and GPSA Catalog", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 3500},
        {"Package_Code": "LAB-CLINICAL-ADV", "Resource_Category": "Lab_Consumables", "Package_Description": "Advanced Clinical and Diagnostic Lab (Test Kits Simulation)", "Tanzanian_Price_Source": "MSD Catalog", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 6500},
        {"Package_Code": "FLD-NONE", "Resource_Category": "Field_Clinical", "Package_Description": "No Off-Campus Fieldwork or Clinical Rotation", "Tanzanian_Price_Source": "None", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 0},
        {"Package_Code": "FLD-LOCAL-COUNCIL", "Resource_Category": "Field_Clinical", "Package_Description": "Local Municipal and Council Fieldwork (Dodoma DC/CC)", "Tanzanian_Price_Source": "Council MoU Rate", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 800},
        {"Package_Code": "FLD-RRH-CLINICAL", "Resource_Category": "Field_Clinical", "Package_Description": "Regional and Zonal Referral Hospital Clinical Rotation", "Tanzanian_Price_Source": "MoH and Hospital MoU", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 1500},
        {"Package_Code": "FLD-UPCOUNTRY", "Resource_Category": "Field_Clinical", "Package_Description": "Upcountry and Rural District Placement", "Tanzanian_Price_Source": "District Health MoU", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 1200},
    ]
)

DEFAULT_CURRICULUM = pd.DataFrame(
    [
        {"Module_Code": "HEM101", "Module_Name": "Foundations of Health Economics and Financing", "Year_of_Study": 1, "Semester": 1, "Credits": 12, "Lecture_Hrs": 45, "Tutorial_Hrs": 15, "Lab_Practical_Hrs": 0, "Field_Clinical_Hrs": 0, "Lab_Package": "LAB-NONE", "Field_Package": "FLD-NONE"},
        {"Module_Code": "HEM102", "Module_Name": "Biostatistics and Epidemiological Methods", "Year_of_Study": 1, "Semester": 1, "Credits": 12, "Lecture_Hrs": 30, "Tutorial_Hrs": 15, "Lab_Practical_Hrs": 30, "Field_Clinical_Hrs": 0, "Lab_Package": "LAB-COMP", "Field_Package": "FLD-NONE"},
        {"Module_Code": "HEM103", "Module_Name": "Health Systems and Policy Analysis in Tanzania", "Year_of_Study": 1, "Semester": 2, "Credits": 10, "Lecture_Hrs": 40, "Tutorial_Hrs": 10, "Lab_Practical_Hrs": 0, "Field_Clinical_Hrs": 15, "Lab_Package": "LAB-NONE", "Field_Package": "FLD-LOCAL-COUNCIL"},
        {"Module_Code": "HEM201", "Module_Name": "Economic Evaluation and HTA", "Year_of_Study": 2, "Semester": 1, "Credits": 15, "Lecture_Hrs": 30, "Tutorial_Hrs": 15, "Lab_Practical_Hrs": 45, "Field_Clinical_Hrs": 0, "Lab_Package": "LAB-COMP", "Field_Package": "FLD-NONE"},
        {"Module_Code": "HEM202", "Module_Name": "Hospital Costing and Resource Allocation", "Year_of_Study": 2, "Semester": 1, "Credits": 12, "Lecture_Hrs": 30, "Tutorial_Hrs": 10, "Lab_Practical_Hrs": 15, "Field_Clinical_Hrs": 30, "Lab_Package": "LAB-WET-BASIC", "Field_Package": "FLD-RRH-CLINICAL"},
        {"Module_Code": "HEM203", "Module_Name": "Field Practicum and Applied Research Project", "Year_of_Study": 2, "Semester": 2, "Credits": 18, "Lecture_Hrs": 10, "Tutorial_Hrs": 10, "Lab_Practical_Hrs": 0, "Field_Clinical_Hrs": 120, "Lab_Package": "LAB-COMP", "Field_Package": "FLD-UPCOUNTRY"},
    ]
)

DEFAULT_STAFF = pd.DataFrame(
    [
        {"Category": "Teaching", "Role_Title": "Senior Lecturer / Program Coordinator", "Headcount": 1, "Monthly_Gross_Salary_TZS": 3_800_000, "Monthly_Allowances_TZS": 450_000},
        {"Category": "Teaching", "Role_Title": "Lecturer", "Headcount": 2, "Monthly_Gross_Salary_TZS": 2_800_000, "Monthly_Allowances_TZS": 300_000},
        {"Category": "Teaching", "Role_Title": "Assistant Lecturer / Tutorial Assistant", "Headcount": 2, "Monthly_Gross_Salary_TZS": 1_900_000, "Monthly_Allowances_TZS": 200_000},
        {"Category": "Non-Teaching", "Role_Title": "Laboratory Scientist / ICT Technologist", "Headcount": 1, "Monthly_Gross_Salary_TZS": 1_650_000, "Monthly_Allowances_TZS": 150_000},
        {"Category": "Non-Teaching", "Role_Title": "Clinical & Field Placement Coordinator", "Headcount": 1, "Monthly_Gross_Salary_TZS": 1_800_000, "Monthly_Allowances_TZS": 200_000},
        {"Category": "Non-Teaching", "Role_Title": "Departmental Admin & Records Officer", "Headcount": 1, "Monthly_Gross_Salary_TZS": 1_100_000, "Monthly_Allowances_TZS": 100_000},
        {"Category": "Non-Teaching", "Role_Title": "Lab / Office Attendant", "Headcount": 1, "Monthly_Gross_Salary_TZS": 650_000, "Monthly_Allowances_TZS": 50_000},
    ]
)

if "catalog_df" not in st.session_state:
    st.session_state.catalog_df = DEFAULT_CATALOG.copy()
if "curriculum_df" not in st.session_state:
    st.session_state.curriculum_df = DEFAULT_CURRICULUM.copy()
if "staff_df" not in st.session_state:
    st.session_state.staff_df = DEFAULT_STAFF.copy()

# --- HEADER ---
st.title("🎓 Tanzania Academic Program Micro-Costing & 10-Year Tariff Engine")
st.markdown(
    "**Lead Health Economist Decision Support System** — Automated Curriculum-to-Catalog Micro-Costing, "
    "Explicit Teaching & Non-Teaching Payroll, Multi-Facility Appraisal (Owned vs. Rented vs. New Build), and 10-Year Tariff Optimization."
)

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("1. Program & Enrollment")
    program_name = st.text_input("Course Title", "BSc / Diploma in Applied Health Economics")
    regulator = st.selectbox("Regulatory Body", ["NACTVET (NTA Levels 4–6)", "TCU (UQF Levels 7–9)"])
    program_years = st.slider("Program Duration (Years)", 1, 4, 2)
    annual_intake = st.number_input("Target Annual Intake", min_value=15, max_value=500, value=60, step=5)
    attrition_rate = st.slider("Annual Student Attrition (%)", 0.0, 20.0, 5.0, 0.5) / 100.0
    ssr = st.number_input("Regulatory Staff-to-Student Ratio (1:N)", min_value=10, max_value=60, value=25)

    st.header("2. Dual-Tier Tariff Strategy")
    proposed_yr1_tuition = st.number_input(
        "Local Student Tariff Yr 1 (TZS)", min_value=500_000, max_value=15_000_000, value=2_450_000, step=50_000
    )
    intl_student_share = st.slider("International Student Share (%)", 0.0, 30.0, 5.0, 1.0) / 100.0
    intl_yr1_tuition_usd = st.number_input("International Tariff Yr 1 (USD)", min_value=500, max_value=10_000, value=1_800, step=100)
    usd_to_tzs_rate = st.number_input("Exchange Rate (TZS / USD)", min_value=2000, max_value=3500, value=2650, step=25)

    stepped_pricing = st.checkbox("Use 3-Year Stepped Tariff Adjustment", value=True)
    step_increase_pct = st.slider("Stepped Tariff Increase Every 3 Yrs (%)", 5.0, 25.0, 14.0, 1.0) / 100.0
    fee_leakage_rate = st.slider("Fee Default / Bursary Leakage (%)", 0.0, 15.0, 4.0, 0.5) / 100.0

    st.header("3. Tanzania Macro & Statutory")
    discount_rate = st.slider("BoT Discount Rate (%)", 3.0, 12.0, 6.25, 0.25) / 100.0
    inf_salary = st.slider("Salary Escalation (%/yr)", 2.0, 12.0, 5.5, 0.5) / 100.0
    inf_imported = st.slider("Imported Goods Inflation (%/yr)", 3.0, 15.0, 7.0, 0.5) / 100.0
    inf_local = st.slider("Local CPI / Utilities (%/yr)", 2.0, 10.0, 4.2, 0.2) / 100.0
    include_input_vat = st.checkbox("Include Non-Recoverable 18% Input VAT", value=True)

# --- TABS ---
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "📚 1. Curriculum Inputs",
        "👥 2. Teaching & Non-Teaching Staff",
        "🏢 3. Facilities (Owned / Rented / Build)",
        "📊 4. 10-Year Model & Capital Appraisal",
        "🎯 5. Competitor & HESLB Positioning",
        "🏷️ 6. Master Tanzania Price Catalog",
    ]
)

# ==========================================
# TAB 6: MASTER TANZANIA PRICE CATALOG
# ==========================================
with tab6:
    st.subheader("Master Tanzania Unit Price Catalog (MSD, GPSA & Hospital MoU Benchmarks)")
    st.info(
        "Maintain standard Tanzanian unit prices here. Whenever you edit contact hours or package codes in **Tab 1**, "
        "the engine automatically multiplies those syllabus hours by these catalog rates."
    )

    cat_upload = st.file_uploader("Upload Updated Price Catalog CSV (Optional)", type=["csv"], key="cat_up")
    if cat_upload is not None:
        st.session_state.catalog_df = pd.read_csv(cat_upload)

    edited_catalog = st.data_editor(
        st.session_state.catalog_df,
        num_rows="dynamic",
        use_container_width=True,
        key="catalog_editor",
    )

lab_codes = edited_catalog[edited_catalog["Resource_Category"] == "Lab_Consumables"]["Package_Code"].tolist()
field_codes = edited_catalog[edited_catalog["Resource_Category"] == "Field_Clinical"]["Package_Code"].tolist()

# ==========================================
# TAB 1: CURRICULUM & OPERATIONAL INPUTS
# ==========================================
with tab1:
    st.subheader("Step 1: Curriculum Syllabus & Auto-Calculated Direct Module Costs")
    st.caption(
        "Edit contact hours or select the **Lab_Package** and **Field_Package** from the Master Price Catalog (Tab 6). "
