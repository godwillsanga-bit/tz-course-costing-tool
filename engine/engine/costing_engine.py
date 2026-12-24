import numpy as np
import pandas as pd


def calculate_eac(capital_cost: float, rate: float, years: int) -> float:
    """Calculate Equivalent Annual Cost (EAC) for capital assets."""
    if capital_cost <= 0 or years <= 0:
        return 0.0
    if rate <= 0:
        return capital_cost / years
    annuity_factor = (1.0 - (1.0 + rate) ** (-years)) / rate
    return capital_cost / annuity_factor


def calculate_npv(rate: float, cash_flows: list) -> float:
    """Compute Net Present Value given discount rate and cash flows (t=0 to T)."""
    return sum(cf / ((1.0 + rate) ** t) for t, cf in enumerate(cash_flows))


def calculate_irr(cash_flows: list) -> float:
    """Compute Internal Rate of Return using numpy roots."""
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


def price_curriculum_from_catalog(
    curriculum_df: pd.DataFrame, catalog_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Join curriculum contact hours with the Master Tanzania Price Catalog
    to auto-calculate module-level consumable and clinical host costs per student.
    """
    df = curriculum_df.copy()
    price_map = dict(zip(catalog_df["Package_Code"], catalog_df["Unit_Cost_TZS"]))

    df["Lab_Unit_Rate_TZS"] = df["Lab_Package"].map(price_map).fillna(0.0)
    df["Field_Unit_Rate_TZS"] = df["Field_Package"].map(price_map).fillna(0.0)

    df["Auto_Lab_Cost_Per_Student_TZS"] = (
        df["Lab_Practical_Hrs"] * df["Lab_Unit_Rate_TZS"]
    )
    df["Auto_Field_Host_Cost_Per_Student_TZS"] = (
        df["Field_Clinical_Hrs"] * df["Field_Unit_Rate_TZS"]
    )
    df["Total_Module_Direct_Cost_Per_Student_TZS"] = (
        df["Auto_Lab_Cost_Per_Student_TZS"] + df["Auto_Field_Host_Cost_Per_Student_TZS"]
    )
    return df


def build_cohort_schedule(
    annual_intake: int,
    program_years: int,
    attrition_rate: float,
    horizon: int = 10,
) -> pd.DataFrame:
    """Model multi-cohort student enrollment over 10 years with ramp-up lag and attrition."""
    records = []
    cohorts = [0.0] * program_years

    for yr in range(1, horizon + 1):
        for c in range(program_years - 1, 0, -1):
            cohorts[c] = cohorts[c - 1] * (1.0 - attrition_rate)
        cohorts[0] = float(annual_intake)

        total_students = sum(cohorts)
        row = {"Year": yr, "Total_Active_Students": round(total_students, 1)}
        for idx, val in enumerate(cohorts, start=1):
            row[f"Cohort_Yr_{idx}"] = round(val, 1)
        records.append(row)

    return pd.DataFrame(records)


def calculate_facility_options(
    params: dict, active_students: float, total_staff_headcount: float
) -> dict:
    """
    Compute annual facility costs across all 3 options side-by-side:
    Option A: Owning Existing Buildings (Opportunity/Replacement EAC)
    Option B: Renting / Leasing Space (Direct Cash Lease)
    Option C: New Construction / Renovation (Annuitized CAPEX + Debt Service)
    """
    r = params["discount_rate"]
    util_share = params["space_utilization_share"]
    vat_mult = 1.18 if params["include_input_vat"] else 1.0

    lecture_m2 = active_students * params["lecture_m2_per_student"]
    lab_m2 = active_students * params["lab_m2_per_student"]
    office_m2 = total_staff_headcount * 9.0
    total_m2 = lecture_m2 + lab_m2 + office_m2

    shared_utilities = (
        params["annual_utilities_base"]
        + (active_students * params["utilities_per_student"])
    ) * vat_mult

    # Option A: Owning Existing Buildings
    owned_building_val = total_m2 * params["owned_replacement_cost_per_m2"]
    eac_owned = (
        calculate_eac(owned_building_val, r, params["building_useful_life"])
        * util_share
    )
    option_a_total = eac_owned + shared_utilities

    # Option B: Renting / Leasing
    annual_rent = total_m2 * params["monthly_rent_per_m2"] * 12.0 * util_share
    option_b_total = annual_rent + shared_utilities

    # Option C: New Construction / Renovation
    build_capex = (
        (lecture_m2 + office_m2) * params["new_build_classroom_per_m2"]
        + lab_m2 * params["new_build_lab_per_m2"]
    ) * vat_mult
    eac_build = (
        calculate_eac(build_capex, r, params["building_useful_life"]) * util_share
    )
    annual_loan_interest = (
        build_capex
        * params["debt_financed_share"]
        * params["loan_interest_rate"]
        * util_share
    )
    option_c_total = eac_build + annual_loan_interest + shared_utilities

    return {
        "Total_Area_m2": round(total_m2, 1),
        "Build_CAPEX_Total_TZS": build_capex * util_share,
        "Shared_Utilities_TZS": shared_utilities,
        "Option_A_Owned_TZS": option_a_total,
        "Option_B_Rented_TZS": option_b_total,
        "Option_C_NewBuild_TZS": option_c_total,
    }


def run_10_year_projection(
    curriculum_df: pd.DataFrame,
    catalog_df: pd.DataFrame,
    staff_df: pd.DataFrame,
    params: dict,
) -> dict:
    """
    Execute full 7-Cost-Center micro-costing driven dynamically by the
    curriculum + Master Tanzania Price Catalog, Teaching + Non-Teaching payroll,
    break-even student solver, NPV/IRR appraisal, and 10-year tariff simulation.
    """
    vat_mult = 1.18 if params["include_input_vat"] else 1.0
    r = params["discount_rate"]
    program_years = params["program_years"]

    priced_curriculum = price_curriculum_from_catalog(curriculum_df, catalog_df)

    total_lecture_hrs = priced_curriculum["Lecture_Hrs"].sum()
    total_tutorial_hrs = priced_curriculum["Tutorial_Hrs"].sum()
    total_lab_hrs = priced_curriculum["Lab_Practical_Hrs"].sum()
    total_field_hrs = priced_curriculum["Field_Clinical_Hrs"].sum()

    annual_teach_hrs = (
        total_lecture_hrs + total_tutorial_hrs + total_lab_hrs
    ) / program_years
    annual_field_hrs = total_field_hrs / program_years

    consumable_per_student = (
        priced_curriculum["Auto_Lab_Cost_Per_Student_TZS"].sum() / program_years
    ) * vat_mult
    clinical_host_per_student = (
        priced_curriculum["Auto_Field_Host_Cost_Per_Student_TZS"].sum() / program_years
    )

    cohort_df = build_cohort_schedule(
        annual_intake=params["annual_intake"],
        program_years=program_years,
        attrition_rate=params["attrition_rate"],
        horizon=10,
    )

    statutory_payroll_mult = 1.0 + (
        params["nssf_psssf_rate"] + params["sdl_rate"] + params["wcf_rate"]
    )

    teaching_df = staff_df[staff_df["Category"] == "Teaching"].copy()
    non_teaching_df = staff_df[staff_df["Category"] == "Non-Teaching"].copy()

    base_teaching_headcount = teaching_df["Headcount"].sum()
    base_non_teaching_headcount = non_teaching_df["Headcount"].sum()

    def compute_cadre_annual_cost(df_sub: pd.DataFrame) -> float:
        if df_sub.empty:
            return 0.0
        annual_gross = df_sub["Monthly_Gross_Salary_TZS"] * 12.0 * df_sub["Headcount"]
        annual_allowances = (
            df_sub["Monthly_Allowances_TZS"] * 12.0 * df_sub["Headcount"]
        )
        return (annual_gross * statutory_payroll_mult + annual_allowances).sum()

    base_teaching_payroll = compute_cadre_annual_cost(teaching_df)
    base_non_teaching_payroll = compute_cadre_annual_cost(non_teaching_df)
    avg_lecturer_cost_for_scaling = (
        base_teaching_payroll / base_teaching_headcount
        if base_teaching_headcount > 0
        else 36_000_000.0
    )

    # CC0: Pre-Launch & Accreditation (Amortized over Years 1-3)
    prelaunch_total = (
        params["curriculum_dev_workshop_cost"]
        + params["regulator_accreditation_fee"]
        + params["professional_council_fee"]
    ) * vat_mult
    annual_prelaunch_amort = prelaunch_total / 3.0

    # CC3: Equipment & IT Systems
    equip_capex = params["equipment_it_capex"] * vat_mult
    eac_equipment = calculate_eac(equip_capex, r, params["equipment_useful_life"])
    annual_equip_maint = equip_capex * params["equipment_maint_rate"]

    projection_rows = []
    steady_breakdown = {}
    steady_breakeven = {}

    cf_owned = [-(prelaunch_total + equip_capex)]
    cf_rented = [-(prelaunch_total + equip_capex)]
    max_students = cohort_df["Total_Active_Students"].max()
    peak_fac = calculate_facility_options(
        params, max_students, base_teaching_headcount + base_non_teaching_headcount
    )
    cf_newbuild = [-(prelaunch_total + equip_capex + peak_fac["Build_CAPEX_Total_TZS"])]

    for _, row in cohort_df.iterrows():
        yr = int(row["Year"])
        students = row["Total_Active_Students"]
        t = yr - 1

        inf_salary = (1.0 + params["inf_salary"]) ** t
        inf_imported = (1.0 + params["inf_imported"]) ** t
        inf_local = (1.0 + params["inf_local"]) ** t

        # CC0: Pre-launch
        cc0 = annual_prelaunch_amort if yr <= 3 else 0.0

        # CC1A: Teaching Staff
        ssr_required_teaching = np.ceil(students / params["staff_student_ratio"])
        extra_lecturers = max(0.0, ssr_required_teaching - base_teaching_headcount)
        effective_teaching_headcount = base_teaching_headcount + extra_lecturers

        part_time_cost = (
            annual_teach_hrs
            * params["part_time_share"]
            * params["part_time_hourly_rate"]
        )
        field_supervision_cost = (
            (annual_field_hrs / 8.0)
            * np.ceil(students / 15.0)
            * params["supervision_per_diem"]
        )
        cc1_teaching = (
            base_teaching_payroll
            + (extra_lecturers * avg_lecturer_cost_for_scaling)
            + part_time_cost
            + field_supervision_cost
        ) * inf_salary

        # CC1B: Dedicated Non-Teaching Staff
