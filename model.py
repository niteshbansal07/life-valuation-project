from dataclasses import dataclass
from pathlib import Path
import math
import csv
import matplotlib.pyplot as plt


@dataclass
class Assumptions:
    issue_age: int = 35
    term_years: int = 20
    policy_count: int = 1000
    face_amount: float = 100000.0
    annual_premium: float = 180.0
    acquisition_expense: float = 120.0
    maintenance_expense: float = 35.0
    discount_rate: float = 0.045
    mortality_multiplier: float = 1.0
    lapse_multiplier: float = 1.0
    year1_lapse: float = 0.08
    renewal_lapse: float = 0.04


def mortality_rate(age: int, multiplier: float = 1.0) -> float:
    return min(0.25, 0.0007 * math.exp(0.085 * (age - 35)) * multiplier)


def project_cashflows(assump: Assumptions):
    rows = []
    inforce = float(assump.policy_count)

    for year in range(1, assump.term_years + 1):
        age = assump.issue_age + year - 1
        qx = mortality_rate(age, assump.mortality_multiplier)
        deaths = inforce * qx
        lapse_rate = (assump.year1_lapse if year == 1 else assump.renewal_lapse) * assump.lapse_multiplier
        lapses = (inforce - deaths) * lapse_rate
        inforce_eoy = inforce - deaths - lapses

        premium_income = inforce * assump.annual_premium
        benefit_outgo = deaths * assump.face_amount
        acquisition = assump.policy_count * assump.acquisition_expense if year == 1 else 0.0
        maintenance = inforce * assump.maintenance_expense
        net_cashflow = premium_income - benefit_outgo - acquisition - maintenance
        discount_factor = 1 / ((1 + assump.discount_rate) ** year)
        pv_net_cf = net_cashflow * discount_factor

        rows.append({
            "year": year,
            "age": age,
            "inforce_boy": inforce,
            "mortality_rate": qx,
            "deaths": deaths,
            "lapse_rate": lapse_rate,
            "lapses": lapses,
            "inforce_eoy": inforce_eoy,
            "premium_income": premium_income,
            "benefit_outgo": benefit_outgo,
            "acquisition_expense": acquisition,
            "maintenance_expense": maintenance,
            "net_cashflow": net_cashflow,
            "discount_factor": discount_factor,
            "pv_net_cf": pv_net_cf,
        })
        inforce = inforce_eoy

    reserve = 0.0
    for row in reversed(rows):
        reserve = max(0.0, -row["net_cashflow"] + reserve / (1 + assump.discount_rate))
        row["reserve_boy"] = reserve

    rows.reverse()
    rows.reverse()  # preserve original order after reversed iteration side effects
    return rows


def summarize(rows):
    pv_premiums = sum(r["premium_income"] * r["discount_factor"] for r in rows)
    pv_benefits = sum(r["benefit_outgo"] * r["discount_factor"] for r in rows)
    pv_expenses = sum((r["acquisition_expense"] + r["maintenance_expense"]) * r["discount_factor"] for r in rows)
    bel = max(0.0, pv_benefits + pv_expenses - pv_premiums)
    return {
        "PV Premiums": pv_premiums,
        "PV Benefits": pv_benefits,
        "PV Expenses": pv_expenses,
        "Best Estimate Liability": bel,
        "First-Year Reserve": rows[0]["reserve_boy"],
        "Ending In-Force": rows[-1]["inforce_eoy"],
        "Cumulative Net Cash Flow": sum(r["net_cashflow"] for r in rows),
        "PV Net Cash Flow": sum(r["pv_net_cf"] for r in rows),
    }


def run_sensitivity(base: Assumptions):
    scenarios = {
        "Base": Assumptions(**base.__dict__),
        "Lower Discount Rate": Assumptions(**{**base.__dict__, "discount_rate": 0.035}),
        "Higher Discount Rate": Assumptions(**{**base.__dict__, "discount_rate": 0.055}),
        "Mortality +10%": Assumptions(**{**base.__dict__, "mortality_multiplier": 1.10}),
        "Mortality -10%": Assumptions(**{**base.__dict__, "mortality_multiplier": 0.90}),
        "Lapse +10%": Assumptions(**{**base.__dict__, "lapse_multiplier": 1.10}),
        "Lapse -10%": Assumptions(**{**base.__dict__, "lapse_multiplier": 0.90}),
    }
    out = []
    for name, assump in scenarios.items():
        rows = project_cashflows(assump)
        s = summarize(rows)
        out.append((name, s["Best Estimate Liability"]))
    return out


def write_csv(path: Path, rows, summary_dict, sensitivity_rows):
    path.mkdir(parents=True, exist_ok=True)

    with open(path / "projection.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    with open(path / "summary.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        for k, v in summary_dict.items():
            writer.writerow([k, v])

    with open(path / "sensitivity.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["scenario", "best_estimate_liability"])
        writer.writerows(sensitivity_rows)


def make_plots(path: Path, rows, sensitivity_rows):
    years = [r["year"] for r in rows]
    reserve = [r["reserve_boy"] for r in rows]
    net_cf = [r["net_cashflow"] for r in rows]

    plt.figure(figsize=(8, 4.5))
    plt.plot(years, reserve)
    plt.title("Reserve by Projection Year")
    plt.xlabel("Year")
    plt.ylabel("Reserve")
    plt.tight_layout()
    plt.savefig(path / "reserve_profile.png", dpi=160)
    plt.close()

    plt.figure(figsize=(8, 4.5))
    plt.plot(years, net_cf)
    plt.title("Net Cash Flow by Projection Year")
    plt.xlabel("Year")
    plt.ylabel("Net Cash Flow")
    plt.tight_layout()
    plt.savefig(path / "net_cashflow_profile.png", dpi=160)
    plt.close()

    plt.figure(figsize=(8, 4.5))
    labels = [name for name, _ in sensitivity_rows]
    values = [val for _, val in sensitivity_rows]
    plt.bar(labels, values)
    plt.xticks(rotation=30, ha="right")
    plt.title("BEL Sensitivity by Scenario")
    plt.ylabel("Best Estimate Liability")
    plt.tight_layout()
    plt.savefig(path / "bel_sensitivity.png", dpi=160)
    plt.close()


def main():
    out_dir = Path("outputs")
    assump = Assumptions()
    rows = project_cashflows(assump)
    summary_dict = summarize(rows)
    sensitivity_rows = run_sensitivity(assump)

    write_csv(out_dir, rows, summary_dict, sensitivity_rows)
    make_plots(out_dir, rows, sensitivity_rows)

    print("Summary metrics")
    for k, v in summary_dict.items():
        print(f"- {k}: {v:,.2f}" if isinstance(v, float) else f"- {k}: {v}")
    print(f"\nCreated outputs in: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
