# Tax Law Reference — TY2024 vs TY2025

Machine-readable values live in `tax_law_reference.json`. This note explains how the pipeline uses them.

## Verification status (2026-06-02)
- ✅ Standard deductions (all statuses, both years) — confirmed from IRS newsroom releases.
- ✅ Single & MFJ brackets (both years) — confirmed from IRS newsroom releases.
- ✅ TY2025 HoH 10% breakpoint ($17,000) — confirmed from IRS federal-rates page.
- ✅ AMT exemptions, EITC max, adoption credit — confirmed from IRS newsroom releases.
- ◑ HoH/MFS full bracket tables + LTCG breakpoints — standard published figures; primary Rev. Proc. PDFs cited in JSON for re-verification if needed before production.
- ✅ Additional Medicare Tax / NIIT thresholds — statutory, NOT inflation-indexed (frozen $200K single / $250K MFJ).

## How the pipeline attributes YoY change to "law"
1. **Standard deduction lift:** TY24→TY25 single rose $14,600→$15,000 (+$400). For a customer taking the standard deduction, this *reduces* taxable income by the delta automatically — a law-driven refund tailwind.
2. **Bracket widening (~2.7%):** each threshold moved up ~2.7%. Same nominal income → slightly less tax in TY25 ("inflation relief"). The pipeline recomputes tax on TY25 income using BOTH years' brackets to isolate this effect.
3. **Frozen thresholds (creep):** Additional Medicare Tax / NIIT lines did NOT move. A customer whose wages rose past $200K owes these in TY25 but maybe not TY24 — a law-driven *headwind* even with no behavior change.
4. **Credit parameters:** CTC ($2,000/child) and phaseouts unchanged TY24→TY25; EITC max rose with inflation. So a CTC change is almost always *behavior* (dependents changed), while small EITC shifts can be law.

## Decomposition formula (per customer)
```
Δ total_tax  =  Δ_income_effect  +  Δ_law_effect  +  Δ_credits_effect  +  residual
```
- `Δ_law_effect` ≈ tax(TY25 taxable income @ TY24 brackets+std) − tax(TY25 taxable income @ TY25 brackets+std)
- `Δ_income_effect` ≈ tax(TY25 @ TY24 law) − tax(TY24 @ TY24 law)
- `Δ_credits_effect` ≈ −(credits25 − credits24)
- `residual` captures AMT, additional medicare, QBI, cap-gains-rate mix, etc. (flagged when material)

This is an approximation for *explanation*, not return re-computation. Always anchor the headline numbers to the actual TaxML `amount_total_tax` / `amount_refund`.
