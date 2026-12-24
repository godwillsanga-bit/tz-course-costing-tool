import re
import docx
import pandas as pd
import pdfplumber

MODULE_CODE_RE = re.compile(r"\b([A-Za-z]{2,6}[\s\-/]?\d{3,5}[A-Za-z]?)\b")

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

def _find_header_and_build_df(rows: list[list]) -> pd.DataFrame:
    cleaned = [[str(c or "").replace("\n", " ").strip() for c in r] for r in rows if any(c and str(c).strip() for c in r)]
    if len(cleaned) < 2:
        return pd.DataFrame()
    header_idx = 0
    for i, r in enumerate(cleaned[:5]):
        joined = " ".join(r).lower()
        if any(k in joined for k in ["code", "module", "course", "subject", "title", "credit"]):
            header_idx = i
            break
    headers = [h if h else f"col_{idx}" for idx, h in enumerate(cleaned[header_idx])]
    return pd.DataFrame(cleaned[header_idx + 1:], columns=headers)

def _normalize_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()
    df = raw_df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    col_map = {}
    for c in df.columns:
        if any(k in c for k in ["code", "module_id", "course_no", "module no"]):
            col_map[c] = "Module_Code"
        elif any(k in c for k in ["name", "title", "module", "course", "subject", "description"]):
            if "Module_Name" not in col_map.values():
                col_map[c] = "Module_Name"
        elif "year" in c:
            col_map[c] = "Year_of_Study"
        elif "sem" in c and "hrs" not in c:
            col_map[c] = "Semester"
        elif "credit" in c or c == "cr":
            col_map[c] = "Credits"
        elif any(k in c for k in ["lec", "lh"]) or c == "l":
            col_map[c] = "Lecture_Hrs"
        elif any(k in c for k in ["tut", "th", "sem_hrs"]) or c == "t":
            col_map[c] = "Tutorial_Hrs"
        elif any(k in c for k in ["lab", "prac", "ph", "skills"]) or c == "p":
            col_map[c] = "Lab_Practical_Hrs"
        elif any(k in c for k in ["field", "clin", "rot", "fh", "ch"]) or c == "f":
            col_map[c] = "Field_Clinical_Hrs"
    df = df.rename(columns=col_map)
    if "Module_Code" not in df.columns or "Module_Name" not in df.columns:
        return pd.DataFrame()

    df["Module_Code"] = df["Module_Code"].astype(str).str.replace("\n", " ").str.strip()
    df["Module_Name"] = df["Module_Name"].astype(str).str.replace("\n", " ").str.strip()
    df = df[df["Module_Code"].str.match(r"^[A-Za-z]{2,6}[\s\-/]?\d{3,5}[A-Za-z]?$")]
    df = df[df["Module_Name"].str.len() > 2]
    if df.empty:
        return pd.DataFrame()

    for col, default in [
        ("Year_of_Study", 1), ("Semester", 1), ("Credits", 10),
        ("Lecture_Hrs", 0), ("Tutorial_Hrs", 0), ("Lab_Practical_Hrs", 0), ("Field_Clinical_Hrs", 0)
    ]:
        if col not in df.columns:
            df[col] = default
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)

    # Infer Year_of_Study from NACTVET level digit if present (e.g., 04101 -> Yr 1, 05101 -> Yr 2, 06101 -> Yr 3)
    for idx, r in df.iterrows():
        m = re.search(r"0([456])\d{3}", str(r["Module_Code"]))
        if m and int(r["Year_of_Study"]) == 1:
            df.at[idx, "Year_of_Study"] = int(m.group(1)) - 3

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

    keep = [
        "Module_Code", "Module_Name", "Year_of_Study", "Semester", "Credits",
        "Lecture_Hrs", "Tutorial_Hrs", "Lab_Practical_Hrs", "Field_Clinical_Hrs",
        "Lab_Package", "Field_Package"
    ]
    return df[keep].drop_duplicates(subset=["Module_Code"]).reset_index(drop=True)

def parse_raw_curriculum_text(raw_text: str) -> pd.DataFrame:
    """Extracts modules from raw pasted text or PDF/DOCX lines."""
    if not raw_text or not raw_text.strip():
        return pd.DataFrame()

    # Check if user pasted CSV/TSV tabular text
    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    if any("\t" in l for l in lines[:3]):
        rows = [l.split("\t") for l in lines]
        df_tsv = _normalize_dataframe(_find_header_and_build_df(rows))
        if not df_tsv.empty:
            return df_tsv

    current_year, current_sem = 1, 1
    extracted = []
    for line in lines:
        low = line.lower()
        yr_m = re.search(r"\byear\s*([1-4])\b", low)
        if yr_m and len(line) < 40:
            current_year = int(yr_m.group(1))
        sem_m = re.search(r"\bsemester\s*([1-2]|i{1,2})\b", low)
        if sem_m and len(line) < 40:
            val = sem_m.group(1)
            current_sem = 1 if val in ("1", "i") else 2

        code_m = re.match(r"^([A-Za-z]{2,6}[\s\-/]?\d{3,5}[A-Za-z]?)\s+(.+)$", line)
        if not code_m:
            continue
        code = code_m.group(1).strip()
        rest = code_m.group(2).strip()

        # Pull trailing numeric columns (e.g., Credits, Lecture, Tutorial, Practical, Field)
        nums_m = re.search(r"((?:\s+\d+(?:\.\d+)?)+)\s*$", rest)
        nums = []
        if nums_m:
            nums = [float(x) for x in nums_m.group(1).split()]
            title = rest[:nums_m.start()].strip(" -–:|")
        else:
            title = rest.strip(" -–:|")

        if len(title) < 3:
            continue

        credits = nums[0] if len(nums) >= 1 and nums[0] <= 40 else 10
        lec = nums[1] if len(nums) >= 2 else 0
        tut = nums[2] if len(nums) >= 3 else 0
        prac = nums[3] if len(nums) >= 4 else 0
        fld = nums[4] if len(nums) >= 5 else 0

        extracted.append({
            "Module_Code": code,
            "Module_Name": title,
            "Year_of_Study": current_year,
            "Semester": current_sem,
            "Credits": credits,
            "Lecture_Hrs": lec,
            "Tutorial_Hrs": tut,
            "Lab_Practical_Hrs": prac,
            "Field_Clinical_Hrs": fld,
        })

    return _normalize_dataframe(pd.DataFrame(extracted)) if extracted else pd.DataFrame()

def parse_uploaded_curriculum(uploaded_file) -> tuple[pd.DataFrame, str]:
    """Returns (parsed_dataframe, diagnostic_message)."""
    fname = uploaded_file.name.lower()
    if fname.endswith(".csv"):
        df = _normalize_dataframe(pd.read_csv(uploaded_file))
        return df, "" if not df.empty else "CSV did not match expected module columns."

    if fname.endswith((".xlsx", ".xls")):
        xl = pd.ExcelFile(uploaded_file)
        frames = [_normalize_dataframe(xl.parse(s)) for s in xl.sheet_names]
        valid = [f for f in frames if not f.empty]
        df = pd.concat(valid, ignore_index=True) if valid else pd.DataFrame()
        return df, "" if not df.empty else "No module tables detected across Excel sheets."

    if fname.endswith(".docx"):
        doc = docx.Document(uploaded_file)
        frames = []
        for tbl in doc.tables:
            data = [[cell.text.strip() for cell in row.cells] for row in tbl.rows]
            frames.append(_normalize_dataframe(_find_header_and_build_df(data)))
        valid = [f for f in frames if not f.empty]
        if valid:
            return pd.concat(valid, ignore_index=True), ""
        full_text = "\n".join(p.text for p in doc.paragraphs)
        df = parse_raw_curriculum_text(full_text)
        return df, "" if not df.empty else "Could not find module codes in Word document."

    if fname.endswith(".pdf"):
        frames, all_text = [], []
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                for tbl in page.extract_tables() or []:
                    frames.append(_normalize_dataframe(_find_header_and_build_df(tbl)))
                all_text.append(page.extract_text() or "")
        valid = [f for f in frames if not f.empty]
        if valid:
            return pd.concat(valid, ignore_index=True), ""
        joined_text = "\n".join(all_text).strip()
        if not joined_text:
            return pd.DataFrame(), "This PDF appears to be a scanned image (0 selectable characters). Paste the text below or upload an Excel/Word/text-based PDF."
        df = parse_raw_curriculum_text(joined_text)
        if not df.empty:
            return df, ""
        preview = joined_text[:300].replace("\n", " | ")
        return pd.DataFrame(), f"Read text from PDF but found no module codes. Sample text read: '{preview}...'"

    return pd.DataFrame(), "Unsupported file format."

