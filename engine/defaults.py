import pandas as pd

def get_default_catalog() -> pd.DataFrame:
    return pd.DataFrame([
        {"Package_Code": "LAB-NONE", "Resource_Category": "Lab_Consumables", "Package_Description": "Pure Theory Only", "Tanzanian_Price_Source": "College Framework", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 0},
        {"Package_Code": "LAB-COMP", "Resource_Category": "Lab_Consumables", "Package_Description": "Computer / Stats Software Lab", "Tanzanian_Price_Source": "ICT Quote", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 1200},
        {"Package_Code": "LAB-WET-BASIC", "Resource_Category": "Lab_Consumables", "Package_Description": "Basic Wet / Skills Lab", "Tanzanian_Price_Source": "MSD and GPSA", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 3500},
        {"Package_Code": "LAB-CLINICAL-ADV", "Resource_Category": "Lab_Consumables", "Package_Description": "Advanced Clinical Lab", "Tanzanian_Price_Source": "MSD Catalog", "Unit_Basis": "Per_Lab_Hour", "Unit_Cost_TZS": 6500},
        {"Package_Code": "FLD-NONE", "Resource_Category": "Field_Clinical", "Package_Description": "No Fieldwork / Clinical", "Tanzanian_Price_Source": "None", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 0},
        {"Package_Code": "FLD-LOCAL-COUNCIL", "Resource_Category": "Field_Clinical", "Package_Description": "Local Council Fieldwork", "Tanzanian_Price_Source": "Council MoU", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 800},
        {"Package_Code": "FLD-RRH-CLINICAL", "Resource_Category": "Field_Clinical", "Package_Description": "Referral Hospital Rotation", "Tanzanian_Price_Source": "MoH / RRH MoU", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 1500},
        {"Package_Code": "FLD-UPCOUNTRY", "Resource_Category": "Field_Clinical", "Package_Description": "Upcountry District Placement", "Tanzanian_Price_Source": "District MoU", "Unit_Basis": "Per_Field_Hour", "Unit_Cost_TZS": 1200},
    ])

def get_default_curriculum() -> pd.DataFrame:
    return pd.DataFrame([
        {"Module_Code": "HEM101", "Module_Name": "Health Economics & Financing", "Year_of_Study": 1, "Semester": 1, "Credits": 12, "Lecture_Hrs": 45, "Tutorial_Hrs": 15, "Lab_Practical_Hrs": 0, "Field_Clinical_Hrs": 0, "Lab_Package": "LAB-NONE", "Field_Package": "FLD-NONE"},
        {"Module_Code": "HEM102", "Module_Name": "Biostatistics & Epidemiology", "Year_of_Study": 1, "Semester": 1, "Credits": 12, "Lecture_Hrs": 30, "Tutorial_Hrs": 15, "Lab_Practical_Hrs": 30, "Field_Clinical_Hrs": 0, "Lab_Package": "LAB-COMP", "Field_Package": "FLD-NONE"},
        {"Module_Code": "HEM103", "Module_Name": "Health Systems & Policy TZ", "Year_of_Study": 1, "Semester": 2, "Credits": 10, "Lecture_Hrs": 40, "Tutorial_Hrs": 10, "Lab_Practical_Hrs": 0, "Field_Clinical_Hrs": 15, "Lab_Package": "LAB-NONE", "Field_Package": "FLD-LOCAL-COUNCIL"},
        {"Module_Code": "HEM201", "Module_Name": "Economic Evaluation & HTA", "Year_of_Study": 2, "Semester": 1, "Credits": 15, "Lecture_Hrs": 30, "Tutorial_Hrs": 15, "Lab_Practical_Hrs": 45, "Field_Clinical_Hrs": 0, "Lab_Package": "LAB-COMP", "Field_Package": "FLD-NONE"},
        {"Module_Code": "HEM202", "Module_Name": "Hospital Costing & Allocation", "Year_of_Study": 2, "Semester": 1, "Credits": 12, "Lecture_Hrs": 30, "Tutorial_Hrs": 10, "Lab_Practical_Hrs": 15, "Field_Clinical_Hrs": 30, "Lab_Package": "LAB-WET-BASIC", "Field_Package": "FLD-RRH-CLINICAL"},
        {"Module_Code": "HEM203", "Module_Name": "Field Practicum & Research", "Year_of_Study": 2, "Semester": 2, "Credits": 18, "Lecture_Hrs": 10, "Tutorial_Hrs": 10, "Lab_Practical_Hrs": 0, "Field_Clinical_Hrs": 120, "Lab_Package": "LAB-COMP", "Field_Package": "FLD-UPCOUNTRY"},
    ])

def get_default_staff() -> pd.DataFrame:
    return pd.DataFrame([
        {"Category": "Teaching", "Employment_Type": "Full-Time", "Role_Title": "Senior Lecturer (Coordinator - Scale A)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 4_100_000, "Monthly_Allowances_TZS": 500_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Teaching", "Employment_Type": "Full-Time", "Role_Title": "Lecturer (PhD / Senior Step)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 3_200_000, "Monthly_Allowances_TZS": 350_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Teaching", "Employment_Type": "Full-Time", "Role_Title": "Lecturer (Masters / Entry Step)", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 2_650_000, "Monthly_Allowances_TZS": 250_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Teaching", "Employment_Type": "Full-Time", "Role_Title": "Assistant Lecturer", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 1_950_000, "Monthly_Allowances_TZS": 150_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Teaching", "Employment_Type": "Part-Time", "Role_Title": "Visiting Specialist / Consultant (Part-Time)", "Headcount": 2, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 0, "Monthly_Allowances_TZS": 0, "Annual_Contact_Hrs": 60, "Hourly_Rate_TZS": 55_000},
        {"Category": "Teaching", "Employment_Type": "Part-Time", "Role_Title": "Part-Time Lecturer / Tutorial Facilitator", "Headcount": 2, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 0, "Monthly_Allowances_TZS": 0, "Annual_Contact_Hrs": 90, "Hourly_Rate_TZS": 35_000},
        {"Category": "Program-Support", "Employment_Type": "Part-Time", "Role_Title": "Hospital Clinical Preceptor (Part-Time)", "Headcount": 2, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 0, "Monthly_Allowances_TZS": 0, "Annual_Contact_Hrs": 80, "Hourly_Rate_TZS": 25_000},
        {"Category": "Program-Support", "Employment_Type": "Full-Time", "Role_Title": "Laboratory Scientist / ICT Technologist", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 1_650_000, "Monthly_Allowances_TZS": 150_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Program-Support", "Employment_Type": "Full-Time", "Role_Title": "Clinical & Field Placement Coordinator", "Headcount": 1, "Allocation_%": 100, "Monthly_Gross_Salary_TZS": 1_800_000, "Monthly_Allowances_TZS": 200_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Central-Admin", "Employment_Type": "Full-Time", "Role_Title": "Senior Accountant (Student Fees & Grants)", "Headcount": 1, "Allocation_%": 20, "Monthly_Gross_Salary_TZS": 2_400_000, "Monthly_Allowances_TZS": 250_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Central-Admin", "Employment_Type": "Full-Time", "Role_Title": "Assistant Accountant (Payroll & Payables)", "Headcount": 1, "Allocation_%": 15, "Monthly_Gross_Salary_TZS": 1_550_000, "Monthly_Allowances_TZS": 150_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Central-Admin", "Employment_Type": "Full-Time", "Role_Title": "Admissions, Exams & Quality Assurance Officer", "Headcount": 1, "Allocation_%": 20, "Monthly_Gross_Salary_TZS": 1_900_000, "Monthly_Allowances_TZS": 200_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
        {"Category": "Central-Admin", "Employment_Type": "Full-Time", "Role_Title": "Librarian, ICT Network & Security Pool", "Headcount": 3, "Allocation_%": 15, "Monthly_Gross_Salary_TZS": 1_100_000, "Monthly_Allowances_TZS": 100_000, "Annual_Contact_Hrs": 0, "Hourly_Rate_TZS": 0},
    ])

def get_default_competitors() -> pd.DataFrame:
    return pd.DataFrame([
        {"Institution": "Peer Public University A", "Category": "Public", "Annual_Tuition_TZS": 1_500_000},
        {"Institution": "Peer Public College B", "Category": "Public", "Annual_Tuition_TZS": 1_800_000},
        {"Institution": "Peer Private University C", "Category": "Private", "Annual_Tuition_TZS": 2_600_000},
        {"Institution": "Peer Private Institute D", "Category": "Private", "Annual_Tuition_TZS": 2_950_000},
        {"Institution": "HESLB Max Loan Cap", "Category": "HESLB Benchmark", "Annual_Tuition_TZS": 2_200_000},
    ])
