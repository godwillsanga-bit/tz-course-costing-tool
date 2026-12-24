    t_df = staff_df[staff_df["Category"] == "Teaching"].copy()
    nt_df = staff_df[staff_df["Category"].isin(["Non-Teaching", "Program-Support", "Central-Admin"])].copy()
    for d in (t_df, nt_df):
        if "Allocation_%" not in d.columns:
            d["Allocation_%"] = 100.0
        d["FTE"] = d["Headcount"] * (d["Allocation_%"] / 100.0)

    base_t_hc = t_df["FTE"].sum()
    base_nt_hc = nt_df["FTE"].sum()
    base_t_pay = ((t_df["Monthly_Gross_Salary_TZS"] * 12.0 * t_df["FTE"]) * statutory_mult + (t_df["Monthly_Allowances_TZS"] * 12.0 * t_df["FTE"])).sum()
    base_nt_pay = ((nt_df["Monthly_Gross_Salary_TZS"] * 12.0 * nt_df["FTE"]) * statutory_mult + (nt_df["Monthly_Allowances_TZS"] * 12.0 * nt_df["FTE"])).sum()
