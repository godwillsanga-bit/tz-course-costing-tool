import numpy as np
import pandas as pd

def calculate_eac(capital_cost: float, rate: float, years: int) -> float:
    if capital_cost <= 0 or years <= 0:
        return 0.0
    if rate <= 0:
        return capital_cost / years
    return capital_cost / ((1.0 - (1.0 + rate) ** (-years)) / rate)

def calculate_npv(rate: float, cash_flows: list) -> float:
    return sum(cf / ((1.0 + rate) ** t) for t, cf in enumerate(cash_flows))

def calculate_irr(cash_flows: list) -> float:
    if all(cf >= 0 for cf in cash_flows) or all(cf <= 0 for cf in cash_flows):
        return np.nan
    roots = np.roots(list(reversed(cash_flows)))
    pos = [r for r in roots[np.isreal(roots)].real if r > 0]
    return (1.0 / min(pos, key=lambda r: abs(r - 1.0))) - 1.0 if pos else np.nan

def price_curriculum_from_catalog(curriculum_df: pd.DataFrame, catalog_df: pd.DataFrame) -> pd.DataFrame:
    df = curriculum_df.copy()
    pmap = dict(zip(catalog_df["Package_Code"], catalog_df["Unit_Cost_TZS"]))
    df["Lab_Unit_Rate_TZS"] = df["Lab_Package"].map(pmap).fillna(0.0)
    df["Field_Unit_Rate_TZS"] = df["Field_Package"].map(pmap).fillna(0.0)
    df["Auto_Lab_Cost_Per_Student_TZS"] = df["Lab_Practical_Hrs"] * df["Lab_Unit_Rate_TZS"]
    df["Auto_Field_Host_Cost_Per_Student_TZS"] = df["Field_Clinical_Hrs"] * df["Field_Unit_Rate_TZS"]
    df["Total_Module_Direct_Cost_Per_Student_TZS"] = df["Auto_Lab_Cost_Per_Student_TZS"] + df["Auto_Field_Host_Cost_Per_Student_TZS"]
    return df

def build_cohort_schedule(annual_intake: int, program_years: int, attrition_rate: float, horizon: int = 10) -> pd.DataFrame:
    records, cohorts = [], [0.0] * program_years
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
    r, util, vat = params["discount_rate"], params["space_utilization_share"], (1.18 if params["include_input_vat"] else 1.0)
    lec_m2, lab_m2, off_m2 = active_students * params["lecture_m2_per_student"], active_students * params["lab_m2_per_student"], total_staff_headcount * 9.0
    tot_m2 = lec_m2 + lab_m2 + off_m2
    utils = (params["annual_utilities_base"] + active_students * params["utilities_per_student"]) * vat
    eac_own = calculate_eac(tot_m2 * params["owned_replacement_cost_per_m2"], r, params["building_useful_life"]) * util
    rent = tot_m2 * params["monthly_rent_per_m2"] * 12.0 * util
    b_capex = ((lec_m2 + off_m2) * params["new_build_classroom_per_m2"] + lab_m2 * params["new_build_lab_per_m2"]) * vat
    eac_bld = calculate_eac(b_capex, r, params["building_useful_life"]) * util
    loan_int = b_capex * params["debt_financed_share"] * params["loan_interest_rate"] * util
    return {"Total_Area_m2": round(tot_m2, 1), "Build_CAPEX_Total_TZS": b_capex * util, "Option_A_Owned_TZS": eac_own + utils, "Option_B_Rented_TZS": rent + utils, "Option_C_NewBuild_TZS": eac_bld + loan_int + utils}

def run_10_year_projection(curriculum_df: pd.DataFrame, catalog_df: pd.DataFrame, staff_df: pd.DataFrame, params: dict) -> dict:
    vat, r, py = (1.18 if params["include_input_vat"] else 1.0), params["discount_rate"], params["program_years"]
    priced = price_curriculum_from_catalog(curriculum_df, catalog_df)
    ann_field = priced["Field_Clinical_Hrs"].sum() / py
    cons_unit = (priced["Auto_Lab_Cost_Per_Student_TZS"].sum() / py) * vat
    host_unit = priced["Auto_Field_Host_Cost_Per_Student_TZS"].sum() / py
    cohorts = build_cohort_schedule(params["annual_intake"], py, params["attrition_rate"], 10)
    stat_mult = 1.0 + params["nssf_psssf_rate"] + params["sdl_rate"] + params["wcf_rate"]
    df_s = staff_df.copy()
    for col, dval in [("Employment_Type", "Full-Time"), ("Allocation_%", 100.0), ("Annual_Contact_Hrs", 0.0), ("Hourly_Rate_TZS", 0.0)]:
        if col not in df_s.columns:
            df_s[col] = dval
    df_s["FTE"] = np.where(df_s["Employment_Type"] == "Full-Time", df_s["Headcount"] * (df_s["Allocation_%"] / 100.0), (df_s["Headcount"] * df_s["Annual_Contact_Hrs"]) / 380.0)
    df_s["Annual_Cost_TZS"] = np.where(df_s["Employment_Type"] == "Full-Time", (df_s["Monthly_Gross_Salary_TZS"] * 12.0 * df_s["FTE"]) * stat_mult + (df_s["Monthly_Allowances_TZS"] * 12.0 * df_s["FTE"]), df_s["Headcount"] * df_s["Annual_Contact_Hrs"] * df_s["Hourly_Rate_TZS"])
    t_df, nt_df = df_s[df_s["Category"] == "Teaching"], df_s[df_s["Category"] != "Teaching"]
    base_t_hc, base_nt_hc = t_df["FTE"].sum(), nt_df["FTE"].sum()
    base_t_pay, base_nt_pay = t_df["Annual_Cost_TZS"].sum(), nt_df["Annual_Cost_TZS"].sum()
    ft_t = t_df[t_df["Employment_Type"] == "Full-Time"]
    avg_lec = (ft_t["Annual_Cost_TZS"].sum() / ft_t["FTE"].sum()) if ft_t["FTE"].sum() > 0 else 36_000_000.0
    prelaunch = (params["curriculum_dev_workshop_cost"] + params["regulator_accreditation_fee"] + params["professional_council_fee"]) * vat
    eq_capex = params["equipment_it_capex"] * vat
    eac_eq = calculate_eac(eq_capex, r, params["equipment_useful_life"])
    peak_fac = calculate_facility_options(params, cohorts["Total_Active_Students"].max(), base_t_hc + base_nt_hc)
    cf_a, cf_b, cf_c = [-(prelaunch + eq_capex)], [-(prelaunch + eq_capex)], [-(prelaunch + eq_capex + peak_fac["Build_CAPEX_Total_TZS"])]
    rows, steady_bd, steady_be = [], {}, {}
    for _, row in cohorts.iterrows():
        yr, st_cnt, t = int(row["Year"]), row["Total_Active_Students"], int(row["Year"]) - 1
        inf_s, inf_i, inf_l = (1.0 + params["inf_salary"]) ** t, (1.0 + params["inf_imported"]) ** t, (1.0 + params["inf_local"]) ** t
        cc0 = (prelaunch / 3.0) if yr <= 3 else 0.0
        extra_lec = max(0.0, np.ceil(st_cnt / params["staff_student_ratio"]) - base_t_hc)
        eff_t_hc = base_t_hc + extra_lec
        cc1_t = (base_t_pay + extra_lec * avg_lec + (ann_field / 8.0) * np.ceil(st_cnt / 15.0) * params["supervision_per_diem"]) * inf_s
        cc1_nt = base_nt_pay * inf_s
        cc2_var = (cons_unit + host_unit) * inf_i + (params["exam_printing_per_student"] * vat * inf_l)
        cc2 = st_cnt * (cons_unit + host_unit) * inf_i + (params["external_examiner_base"] + st_cnt * params["exam_printing_per_student"]) * vat * inf_l
        cc3 = eac_eq + (eq_capex * params["equipment_maint_rate"] * inf_i) + ((eq_capex * 0.50 * inf_i) if yr == 6 else 0.0)
        fac = calculate_facility_options(params, st_cnt, eff_t_hc + base_nt_hc)
        cc4_a, cc4_b, cc4_c = fac["Option_A_Owned_TZS"] * inf_l, fac["Option_B_Rented_TZS"] * inf_l, fac["Option_C_NewBuild_TZS"] * inf_l
        mkt = (params["marketing_launch_budget"] if yr <= 2 else params["marketing_steady_budget"]) * vat
        svc_u = (params["student_support_per_head"] + params["regulator_qa_fee_per_student"]) * inf_l
        cc5 = (mkt + params["central_admin_overhead_base"]) * inf_l + st_cnt * svc_u
        buf = 1.0 + params["contingency_buffer_rate"]
        base_nf = cc0 + cc1_t + cc1_nt + cc2 + cc3 + cc5
        tc_a, tc_b, tc_c = (base_nf + cc4_a) * buf, (base_nf + cc4_b) * buf, (base_nf + cc4_c) * buf
        step = (yr - 1) // 3
        loc_t = round(params["proposed_yr1_tuition"] * ((1.0 + params["step_increase_pct"]) ** step if params["stepped_pricing"] else (1.0 + params["inf_local"]) ** t), -4)
        intl_t = (params["intl_yr1_tuition_usd"] * ((1.0 + params["step_increase_pct"]) ** step if params["stepped_pricing"] else (1.0 + 0.03) ** t)) * params["usd_to_tzs_rate"]
        blended = loc_t * (1.0 - params["intl_student_share"]) + intl_t * params["intl_student_share"]
        net_rev = st_cnt * blended * (1.0 - params["fee_leakage_rate"])
        cf_a.append(net_rev - tc_a + eac_eq)
        cf_b.append(net_rev - tc_b + eac_eq)
        cf_c.append(net_rev - tc_c + eac_eq)
        rows.append({"Year": yr, "Active_Students": st_cnt, "Teaching_FTE": round(eff_t_hc, 1), "NonTeaching_FTE": round(base_nt_hc, 1), "Local_Tuition_TZS": loc_t, "Blended_Tariff_TZS": blended, "Net_Revenue_TZS": net_rev, "Total_Cost_Owned_TZS": tc_a, "Total_Cost_Rented_TZS": tc_b, "Total_Cost_NewBuild_TZS": tc_c, "Unit_Cost_Owned_TZS": tc_a / st_cnt, "Unit_Cost_Rented_TZS": tc_b / st_cnt, "Unit_Cost_NewBuild_TZS": tc_c / st_cnt, "Net_Surplus_Owned_TZS": net_rev - tc_a, "Net_Surplus_Rented_TZS": net_rev - tc_b, "Net_Surplus_NewBuild_TZS": net_rev - tc_c, "Margin_Owned_%": (net_rev - tc_a) / net_rev * 100 if net_rev > 0 else 0.0, "Margin_Rented_%": (net_rev - tc_b) / net_rev * 100 if net_rev > 0 else 0.0, "Margin_NewBuild_%": (net_rev - tc_c) / net_rev * 100 if net_rev > 0 else 0.0})
        if yr == min(py, 10):
            cm = max(1.0, blended * (1.0 - params["fee_leakage_rate"]) - (cc2_var + svc_u) * buf)
            vtot = (cc2_var + svc_u) * buf * st_cnt
            steady_be = {"BreakEven_Students_Owned": np.ceil((tc_a - vtot) / cm), "BreakEven_Students_Rented": np.ceil((tc_b - vtot) / cm), "BreakEven_Students_NewBuild": np.ceil((tc_c - vtot) / cm)}
            steady_bd = {"CC0: Pre-Launch": cc0, "CC1A: Teaching Payroll": cc1_t, "CC1B: Non-Teaching Payroll": cc1_nt, "CC2: Consumables & Field": cc2, "CC3: Equipment": cc3, "CC4A: Owned": cc4_a, "CC4B: Rented": cc4_b, "CC4C: New Build": cc4_c, "CC5: Admin & Marketing": cc5, "CC6: Contingency": (base_nf + cc4_b) * params["contingency_buffer_rate"]}
    return {"projections": pd.DataFrame(rows), "priced_curriculum": priced, "cohorts": cohorts, "breakdown": steady_bd, "breakeven": steady_be, "appraisal": {"NPV_Owned_TZS": calculate_npv(r, cf_a), "NPV_Rented_TZS": calculate_npv(r, cf_b), "NPV_NewBuild_TZS": calculate_npv(r, cf_c), "IRR_Owned_%": calculate_irr(cf_a) * 100, "IRR_Rented_%": calculate_irr(cf_b) * 100, "IRR_NewBuild_%": calculate_irr(cf_c) * 100}, "facility_area_m2": peak_fac["Total_Area_m2"], "build_capex_tzs": peak_fac["Build_CAPEX_Total_TZS"]}
    
