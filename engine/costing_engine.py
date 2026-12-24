import numpy as np
import pandas as pd

def calculate_eac(capital_cost: float, rate: float, years: int) -> float:
    if capital_cost <= 0 or years <= 0:
        return 0.0
    if rate <= 0:
        return capital_cost / years
    annuity_factor = (1.0 - (1.0 + rate) ** (-years)) / rate
    return capital_cost / annuity_factor

def calculate_npv(rate: float, cash_flows: list) -> float:
    return sum(cf / ((1.0 + rate) ** t) for t, cf in enumerate(cash_flows))

def calculate_irr(cash_flows: list) -> float:
    if all(cf >= 0 for cf in cash_flows) or all(cf <= 0 for cf in cash_flows):
        return np.nan
    coeffs = list(reversed(cash_flows))
    roots = np.roots(coeffs)
    real_roots = roots[np.isreal(roots)].real
    positive_roots = [r for r in real_roots if r > 0]
    if not positive_roots:
        return np.nan
    closest_root = min(positive_roots, key=lambda r: abs(r - 1.0))
    return (1.0 / closest_root) - 1.0

def price_curriculum_from_catalog(curriculum_df: pd.DataFrame, catalog_df: pd.DataFrame) -> pd.DataFrame:
    df = curriculum_df.copy()
    price_map = dict(zip(catalog_df["Package_Code"], catalog_df["Unit_Cost_TZS"]))
    df["Lab_Unit_Rate_TZS"] = df["Lab_Package"].map(price_map).fillna(0.0)
    df["Field_Unit_Rate_TZS"] = df["Field_Package"].map(price_map).fillna(0.0)
    df["Auto_Lab_Cost_Per_Student_TZS"] = df["Lab_Practical_Hrs"] * df["Lab_Unit_Rate_TZS"]
    df["Auto_Field_Host_Cost_Per_Student_TZS"] = df["Field_Clinical_Hrs"] * df["Field_Unit_Rate_TZS"]
    df["Total_Module_Direct_Cost_Per_Student_TZS"] = df["Auto_Lab_Cost_Per_Student_TZS"] + df["Auto_Field_Host_Cost_Per_Student_TZS"]
    return df

def build_cohort_schedule(annual_intake: int, program_years: int, attrition_rate: float, horizon: int = 10) -> pd.DataFrame:
    records = []
    cohorts = [0.0] * program_years
    for yr in range(1, horizon + 1):
        for c in range(program_years - 1, 0, -1):
            cohorts[c] = cohorts[c - 1] * (1.0 - attrition_rate)
        cohorts[0] = float(annual_intake)
        row = {"Year": yr, "Total_Active_Students": round(sum(cohorts), 1)}
        for idx, val in enumerate(cohorts, start=1):
            row[f"Cohort_Yr_{idx}"] = round(val, 1)
        records.append(row)
    return pd.DataFrame(records)

def calculate_facility_options(params: dict, active_students: float, total_staff_headcount: float) -> dict:
    r = params["discount_rate"]
    util_share = params["space_utilization_share"]
    vat_mult = 1.18 if params["include_input_vat"] else 1.0
    lecture_m2 = active_students * params["lecture_m2_per_student"]
    lab_m2 = active_students * params["lab_m2_per_student"]
    office_m2 = total_staff_headcount * 9.0
    total_m2 = lecture_m2 + lab_m2 + office_m2
    shared_utilities = (params["annual_utilities_base"] + (active_students * params["utilities_per_student"])) * vat_mult
    eac_owned = calculate_eac(total_m2 * params["owned_replacement_cost_per_m2"], r, params["building_useful_life"]) * util_share
    annual_rent = total_m2 * params["monthly_rent_per_m2"] * 12.0 * util_share
    build_capex = ((lecture_m2 + office_m2) * params["new_build_classroom_per_m2"] + lab_m2 * params["new_build_lab_per_m2"]) * vat_mult
    eac_build = calculate_eac(build_capex, r, params["building_useful_life"]) * util_share
    annual_loan_interest = build_capex * params["debt_financed_share"] * params["loan_interest_rate"] * util_share
    return {
        "Total_Area_m2": round(total_m2, 1),
        "Build_CAPEX_Total_TZS": build_capex * util_share,
        "Shared_Utilities_TZS": shared_utilities,
        "Option_A_Owned_TZS": eac_owned + shared_utilities,
        "Option_B_Rented_TZS": annual_rent + shared_utilities,
        "Option_C_NewBuild_TZS": eac_build + annual_loan_interest + shared_utilities,
    }

def run_10_year_projection(curriculum_df: pd.DataFrame, catalog_df: pd.DataFrame, staff_df: pd.DataFrame, params: dict) -> dict:
    vat_mult = 1.18 if params["include_input_vat"] else 1.0
    r = params["discount_rate"]
    program_years = params["program_years"]
    priced_curriculum = price_curriculum_from_catalog(curriculum_df, catalog_df)
    annual_teach_hrs = (priced_curriculum["Lecture_Hrs"].sum() + priced_curriculum["Tutorial_Hrs"].sum() + priced_curriculum["Lab_Practical_Hrs"].sum()) / program_years
    annual_field_hrs = priced_curriculum["Field_Clinical_Hrs"].sum() / program_years
    consumable_per_student = (priced_curriculum["Auto_Lab_Cost_Per_Student_TZS"].sum() / program_years) * vat_mult
    clinical_host_per_student = priced_curriculum["Auto_Field_Host_Cost_Per_Student_TZS"].sum() / program_years
    cohort_df = build_cohort_schedule(params["annual_intake"], program_years, params["attrition_rate"], 10)
    statutory_mult = 1.0 + params["nssf_psssf_rate"] + params["sdl_rate"] + params["wcf_rate"]
    t_df = staff_df[staff_df["Category"] == "Teaching"]
    nt_df = staff_df[staff_df["Category"] == "Non-Teaching"]
    base_t_hc = t_df["Headcount"].sum()
    base_nt_hc = nt_df["Headcount"].sum()
    base_t_pay = ((t_df["Monthly_Gross_Salary_TZS"] * 12.0 * t_df["Headcount"]) * statutory_mult + (t_df["Monthly_Allowances_TZS"] * 12.0 * t_df["Headcount"])).sum()
    base_nt_pay = ((nt_df["Monthly_Gross_Salary_TZS"] * 12.0 * nt_df["Headcount"]) * statutory_mult + (nt_df["Monthly_Allowances_TZS"] * 12.0 * nt_df["Headcount"])).sum()
    avg_lec_cost = base_t_pay / base_t_hc if base_t_hc > 0 else 36_000_000.0
    prelaunch_total = (params["curriculum_dev_workshop_cost"] + params["regulator_accreditation_fee"] + params["professional_council_fee"]) * vat_mult
    equip_capex = params["equipment_it_capex"] * vat_mult
    eac_equip = calculate_eac(equip_capex, r, params["equipment_useful_life"])
    max_students = cohort_df["Total_Active_Students"].max()
    peak_fac = calculate_facility_options(params, max_students, base_t_hc + base_nt_hc)
    cf_owned, cf_rented, cf_newbuild = [-(prelaunch_total + equip_capex)], [-(prelaunch_total + equip_capex)], [-(prelaunch_total + equip_capex + peak_fac["Build_CAPEX_Total_TZS"])]
    rows, steady_bd, steady_be = [], {}, {}
    for _, row in cohort_df.iterrows():
        yr, students, t = int(row["Year"]), row["Total_Active_Students"], int(row["Year"]) - 1
        inf_s, inf_i, inf_l = (1.0 + params["inf_salary"]) ** t, (1.0 + params["inf_imported"]) ** t, (1.0 + params["inf_local"]) ** t
        cc0 = (prelaunch_total / 3.0) if yr <= 3 else 0.0
        extra_lec = max(0.0, np.ceil(students / params["staff_student_ratio"]) - base_t_hc)
        eff_t_hc = base_t_hc + extra_lec
        cc1_t = (base_t_pay + extra_lec * avg_lec_cost + annual_teach_hrs * params["part_time_share"] * params["part_time_hourly_rate"] + (annual_field_hrs / 8.0) * np.ceil(students / 15.0) * params["supervision_per_diem"]) * inf_s
        cc1_nt = base_nt_pay * inf_s
        cc2_var = (consumable_per_student + clinical_host_per_student) * inf_i + (params["exam_printing_per_student"] * vat_mult * inf_l)
        cc2 = students * (consumable_per_student + clinical_host_per_student) * inf_i + (params["external_examiner_base"] + students * params["exam_printing_per_student"]) * vat_mult * inf_l
        cc3 = eac_equip + (equip_capex * params["equipment_maint_rate"] * inf_i) + ((equip_capex * 0.50 * inf_i) if yr == 6 else 0.0)
        fac = calculate_facility_options(params, students, eff_t_hc + base_nt_hc)
        cc4_a, cc4_b, cc4_c = fac["Option_A_Owned_TZS"] * inf_l, fac["Option_B_Rented_TZS"] * inf_l, fac["Option_C_NewBuild_TZS"] * inf_l
        mkt = (params["marketing_launch_budget"] if yr <= 2 else params["marketing_steady_budget"]) * vat_mult
        svc_unit = (params["student_support_per_head"] + params["regulator_qa_fee_per_student"]) * inf_l
        cc5 = (mkt + params["central_admin_overhead_base"]) * inf_l + students * svc_unit
        buf = 1.0 + params["contingency_buffer_rate"]
        base_nf = cc0 + cc1_t + cc1_nt + cc2 + cc3 + cc5
        tc_a, tc_b, tc_c = (base_nf + cc4_a) * buf, (base_nf + cc4_b) * buf, (base_nf + cc4_c) * buf
        step = (yr - 1) // 3
        loc_t = round(params["proposed_yr1_tuition"] * ((1.0 + params["step_increase_pct"]) ** step if params["stepped_pricing"] else (1.0 + params["inf_local"]) ** t), -4)
        intl_t = (params["intl_yr1_tuition_usd"] * ((1.0 + params["step_increase_pct"]) ** step if params["stepped_pricing"] else (1.0 + 0.03) ** t)) * params["usd_to_tzs_rate"]
        blended = loc_t * (1.0 - params["intl_student_share"]) + intl_t * params["intl_student_share"]
        net_rev = students * blended * (1.0 - params["fee_leakage_rate"])
        cf_owned.append(net_rev - tc_a + eac_equip)
        cf_rented.append(net_rev - tc_b + eac_equip)
        cf_newbuild.append(net_rev - tc_c + eac_equip)
        rows.append({
            "Year": yr, "Active_Students": students, "Teaching_FTE": int(eff_t_hc), "NonTeaching_FTE": int(base_nt_hc),
            "Local_Tuition_TZS": loc_t, "Blended_Tariff_TZS": blended, "Net_Revenue_TZS": net_rev,
            "Total_Cost_Owned_TZS": tc_a, "Total_Cost_Rented_TZS": tc_b, "Total_Cost_NewBuild_TZS": tc_c,
            "Unit_Cost_Owned_TZS": tc_a / students, "Unit_Cost_Rented_TZS": tc_b / students, "Unit_Cost_NewBuild_TZS": tc_c / students,
            "Net_Surplus_Owned_TZS": net_rev - tc_a, "Net_Surplus_Rented_TZS": net_rev - tc_b, "Net_Surplus_NewBuild_TZS": net_rev - tc_c,
            "Margin_Owned_%": (net_rev - tc_a) / net_rev * 100 if net_rev > 0 else 0.0,
            "Margin_Rented_%": (net_rev - tc_b) / net_rev * 100 if net_rev > 0 else 0.0,
            "Margin_NewBuild_%": (net_rev - tc_c) / net_rev * 100 if net_rev > 0 else 0.0,
        })
        if yr == min(program_years, 10):
            cm = max(1.0, blended * (1.0 - params["fee_leakage_rate"]) - (cc2_var + svc_unit) * buf)
            var_tot = (cc2_var + svc_unit) * buf * students
            steady_be = {"BreakEven_Students_Owned": np.ceil((tc_a - var_tot) / cm), "BreakEven_Students_Rented": np.ceil((tc_b - var_tot) / cm), "BreakEven_Students_NewBuild": np.ceil((tc_c - var_tot) / cm)}
            steady_bd = {"CC0: Pre-Launch": cc0, "CC1A: Teaching Payroll": cc1_t, "CC1B: Non-Teaching Payroll": cc1_nt, "CC2: Consumables & Field": cc2, "CC3: Equipment": cc3, "CC4A: Owned": cc4_a, "CC4B: Rented": cc4_b, "CC4C: New Build": cc4_c, "CC5: Admin & Marketing": cc5, "CC6: Contingency": (base_nf + cc4_b) * params["contingency_buffer_rate"]}

    return {
        "projections": pd.DataFrame(rows), "priced_curriculum": priced_curriculum, "cohorts": cohort_df,
        "breakdown": steady_bd, "breakeven": steady_be,
        "appraisal": {"NPV_Owned_TZS": calculate_npv(r, cf_owned), "NPV_Rented_TZS": calculate_npv(r, cf_rented), "NPV_NewBuild_TZS": calculate_npv(r, cf_newbuild), "IRR_Owned_%": calculate_irr(cf_owned) * 100, "IRR_Rented_%": calculate_irr(cf_rented) * 100, "IRR_NewBuild_%": calculate_irr(cf_newbuild) * 100},
        "facility_area_m2": peak_fac["Total_Area_m2"], "build_capex_tzs": peak_fac["Build_CAPEX_Total_TZS"],
    }
