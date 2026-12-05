"""Immutable domain models for bonds, cash flows, and valuation results."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import isfinite

from .conventions import DayCount


@dataclass(frozen=True)
class Bond:
    issue_date: date
    maturity_date: date
    coupon_rate: float
    frequency: int
    face_value: float = 100.0
    day_count: DayCount = DayCount.ACT_ACT_ISDA
    business_day_adjustment: str = "none"
    end_of_month: bool = False
    holidays: tuple[date, ...] = ()

    def __post_init__(self) -> None:
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity_date must be after issue_date")
        if isinstance(self.frequency, bool) or self.frequency not in (1, 2, 4, 12):
            raise ValueError("frequency must be one of 1, 2, 4, or 12")
        if not isfinite(self.coupon_rate) or self.coupon_rate < 0:
            raise ValueError("coupon_rate must be finite and non-negative")
        if not isfinite(self.face_value) or self.face_value <= 0:
            raise ValueError("face_value must be finite and positive")
        if self.business_day_adjustment not in ("none", "following", "modified_following"):
            raise ValueError("business_day_adjustment must be none, following, or modified_following")
        if any(not isinstance(day, date) for day in self.holidays):
            raise ValueError("holidays must contain date objects")


@dataclass(frozen=True)
class CashFlow:
    accrual_start: date
    payment_date: date
    amount: float
    year_fraction: float


@dataclass(frozen=True)
class Valuation:
    settlement_date: date
    clean_price: float
    dirty_price: float
    accrued_interest: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    yield_to_maturity: float
