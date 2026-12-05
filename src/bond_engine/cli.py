"""Command line interface for the sample bond valuation."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from .conventions import DayCount
from .demand import quantity_demanded
from .models import Bond
from .market_data import ZeroCurve, clean_price_from_curve, dirty_price_from_curve
from .pricing import clean_price, dirty_price, risk_measures, yield_to_maturity
from .schedule import accrued_interest, cash_flows


def value_record(record: dict) -> dict:
    bond = Bond(
        issue_date=date.fromisoformat(record["issue_date"]),
        maturity_date=date.fromisoformat(record["maturity_date"]),
        coupon_rate=float(record["coupon_rate"]),
        frequency=int(record["frequency"]),
        face_value=float(record.get("face_value", 100.0)),
        day_count=DayCount(record.get("day_count", "ACT/ACT-ISDA")),
        business_day_adjustment=record.get("business_day_adjustment", "none"),
        end_of_month=bool(record.get("end_of_month", False)),
        holidays=tuple(date.fromisoformat(d) for d in record.get("holidays", [])),
    )
    settlement = date.fromisoformat(record["settlement_date"])
    rate = float(record["yield_rate"])
    macaulay, modified, convexity = risk_measures(bond, settlement, rate)
    price = dirty_price(bond, settlement, rate)
    result = {
        "bond_id": record.get("bond_id", "sample"),
        "settlement_date": settlement.isoformat(),
        "cash_flows": [
            {"accrual_start": f.accrual_start.isoformat(), "payment_date": f.payment_date.isoformat(), "amount": round(f.amount, 10)}
            for f in cash_flows(bond) if f.payment_date > settlement
        ],
        "accrued_interest": accrued_interest(bond, settlement),
        "clean_price": clean_price(bond, settlement, rate),
        "dirty_price": price,
        "yield_to_maturity": yield_to_maturity(bond, settlement, price),
        "macaulay_duration_years": macaulay,
        "modified_duration_years": modified,
        "convexity_years_squared": convexity,
        "currency": record.get("currency", "USD"),
        "price_per": "face_value_units",
    }
    if all(key in record for key in ("demand_reference_price", "demand_reference_quantity", "price_elasticity")):
        result["estimated_demand_quantity"] = quantity_demanded(
            result["clean_price"],
            float(record["demand_reference_price"]),
            float(record["demand_reference_quantity"]),
            float(record["price_elasticity"]),
        )
    if "market_curve" in record:
        curve = ZeroCurve(tuple(
            (float(node["tenor_years"]), float(node["zero_rate"]))
            for node in record["market_curve"]
        ))
        curve_dirty = dirty_price_from_curve(bond, settlement, curve)
        result["market_curve_dirty_price"] = curve_dirty
        result["market_curve_clean_price"] = clean_price_from_curve(bond, settlement, curve)
        result["market_curve_zero_rate_compounding"] = "continuous"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Price fixed-rate bullet bonds from a JSON input file")
    parser.add_argument("input", nargs="?", default="examples/sample_bonds.json", help="JSON file containing a bond array")
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    records = data if isinstance(data, list) else data["bonds"]
    print(json.dumps([value_record(r) for r in records], indent=2))


if __name__ == "__main__":
    main()
