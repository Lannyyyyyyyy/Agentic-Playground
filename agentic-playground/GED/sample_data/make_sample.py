#!/usr/bin/env python3
"""
Generate a SYNTHETIC sample returns CSV for the insight engine.

Building the CSV from dicts (not hand-editing 50+ columns) avoids column-
misalignment bugs and documents the exact schema the engine expects. All
figures are fabricated and internally consistent (refund = payments - total_tax;
withholding = payments - estimated_tax >= 0). Not real customer data.
"""
import csv
from pathlib import Path

# Full column order the engine reads (must match 02_pull_returns.sql.template).
COLUMNS = [
    "auth_id", "tax_year", "filing_status", "resident_state",
    "num_exemptions", "num_dependents", "age_dependent_min", "age_dependent_max",
    "amount_total_income", "agi", "amount_taxable_income",
    "amount_salaries_and_wages", "amount_taxable_interest", "amount_ordinary_dividends",
    "amount_capital_gain", "amount_business_income", "amount_taxable_pension",
    "amount_taxable_ira", "amount_taxable_social_sec", "amount_unemployment",
    "amount_total_deductions", "num_scha",
    "amount_mortgage_interest", "amount_state_local_tax", "amount_real_estate_tax",
    "amount_ira_deduction", "amount_student_loan_interest_deduction",
    "amount_total_tax", "amount_amt", "amount_self_employment_tax", "amount_other_taxes",
    "amount_unreported_ss_medicare_tax", "amount_deductible_self_employment_tax",
    "amount_total_credits", "amount_child_tax_credit", "amount_additional_child_tax_credit",
    "amount_eitc", "amount_child_care_credit", "amount_education_credit",
    "amount_retirement_savings_credit", "amount_foreign_tax_credit",
    "amount_residential_energy_credit", "premium_tax_credit", "advanced_premium_tax_credit",
    "amount_other_credits", "education_expenses_american_opportunity_credit",
    "education_expenses_lifetime_learning_credit",
    "amount_total_payments", "amount_estimated_tax", "amount_refund",
    "num_w2", "num_schb", "num_schc", "num_schd", "num_sche",
]

def row(**kw):
    """A row with all columns defaulting to 0/empty, overridden by kwargs."""
    r = {c: 0 for c in COLUMNS}
    r["resident_state"] = "CA"
    r.update(kw)
    # Enforce the accounting identity: refund = total_payments - total_tax.
    r["amount_refund"] = r["amount_total_payments"] - r["amount_total_tax"]
    return r

RETURNS = [
    # --- SAMPLE_A: new dependent -> Child Tax Credit ---
    row(auth_id="SAMPLE_A", tax_year=2024, filing_status="MarriedFilingJointly",
        num_exemptions=2, amount_total_income=98000, agi=98000, amount_taxable_income=68800,
        amount_salaries_and_wages=96000, amount_taxable_interest=200, amount_ordinary_dividends=300,
        amount_total_deductions=29200, amount_total_tax=7800, amount_total_payments=11400),
    row(auth_id="SAMPLE_A", tax_year=2025, filing_status="MarriedFilingJointly",
        num_exemptions=3, num_dependents=1, age_dependent_min=2, age_dependent_max=2,
        amount_total_income=101500, agi=101500, amount_taxable_income=71500,
        amount_salaries_and_wages=99500, amount_taxable_interest=250, amount_ordinary_dividends=350,
        amount_total_deductions=30000, amount_total_tax=4400, amount_total_credits=2000,
        amount_child_tax_credit=2000, amount_total_payments=11400),

    # --- SAMPLE_B: big investment year (capital gains + NIIT) ---
    row(auth_id="SAMPLE_B", tax_year=2024, filing_status="Single", resident_state="NY",
        num_exemptions=1, amount_total_income=150000, agi=150000, amount_taxable_income=135000,
        amount_salaries_and_wages=108000, amount_taxable_interest=1200, amount_ordinary_dividends=3300,
        amount_capital_gain=35000, amount_total_deductions=14600, amount_total_tax=25050,
        amount_total_payments=18550, num_schd=1),
    row(auth_id="SAMPLE_B", tax_year=2025, filing_status="Single", resident_state="NY",
        num_exemptions=1, amount_total_income=250000, agi=250000, amount_taxable_income=235000,
        amount_salaries_and_wages=112000, amount_taxable_interest=1800, amount_ordinary_dividends=4200,
        amount_capital_gain=120000, amount_total_deductions=15000, amount_total_tax=51400,
        amount_total_payments=23400, num_schd=1),

    # --- SAMPLE_C: self-employment wind-down (SE tax falls) + Saver's Credit ---
    row(auth_id="SAMPLE_C", tax_year=2024, filing_status="Single", resident_state="TX",
        num_exemptions=1, amount_total_income=120000, agi=120000, amount_taxable_income=100400,
        amount_taxable_interest=400, amount_business_income=108000, amount_total_deductions=14600,
        amount_total_tax=30400, amount_self_employment_tax=12800,
        amount_deductible_self_employment_tax=6400, amount_total_payments=20600, num_schc=1),
    row(auth_id="SAMPLE_C", tax_year=2025, filing_status="Single", resident_state="TX",
        num_exemptions=1, amount_total_income=82000, agi=82000, amount_taxable_income=66600,
        amount_taxable_interest=300, amount_business_income=70000, amount_total_deductions=15000,
        amount_total_tax=13000, amount_self_employment_tax=3300,
        amount_deductible_self_employment_tax=1650, amount_total_credits=200,
        amount_retirement_savings_credit=200, amount_total_payments=14500, num_schc=1),
]

def main():
    out = Path(__file__).resolve().parent / "returns_sample.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r in RETURNS:
            w.writerow(r)
    print(f"wrote {out}  ({len(RETURNS)} rows, {len(COLUMNS)} columns)")

if __name__ == "__main__":
    main()
