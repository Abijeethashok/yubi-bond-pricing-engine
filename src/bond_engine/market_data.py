"""Market zero-curve inputs and curve-based bond valuation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import exp, isfinite

from .conventions import year_fraction
from .models import Bond
from .schedule import accrued_interest, cash_flows


@dataclass(frozen=True)
class ZeroCurve:
    """Continuously compounded zero rates keyed by year tenor from settlement."""

    nodes: tuple[tuple[float, float], ...]

    def __post_init__(self) -> None:
        if not self.nodes:
            raise ValueError("zero curve requires at least one tenor/rate node")
        previous = 0.0
        for tenor, rate in self.nodes:
            if not isfinite(tenor) or tenor <= previous:
                raise ValueError("curve tenors must be finite, positive, and strictly increasing")
            if not isfinite(rate):
                raise ValueError("curve zero rates must be finite")
            previous = tenor

    def zero_rate(self, tenor: float) -> float:
        if not isfinite(tenor) or tenor < 0:
            raise ValueError("tenor must be finite and non-negative")
        if tenor <= self.nodes[0][0]:
            return self.nodes[0][1]
        for (left_t, left_r), (right_t, right_r) in zip(self.nodes, self.nodes[1:]):
            if tenor <= right_t:
                weight = (tenor - left_t) / (right_t - left_t)
                return left_r + weight * (right_r - left_r)
        return self.nodes[-1][1]

    def discount_factor(self, tenor: float) -> float:
        return exp(-self.zero_rate(tenor) * tenor)


def dirty_price_from_curve(bond: Bond, settlement: date, curve: ZeroCurve) -> float:
    """Discount each future cash flow using the interpolated spot zero rate."""
    if settlement < bond.issue_date or settlement >= bond.maturity_date:
        raise ValueError("settlement must be on or after issue and strictly before maturity")
    total = 0.0
    for flow in cash_flows(bond):
        if flow.payment_date <= settlement:
            continue
        tenor = year_fraction(settlement, flow.payment_date, bond.day_count)
        total += flow.amount * curve.discount_factor(tenor)
    return total


def clean_price_from_curve(bond: Bond, settlement: date, curve: ZeroCurve) -> float:
    return dirty_price_from_curve(bond, settlement, curve) - accrued_interest(bond, settlement)
