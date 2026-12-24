def get_default_staff() -> pd.DataFrame:
    return pd.DataFrame([
        {"Category": "Teaching", "Role_Title": "Senior Lecturer (Coordinator - Scale A)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 4_100_000, "Monthly_Allowances_TZS": 500_000},
        {"Category": "Teaching", "Role_Title": "Lecturer (PhD / Senior Step)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 3_200_000, "Monthly_Allowances_TZS": 350_000},
        {"Category": "Teaching", "Role_Title": "Lecturer (Masters / Entry Step)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 2_650_000, "Monthly_Allowances_TZS": 250_000},
        {"Category": "Teaching", "Role_Title": "Assistant Lecturer (Step 2)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 2_100_000, "Monthly_Allowances_TZS": 200_000},
        {"Category": "Teaching", "Role_Title": "Assistant Lecturer (Step 1)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 1_850_000, "Monthly_Allowances_TZS": 150_000},
        {"Category": "Program-Support", "Role_Title": "Laboratory Scientist / ICT Technologist", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 1_650_000, "Monthly_Allowances_TZS": 150_000},
        {"Category": "Program-Support", "Role_Title": "Clinical & Field Placement Coordinator", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 1_800_000, "Monthly_Allowances_TZS": 200_000},
        {"Category": "Program-Support", "Role_Title": "Departmental Admin & Records Officer", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 1_100_000, "Monthly_Allowances_TZS": 100_000},
        {"Category": "Central-Admin", "Role_Title": "Senior Accountant (Student Fees & Grants)", "Headcount": 1, "Allocation_%": 20, "Monthly_Gross_Salary_TZS": 2_400_000, "Monthly_Allowances_TZS": 250_000},
        {"Category": "Central-Admin", "Role_Title": "Assistant Accountant (Payroll & Payables)", "Headcount": 1, "Allocation_%": 15, "Monthly_Gross_Salary_TZS": 1_550_000, "Monthly_Allowances_TZS": 150_000},
        {"Category": "Central-Admin", "Role_Title": "Admissions, Exams & Quality Assurance Officer", "Headcount": 1, "Allocation_%": 20, "Monthly_Gross_Salary_TZS": 1_900_000, "Monthly_Allowances_TZS": 200_000},
        {"Category": "Central-Admin", "Role_Title": "Librarian, ICT Network & Security Pool", "Headcount": 3, "Allocation_%": 15, "Monthly_Gross_Salary_TZS": 1_100_000, "Monthly_Allowances_TZS": 100_000},
    ])
