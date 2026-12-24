    df_s = staff_df.copy()
    if "Employment_Type" not in df_s.columns:
        df_s["Employment_Type"] = "Full-Time"
    if "Allocation_%" not in df_s.columns:
        df_s["Allocation_%"] = 100.0
    if "Annual_Contact_Hrs" not in df_s.columns:
        df_s["Annual_Contact_Hrs"] = 0.0
    if "Hourly_Rate_TZS" not in df_s.columns:
        df_s["Hourly_Rate_TZS"] = 0.0

    df_s["FTE"] = np.where(
        df_s["Employment_Type"] == "Full-Time",
        df_s["Headcount"] * (df_s["Allocation_%"] / 100.0),
        (df_s["Headcount"] * df_s["Annual_Contact_Hrs"]) / 380.0,
    )
    df_s["Annual_Cost_TZS"] = np.where(
        df_s["Employment_Type"] == "Full-Time",
        (df_s["Monthly_Gross_Salary_TZS"] * 12.0 * df_s["FTE"]) * statutory_mult
        + (df_s["Monthly_Allowances_TZS"] * 12.0 * df_s["FTE"]),
        df_s["Headcount"] * df_s["Annual_Contact_Hrs"] * df_s["Hourly_Rate_TZS"],
    )

    t_df = df_s[df_s["Category"] == "Teaching"]
    nt_df = df_s[df_s["Category"] != "Teaching"]

    base_t_hc = t_df["FTE"].sum()
    base_nt_hc = nt_df["FTE"].sum()
    base_t_pay = t_df["Annual_Cost_TZS"].sum()
    base_nt_pay = nt_df["Annual_Cost_TZS"].sum()
    ft_t_df = t_df[t_df["Employment_Type"] == "Full-Time"]
    avg_lec_cost = (ft_t_df["Annual_Cost_TZS"].sum() / ft_t_df["FTE"].sum()) if ft_t_df["FTE"].sum() > 0 else 36_000_000.0
