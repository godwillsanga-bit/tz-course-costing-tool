# 🏛️ HEPIA EduCost — Academic Program Micro-Costing & 10-Year Tariff Engine

[![Open in Streamlit](https://streamlit.io)](https://streamlit.app)

**HEPIA EduCost** is an interactive health-economic decision support platform built for **Lead Health Economists, College Principals, Bursars, and Academic Planners** in Tanzania. It transforms raw academic curricula into fully-costed, inflation-adjusted 10-year tuition tariff strategies aligned with **NACTVET (NTA Levels 4–6)** and **TCU (UQF Levels 7–9)** standards.

---

### 🚀 Key Capabilities

1. **Automated Raw Curriculum Parser (`PDF`, `Word`, `Excel`, `CSV`)**
   - Extracts module codes, credit weights, lecture/tutorial/practical/clinical hours, and automatically maps modules to standardized resource packages.
2. **Master Tanzania Unit Price Catalog**
   - Links syllabus contact hours directly to local **MSD**, **GPSA**, institutional procurement, and hospital clinical MoU unit rates—automatically updating module costs whenever a syllabus changes.
3. **Granular Teaching, Support & Admin Payroll Engine**
   - Models **Full-Time**, **Part-Time**, **Program-Support** (Lab Scientists, Clinical Coordinators), and **Shared Central Admin** (Accountants, Admissions, QA, Librarians) via **FTE allocation**, incorporating Tanzanian statutory employer contributions (**10% NSSF/PSSSF + 3.5% SDL + 0.5% WCF = 14%**) and **18% non-recoverable Input VAT**.
4. **Simultaneous Multi-Facility Capital Appraisal**
   - Computes **Option A (Owned Campus EAC)**, **Option B (Rented Premises)**, and **Option C (New Construction CAPEX + Bank Loan Interest)** side by side, complete with **10-Year NPV**, **IRR**, and **Break-Even Student Thresholds**.
5. **Dynamic Profit Simulator, Competitor Benchmarking & Board Exports**
   - Evaluates local (TZS) and international (USD) tariffs against peer Tanzanian institutions and **HESLB loan caps**, generating interactive profit-margin gauges, plain-language management interpretation tables, and one-click **`.xlsx` Excel Board Packs** and **`.docx` Word Executive Policy Briefs**.

---

### 📂 Repository Structure

```text
tz-course-costing-tool/
├── app.py                     # Main Streamlit web application & HEPIA Admin Portal
├── requirements.txt           # Python dependencies
├── data/
│   ├── curriculum_template.csv
│   └── price_catalog.csv      # Standardized Tanzania unit price benchmarks
└── engine/
    ├── __init__.py
    ├── costing_engine.py      # 7-Cost-Center & 3-Facility financial math engine
    ├── defaults.py            # Default Tanzanian payroll, catalog & peer datasets
    ├── parser.py              # Multi-format curriculum extractor (PDF/DOCX/XLSX/CSV)
    ├── report_gen.py          # Plain-language table & Word (.docx) brief generator
    └── tariff_ui.py           # Dynamic profit simulator & KPI visual components
```

---

### 🔐 Institutional Access
* **Live Portal:** [HEPIA EduCost Web App](https://streamlit.app)
* Designed and engineered in Dodoma, Tanzania for strategic higher-education financial planning.
