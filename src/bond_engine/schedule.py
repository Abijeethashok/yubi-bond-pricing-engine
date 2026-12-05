"""Coupon schedule generation and cash-flow construction."""

from __future__ import annotations

from datetime import date, timedelta

from .conventions import DayCount, add_months, year_fraction
from .models import Bond, CashFlow


def coupon_dates(bond: Bond) -> list[date]:
    """Generate unadjusted coupon dates by stepping backward from maturity."""
    step = 12 // bond.frequency
    dates: list[date] = []
    cursor = bond.maturity_date
    while cursor > bond.issue_date:
        dates.append(cursor)
        previous = add_months(cursor, -step, preserve_eom=bond.end_of_month)
        cursor = previous
    dates.reverse()
    return dates


def _adjust_payment_date(d: date, adjustment: str, holidays: frozenset[date]) -> date:
    if adjustment == "none":
        return d

    def is_business_day(candidate: date) -> bool:
        return candidate.weekday() < 5 and candidate not in holidays

    if is_business_day(d):
        return d
    candidate = d
    while not is_business_day(candidate):
        candidate += timedelta(days=1)
    if adjustment == "modified_following" and candidate.month != d.month:
        candidate = d
        while not is_business_day(candidate):
            candidate -= timedelta(days=1)
    return candidate


def cash_flows(bond: Bond) -> list[CashFlow]:
    dates = coupon_dates(bond)
    flows: list[CashFlow] = []
    start = bond.issue_date
    holidays = frozenset(bond.holidays)
    for unadjusted_payment in dates:
        accrual = year_fraction(start, unadjusted_payment, bond.day_count)
        amount = bond.face_value * bond.coupon_rate * accrual
        if unadjusted_payment == bond.maturity_date:
            amount += bond.face_value
        flows.append(CashFlow(
            start,
            _adjust_payment_date(unadjusted_payment, bond.business_day_adjustment, holidays),
            amount,
            accrual,
        ))
        start = unadjusted_payment
    return flows


def accrued_interest(bond: Bond, settlement: date) -> float:
    if settlement < bond.issue_date or settlement >= bond.maturity_date:
        if settlement == bond.maturity_date:
            return 0.0
        raise ValueError("settlement must be on or after issue and before maturity")
    dates = coupon_dates(bond)
    previous = bond.issue_date
    following = dates[0]
    for candidate in dates:
        if candidate <= settlement:
            previous = candidate
        else:
            following = candidate
            break
    full = year_fraction(previous, following, bond.day_count)
    elapsed = year_fraction(previous, settlement, bond.day_count)
    coupon_for_period = bond.face_value * bond.coupon_rate * full
    return coupon_for_period * elapsed / full


def next_coupon_date(bond: Bond, settlement: date) -> date:
    for d in coupon_dates(bond):
        if d > settlement:
            return d
    return bond.maturity_date
