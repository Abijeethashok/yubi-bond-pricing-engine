"""Simple constant-elasticity demand curve for quote sensitivity analysis."""

from __future__ import annotations

from math import isfinite


def quantity_demanded(price: float, reference_price: float, reference_quantity: float, elasticity: float) -> float:
    """Q(P)=Q0*(P/P0)^(-e), where e is positive price elasticity."""
    values = (price, reference_price, reference_quantity, elasticity)
    if not all(isfinite(v) for v in values):
        raise ValueError("demand inputs must be finite")
    if price <= 0 or reference_price <= 0 or reference_quantity < 0 or elasticity < 0:
        raise ValueError("prices must be positive; quantity and elasticity must be non-negative")
    return reference_quantity * (price / reference_price) ** (-elasticity)
