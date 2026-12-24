import io
import docx
import pandas as pd

def build_layperson_table(program_name: str, steady_row: pd.Series, tariff_1: float, prof_1: float, m_1: float, tariff_2: float, prof_2: float, m_2: float, req_n: int, program_years: int, tariff_3: float, prof_3: float, m_3: float, avg_comp: float) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "Pricing Strategy": "1. Basic Cash Operating Tariff",
            "Annual Fee (TZS)": f"TZS {tariff_1:,.0f}",
            "Net Profit / Student": f"TZS {prof_1:,.0f} ({m_1:.1f}%)",
            "Plain-Language Meaning (For Non-Economists)": f"Covers all day-to-day cash costs (lecturers' salaries, utilities, lab supplies) at your current cohort size ({int(steady_row['Active_Students'])} students) and leaves TZS {prof_1:,.0f} profit per student—assuming existing buildings are already paid off.",
            "Strategic Action": "Best if the course has low competition or uses existing college classrooms without new loans.",
        },
        {
            "Pricing Strategy": "2. Below Competitors + Net Profit",
            "Annual Fee (TZS)": f"TZS {tariff_2:,.0f}",
            "Net Profit / Student": f"TZS {prof_2:,.0f} ({m_2:.1f}%)",
            "Plain-Language Meaning (For Non-Economists)": f"Sets the fee cheaper than private rival colleges (Avg: TZS {avg_comp:,.0f}) so more students enroll. Once total students reach {req_n} ({int(-(-req_n // program_years))} new students/year), fixed salaries are shared across more students and the college earns TZS {prof_2:,.0f} pure profit per student.",
            "Strategic Action": f"Recommended launch fee to attract high student volume—pair with marketing to hit {int(-(-req_n // program_years))} intakes/year.",
        },
        {
            "Pricing Strategy": "3. Full New-Build Capital Tariff",
            "Annual Fee (TZS)": f"TZS {tariff_3:,.0f}",
            "Net Profit / Student": f"TZS {prof_3:,.0f} ({m_3:.1f}%)",
            "Plain-Language Meaning (For Non-Economists)": f"Forces this single course to pay off brand-new building construction and bank loan interest from scratch while keeping a {m_3:.1f}% surplus. Only affordable if intake scales up significantly or buildings are shared.",
            "Strategic Action": "Use only if constructing dedicated new buildings without external donor/government capital grants.",
        },
    ])

def generate_word_brief(program_name: str, regulator: str, proj_df: pd.DataFrame, lay_df: pd.DataFrame, appr: dict) -> bytes:
    doc = docx.Document()
    doc.add_heading(f"Executive Policy Brief: Micro-Costing & 10-Year Tariff Proposal", level=1)
    doc.add_paragraph(f"Program: {program_name} | Regulatory Framework: {regulator}")

    doc.add_heading("1. Executive Summary & Plain-Language Decision Guide", level=2)
    doc.add_paragraph(
        "This brief presents an activity-based micro-costing analysis and 10-year financial projection. "
        "The table below translates the technical unit-cost outputs into everyday financial choices for College Management:"
    )

    tbl = doc.add_table(rows=1, cols=len(lay_df.columns))
    tbl.style = "Table Grid"
    for i, col_name in enumerate(lay_df.columns):
        tbl.rows[0].cells[i].text = str(col_name)
    for _, r in lay_df.iterrows():
        cells = tbl.add_row().cells
        for i, val in enumerate(r):
            cells[i].text = str(val)

    doc.add_heading("2. Facility Infrastructure & 10-Year Capital Appraisal (NPV & IRR)", level=2)
    doc.add_paragraph(
        f"• Option A (Owned Existing Campus): 10-Year NPV = TZS {appr['NPV_Owned_TZS']:,.0f} (IRR: {appr['IRR_Owned_%']:.1f}%)\n"
        f"• Option B (Rented / Leased Premises): 10-Year NPV = TZS {appr['NPV_Rented_TZS']:,.0f} (IRR: {appr['IRR_Rented_%']:.1f}%)\n"
        f"• Option C (New Construction + Debt): 10-Year NPV = TZS {appr['NPV_NewBuild_TZS']:,.0f} (IRR: {appr['IRR_NewBuild_%']:.1f}%)"
    )

    doc.add_heading("3. 10-Year Stepped Tuition & Unit Cost Trajectory", level=2)
    p_sub = proj_df[["Year", "Active_Students", "Local_Tuition_TZS", "Unit_Cost_Owned_TZS", "Unit_Cost_Rented_TZS", "Unit_Cost_NewBuild_TZS"]].copy()
    tbl2 = doc.add_table(rows=1, cols=len(p_sub.columns))
    tbl2.style = "Table Grid"
    for i, c in enumerate(p_sub.columns):
        tbl2.rows[0].cells[i].text = str(c)
    for _, r in p_sub.iterrows():
        cells = tbl2.add_row().cells
        cells[0].text = str(int(r["Year"]))
        cells[1].text = f"{r['Active_Students']:.0f}"
        for idx, cname in enumerate(["Local_Tuition_TZS", "Unit_Cost_Owned_TZS", "Unit_Cost_Rented_TZS", "Unit_Cost_NewBuild_TZS"], start=2):
            cells[idx].text = f"TZS {r[cname]:,.0f}"

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
