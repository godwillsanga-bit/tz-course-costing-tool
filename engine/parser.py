import re
import docx
import pandas as pd
import pdfplumber

def _classify_packages(module_name: str, lab_hrs: float, field_hrs: float) -> tuple:
    text = str(module_name).lower()
    if lab_hrs <= 0 and not any(k in text for k in ["lab", "practical", "biostat", "gis", "informatics", "clinical", "skills", "simulation"]):
        lab_pkg = "LAB-NONE"
    elif any(k in text for k in ["clinical", "diagnostic", "surgery", "nursing", "midwifery", "pharmacy", "pathology", "simulation", "patient"]):
        lab_pkg = "LAB-CLINICAL-ADV"
    elif any(k in text for k in ["wet", "chemistry", "microbiology", "hematology", "biology", "anatomy", "skills", "reagent", "lab"]):
        lab_pkg = "LAB-WET-BASIC"
    else:
        lab_pkg = "LAB-COMP"

    if field_hrs <= 0 and not any(k in text for k in ["field", "practicum", "rotation", "attachment", "internship", "community", "hospital"]):
        field_pkg = "FLD-NONE"
    elif any(k in text for k in ["hospital", "clinical", "ward", "referral", "rrh", "medical"]):
        field_pkg = "FLD-RRH-CLINICAL"
    elif any(k in text for k in ["rural", "upcountry", "district", "regional"]):
        field_pkg = "FLD-UPCOUNTRY"
    else:
        field_pkg = "FLD-LOCAL-COUNCIL"
    return lab_pkg, field_pkg

def _normalize_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    df = raw_df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    col_map = {}
    for c in df.columns:
        if any(k in c for k in ["code", "module_id", "course_no"]):
            col_map[c] = "Module_Code"
        elif any(k in c for k in ["name", "title", "module", "course", "subject"]):
            if "Module_Name" not in col_map.values():
                col_map[c] = "Module_Name"
        elif "year" in c:
            col_map[c] = "Year_of_Study"
        elif "sem" in c:
            col_map[c] = "Semester"
        elif "credit" in c:
            col_map[c] = "Credits"
        elif any(k in c for k in ["lec", "lh"]):
            col_map[c] = "Lecture_Hrs"
        elif any(k in c for k in ["tut", "th", "sem_hrs"]):
            col_map[c] = "Tutorial_Hrs"
        elif any(k in c for k in ["lab", "prac", "ph", "skills"]):
            col_map[c] = "Lab_Practical_Hrs"
        elif any(k in c for k in ["field", "clin", "rot", "fh", "ch"]):
            col_map[c] = "Field_Clinical_Hrs"
    df = df.rename(columns=col_map)
    if "Module_Code" not in df.columns or "Module_Name" not in df.columns:
        return pd.DataFrame()
    df = df.dropna(subset=["Module_Code", "Module_Name"])
    df = df[df["Module_Code"].astype(str).str.match(r"^[A-Za-z]{2,5}\s*\d{2,4}")]
    if df.empty:
        return pd.DataFrame()

    for col, default in [("Year_of_Study", 1), ("Semester", 1), ("Credits", 10), ("Lecture_Hrs", 0), ("Tutorial_Hrs", 0), ("Lab_Practical_Hrs", 0), ("Field_Clinical_Hrs", 0)]:
        if col not in df.columns:
            df[col] = default
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)

    # If all contact hours are zero, estimate from NACTVET/TCU Credits (1 Credit = 10 Notional Hrs -> ~45% contact)
    zero_hrs = (df["Lecture_Hrs"] + df["Tutorial_Hrs"] + df["Lab_Practical_Hrs"] + df["Field_Clinical_Hrs"]) == 0
    df.loc[zero_hrs, "Lecture_Hrs"] = (df.loc[zero_hrs, "Credits"] * 3.0).round(0)
    df.loc[zero_hrs, "Tutorial_Hrs"] = (df.loc[zero_hrs, "Credits"] * 1.0).round(0)

    lab_pkgs, field_pkgs = [], []
    for _, r in df.iterrows():
        lp, fp = _classify_packages(r["Module_Name"], r["Lab_Practical_Hrs"], r["Field_Clinical_Hrs"])
        lab_pkgs.append(lp)
        field_pkgs.append(fp)
    df["Lab_Package"] = lab_pkgs
    df["Field_Package"] = field_pkgs
    keep = ["Module_Code", "Module_Name", "Year_of_Study", "Semester", "Credits", "Lecture_Hrs", "Tutorial_Hrs", "Lab_Practical_Hrs", "Field_Clinical_Hrs", "Lab_Package", "Field_Package"]
    return df[keep].reset_index(drop=True)

def parse_uploaded_curriculum(uploaded_file) -> pd.DataFrame:
    fname = uploaded_file.name.lower()
    if fname.endswith(".csv"):
        return _normalize_dataframe(pd.read_csv(uploaded_file))
    if fname.endswith((".xlsx", ".xls")):
        xl = pd.ExcelFile(uploaded_file)
        frames = [_normalize_dataframe(xl.parse(s)) for s in xl.sheet_names]
        valid = [f for f in frames if not f.empty]
        return pd.concat(valid, ignore_index=True) if valid else pd.DataFrame()
    if fname.endswith(".docx"):
        doc = docx.Document(uploaded_file)
        frames = []
        for tbl in doc.tables:
            data = [[cell.text.strip() for cell in row.cells] for row in tbl.rows]
            if len(data) > 1:
                frames.append(_normalize_dataframe(pd.DataFrame(data[1:], columns=data[0])))
        valid = [f for f in frames if not f.empty]
        return pd.concat(valid, ignore_index=True) if valid else pd.DataFrame()
    if fname.endswith(".pdf"):
        frames, text_rows = [], []
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                for tbl in page.extract_tables() or []:
                    if len(tbl) > 1 and tbl[0]:
                        frames.append(_normalize_dataframe(pd.DataFrame(tbl[1:], columns=tbl[0])))
                txt = page.extract_text() or ""
                for line in txt.splitlines():
                    m = re.match(r"^([A-Z]{2,5}\s*\d{2,4})\s+(.+?)\s+(\d{1,2})\s*$", line.strip())
                    if m:
                        text_rows.append({"Module_Code": m.group(1), "Module_Name": m.group(2), "Credits": int(m.group(3))})
        valid = [f for f in frames if not f.empty]
        if valid:
            return pd.concat(valid, ignore_index=True)
        if text_rows:
            return _normalize_dataframe(pd.DataFrame(text_rows))
    return pd.DataFrame()
