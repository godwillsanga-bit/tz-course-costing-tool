import numpy as np
import pandas as pd

def eac(cap, r, yrs):
    if cap <= 0 or yrs <= 0:
        return 0.0
    return cap / yrs if r <= 0 else cap / ((1.0 - (1.0 + r) ** (-yrs)) / r)

def npv(r, cfs):
    return sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cfs))

def irr(cfs):
    if all(c >= 0 for c in cfs) or all(c <= 0 for c in cfs):
        return np.nan
    roots = np.roots(list(reversed(cfs)))
    pos = [x for x in roots[np.isreal(roots)].real if x > 0]
    return (1.0 / min(pos, key=lambda x: abs(x - 1.0))) - 1.0 if pos else np.nan

def price_curriculum_from_catalog(curr_df, cat_df):
    df = curr_df.copy()
    pmap = dict(zip(cat_df["Package_Code"], cat_df["Unit_Cost_TZS"]))
    df["Lab_Unit_Rate_TZS"] = df["Lab_Package"].map(pmap).fillna(0.0)
    df["Field_Unit_Rate_TZS"] = df["Field_Package"].map(pmap).fillna(0.0)
    df["Auto_Lab_Cost_Per_Student_TZS"] = df["Lab_Practical_Hrs"] * df["Lab_Unit_Rate_TZS"]
    df["Auto_Field_Host_Cost_Per_Student_TZS"] = df["Field_Clinical_Hrs"] * df["Field_Unit_Rate_TZS"]
    df["Total_Module_Direct_Cost_Per_Student_TZS"] = df["Auto_Lab_Cost_Per_Student_TZS"] + df["Auto_Field_Host_Cost_Per_Student_TZS"]
    return df

def build_cohort_schedule(intake, py, attr, horizon=10):
    rows, coh = [], [0.0] * py
    for yr in range(1, horizon + 1):
        for c in range(py - 1, 0, -1):
            coh[c] = coh[c - 1] * (1.0 - attr)
        coh[0] = float(intake)
        rows.append({"Year": yr, "Total_Active_Students": round(sum(coh), 1)})
    return pd.DataFrame(rows)

def calc_fac(p, st_cnt, staff_cnt):
    r, u, vat = p["discount_rate"], p["space_utilization_share"], (1.18 if p["include_input_vat"] else 1.0)
    lec, lab, off = st_cnt * p["lecture_m2_per_student"], st_cnt * p["lab_m2_per_student"], staff_cnt * 9.0
    m2 = lec + lab + off
    ut = (p["annual_utilities_base"] + st_cnt * p["utilities_per_student"]) * vat
    b_cap = ((lec + off) * p["new_build_classroom_per_m2"] + lab * p["new_build_lab_per_m2"]) * vat
    return m2, b_cap * u, eac(m2 * p["owned_replacement_cost_per_m2"], r, p["building_useful_life"]) * u + ut, m2 * p["monthly_rent_per_m2"] * 12.0 * u + ut, eac(b_cap, r, p["building_useful_life"]) * u + b_cap * p["debt_financed_share"] * p["loan_interest_rate"] * u + ut

def run_10_year_projection(curr_df, cat_df, staff_df, p):
    vat, r, py = (1.18 if p["include_input_vat"] else 1.0), p["discount_rate"], p["program_years"]
    priced = price_curriculum_from_catalog(curr_df, cat_df)
    ann_fld = priced["Field_Clinical_Hrs"].sum() / py
    cons_u = (priced["Auto_Lab_Cost_Per_Student_TZS"].sum() / py) * vat
    host_u = priced["Auto_Field_Host_Cost_Per_Student_TZS"].sum() / py
    cohorts = build_cohort_schedule(p["annual_intake"], py, p["attrition_rate"], 10)
    smult = 1.0 + p["nssf_psssf_rate"] + p["sdl_rate"] + p["wcf_rate"]
    dfs = staff_df.copy()
    dfs["FTE"] = np.where(dfs.get("Employment_Type", "Full-Time") == "Full-Time", dfs["Headcount"] * (dfs.get("Allocation_%", 100.0) / 100.0), (dfs["Headcount"] * dfs.get("Annual_Contact_Hrs", 0.0)) / 380.0)
    dfs["Cost"] = np.where(dfs.get("Employment_Type", "Full-Time") == "Full-Time", (dfs["Monthly_Gross_Salary_TZS"] * 12.0 * dfs["FTE"]) * smult + (dfs["Monthly_Allowances_TZS"] * 12.0 * dfs["FTE"]), dfs["Headcount"] * dfs.get("Annual_Contact_Hrs", 0.0) * dfs.get("Hourly_Rate_TZS", 0.0))
    tdf, ntdf = dfs[dfs["Category"] == "Teaching"], dfs[dfs["Category"] != "Teaching"]
    bt_hc, bnt_hc, bt_pay, bnt_pay = tdf["FTE"].sum(), ntdf["FTE"].sum(), tdf["Cost"].sum(), ntdf["Cost"].sum()
    ft = tdf[tdf.get("Employment_Type", "Full-Time") == "Full-Time"]
    avg_lec = (ft["Cost"].sum() / ft["FTE"].sum()) if ft["FTE"].sum() > 0 else 36_000_000.0
    pre = (p["curriculum_dev_workshop_cost"] + p["regulator_accreditation_fee"] + p["professional_council_fee"]) * vat
    eq = p["equipment_it_capex"] * vat
    eac_eq = eac(eq, r, p["equipment_useful_life"])
    pm2, pcap, _, _, _ = calc_fac(p, cohorts["Total_Active_Students"].max(), bt_hc + bnt_hc)
    cfa, cfb, cfc = [-(pre + eq)], [-(pre + eq)], [-(pre + eq + pcap)]
    rows, s_bd, s_be = [], {}, {}
    for _, row in cohorts.iterrows():
        yr, stc, t = int(row["Year"]), row["Total_Active_Students"], int(row["Year"]) - 1
        is_, ii, il = (1.0 + p["inf_salary"]) ** t, (1.0 + p["inf_imported"]) ** t, (1.0 + p["inf_local"]) ** t
        cc0 = (pre / 3.0) if yr <= 3 else 0.0
        ex = max(0.0, np.ceil(stc / p["staff_student_ratio"]) - bt_hc)
        cc1t = (bt_pay + ex * avg_lec + (ann_fld / 8.0) * np.ceil(stc / 15.0) * p["supervision_per_diem"]) * is_
        cc1nt = bnt_pay * is_
        cc2v = (cons_u + host_u) * ii + (p["exam_printing_per_student"] * vat * il)
        cc2 = stc * (cons_u + host_u) * ii + (p["external_examiner_base"] + stc * p["exam_printing_per_student"]) * vat * il
        cc3 = eac_eq + (eq * p["equipment_maint_rate"] * ii) + ((eq * 0.50 * ii) if yr == 6 else 0.0)
        _, _, fa, fb, fc = calc_fac(p, stc, bt_hc + ex + bnt_hc)
        mkt = (p["marketing_launch_budget"] if yr <= 2 else p["marketing_steady_budget"]) * vat
        svcu = (p["student_support_per_head"] + p["regulator_qa_fee_per_student"]) * il
        cc5 = (mkt + p["central_admin_overhead_base"]) * il + stc * svcu
        buf = 1.0 + p["contingency_buffer_rate"]
        bnf = cc0 + cc1t + cc1nt + cc2 + cc3 + cc5
        tca, tcb, tcc = (bnf + fa * il) * buf, (bnf + fb * il) * buf, (bnf + fc * il) * buf
        stp = (yr - 1) // 3
        lt = round(p["proposed_yr1_tuition"] * ((1.0 + p["step_increase_pct"]) ** stp if p["stepped_pricing"] else (1.0 + p["inf_local"]) ** t), -4)
        it = (p["intl_yr1_tuition_usd"] * ((1.0 + p["step_increase_pct"]) ** stp if p["stepped_pricing"] else (1.0 + 0.03) ** t)) * p["usd_to_tzs_rate"]
        bl = lt * (1.0 - p["intl_student_share"]) + it * p["intl_student_share"]
        nr = stc * bl * (1.0 - p["fee_leakage_rate"])
        cfa.append(nr - tca + eac_eq); cfb.append(nr - tcb + eac_eq); cfc.append(nr - tcc + eac_eq)
        rows.append({"Year": yr, "Active_Students": stc, "Local_Tuition_TZS": lt, "Net_Revenue_TZS": nr, "Total_Cost_Owned_TZS": tca, "Total_Cost_Rented_TZS": tcb, "Total_Cost_NewBuild_TZS": tcc, "Unit_Cost_Owned_TZS": tca / stc, "Unit_Cost_Rented_TZS": tcb / stc, "Unit_Cost_NewBuild_TZS": tcc / stc, "Net_Surplus_Owned_TZS": nr - tca, "Net_Surplus_Rented_TZS": nr - tcb, "Net_Surplus_NewBuild_TZS": nr - tcc})
        if yr == min(py, 10):
            cm = max(1.0, bl * (1.0 - p["fee_leakage_rate"]) - (cc2v + svcu) * buf)
            vt = (cc2v + svcu) * buf * stc
            s_be = {"BreakEven_Students_Owned": np.ceil((tca - vt) / cm), "BreakEven_Students_Rented": np.ceil((tcb - vt) / cm), "BreakEven_Students_NewBuild": np.ceil((tcc - vt) / cm)}
            s_bd = {"CC0: Pre-Launch": cc0, "CC1A: Teaching": cc1t, "CC1B: Non-Teaching": cc1nt, "CC2: Consumables": cc2, "CC3: Equipment": cc3, "CC4B: Rented": fb * il, "CC5: Admin": cc5}
    appr = {"NPV_Owned_TZS": npv(r, cfa), "NPV_Rented_TZS": npv(r, cfb), "NPV_NewBuild_TZS": npv(r, cfc), "IRR_Owned_%": irr(cfa) * 100, "IRR_Rented_%": irr(cfb) * 100, "IRR_NewBuild_%": irr(cfc) * 100}
    return {"projections": pd.DataFrame(rows), "priced_curriculum": priced, "cohorts": cohorts, "breakdown": s_bd, "breakeven": s_be, "appraisal": appr}
