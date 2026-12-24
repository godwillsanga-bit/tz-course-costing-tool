import streamlit as st
from engine.costing_engine import price_curriculum_from_catalog
from engine.parser import parse_raw_curriculum_text, parse_uploaded_curriculum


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
