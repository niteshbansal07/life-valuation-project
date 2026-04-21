# Read me file created using gpt

# Life Insurance Liability Valuation Model

A deterministic actuarial valuation project for a simplified 20-year term life insurance block. The model projects policy-level cash flows at an aggregate level and estimates reserve and liability metrics under base and sensitivity assumptions.

## What this project does

- Projects yearly in-force counts using mortality and lapse assumptions
- Calculates premium income, benefit outgo, acquisition expense, and maintenance expense
- Discounts projected net cash flows to produce present value metrics
- Estimates a best estimate liability (BEL) and a recursive beginning-of-year reserve
- Tests discount-rate, mortality, and lapse sensitivity scenarios

## Files

- `insurance_liability_valuation_model.xlsx` — Excel workbook with Inputs, Projection, Summary, and Sensitivity tabs
- `model.py` — Python version of the valuation model that exports CSVs and plots
- `outputs/` — generated CSV summaries and charts from the Python model

## Core modeling logic

### In-force roll-forward
For each projection year:

- `Deaths = InForce_BOY × qx`
- `Lapses = (InForce_BOY - Deaths) × lapse_rate`
- `InForce_EOY = InForce_BOY - Deaths - Lapses`

### Cash flows
- `Premium Income = InForce_BOY × annual_premium`
- `Benefit Outgo = Deaths × face_amount`
- `Maintenance Expense = InForce_BOY × maintenance_expense`
- `Net Cash Flow = Premium Income - Benefit Outgo - Acquisition Expense - Maintenance Expense`

### Valuation metrics
- `PV Net Cash Flow = Net Cash Flow × Discount Factor`
- `BEL = max(0, PV(Benefits + Expenses - Premiums))`
- `Reserve_t = max(0, -NetCashFlow_t + Reserve_(t+1)/(1+i))`

## Base assumptions

- Issue age: 35
- Projection term: 20 years
- Policy count: 1,000
- Face amount: 100,000
- Annual premium: 180
- Acquisition expense: 120 per new policy
- Maintenance expense: 35 per in-force policy
- Discount rate: 4.5%
- Lapse rates: 8% in year 1, 4% thereafter
- Mortality curve: increasing exponential approximation scaled by a mortality multiplier

## How to run the Python model

```bash
python model.py
```

The script creates:
- `outputs/projection.csv`
- `outputs/summary.csv`
- `outputs/sensitivity.csv`
- `outputs/reserve_profile.png`
- `outputs/net_cashflow_profile.png`
- `outputs/bel_sensitivity.png`

## Resume angle

This project is designed to support internship applications for actuarial pricing, valuation, and insurance analytics roles. It demonstrates:

- liability cash-flow projection
- actuarial assumption sensitivity
- reserve and BEL reporting
- structured Excel modeling
- Python-based validation and reporting
