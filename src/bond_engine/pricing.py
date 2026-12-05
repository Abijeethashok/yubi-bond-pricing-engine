"""Deterministic price, yield, and risk calculations."""

from __future__ import annotations

from datetime import date
from math import isfinite

from .conventions import year_fraction
from .models import Bond
from .schedule import accrued_interest, cash_flows


def dirty_price(bond: Bond, settlement: date, yield_rate: float) -> float:
    if settlement < bond.issue_date or settlement >= bond.maturity_date:
        raise ValueError("settlement must be on or after issue and before maturity")
    if not isfinite(yield_rate) or yield_rate <= -bond.frequency:
        raise ValueError("yield must be finite and greater than -frequency for periodic compounding")
    result = 0.0
    for flow in cash_flows(bond):
        if flow.payment_date <= settlement:
            continue
        t = year_fraction(settlement, flow.payment_date, bond.day_count)
        result += flow.amount / (1.0 + yield_rate / bond.frequency) ** (t * bond.frequency)
    return result


def clean_price(bond: Bond, settlement: date, yield_rate: float) -> float:
    return dirty_price(bond, settlement, yield_rate) - accrued_interest(bond, settlement)


def yield_to_maturity(bond: Bond, settlement: date, target_dirty_price: float, *, tolerance: float = 1e-12) -> float:
    if not isfinite(target_dirty_price) or target_dirty_price <= 0:
        raise ValueError("target_dirty_price must be finite and positive")

    def price_error(rate: float) -> float:
        try:
            return dirty_price(bond, settlement, rate) - target_dirty_price
        except (OverflowError, ZeroDivisionError):
            # Near the periodic-compounding boundary the present value tends to +infinity.
            return float("inf")

    lower = -bond.frequency + 1e-10
    upper = 1.0
    f_lower = price_error(lower)
    f_upper = price_error(upper)
    while f_upper > 0 and upper < 1_000_000:
        upper = upper * 2 + 0.01
        f_upper = price_error(upper)
    if f_lower < 0 or f_upper > 0:
        raise ValueError("price is outside the yield solver's supported range")
    for _ in range(256):
        mid = (lower + upper) / 2
        f_mid = price_error(mid)
        if abs(f_mid) <= tolerance or upper - lower <= tolerance:
            return mid
        if f_mid > 0:
            lower = mid
        else:
            upper = mid
    return (lower + upper) / 2


def risk_measures(bond: Bond, settlement: date, yield_rate: float) -> tuple[float, float, float]:
    """Return dirty-price Macaulay duration, modified duration, and convexity."""
    price = dirty_price(bond, settlement, yield_rate)
    weighted_time = 0.0
    convexity_numerator = 0.0
    base = 1.0 + yield_rate / bond.frequency
    for flow in cash_flows(bond):
        if flow.payment_date <= settlement:
            continue
        t = year_fraction(settlement, flow.payment_date, bond.day_count)
        pv = flow.amount / base ** (t * bond.frequency)
        weighted_time += t * pv
        convexity_numerator += pv * t * (t + 1.0 / bond.frequency) / (base * base)
    macaulay = weighted_time / price
    modified = macaulay / base
    convexity = convexity_numerator / price
    return macaulay, modified, convexity
