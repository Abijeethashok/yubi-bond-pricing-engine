# High-Precision Bond Pricing Engine

Problem 1 submission scaffold for the VIT x Yubi Engineering Campus Challenge. The engine is deterministic and uses only the Python standard library at runtime.

## What it prices

- Fixed-rate, bullet bonds with annual, semiannual, quarterly, or monthly coupons.
- Coupon schedules generated backward from maturity, including a first stub when issue date does not align with the regular schedule.
- Day counts: ACT/ACT-ISDA, ACT/360, ACT/365F, and 30/360-US.
- Accrued interest, clean and dirty price, yield to maturity, Macaulay and modified duration, and convexity.
- Optional market zero curve supplied as tenor/rate nodes. Spot rates are linearly interpolated and flat-extrapolated, with continuous compounding for curve valuation.
- A constant-elasticity demand function for quote sensitivity. This is a modeling aid, not a market calibration.
- Following and modified-following business-day adjustments using weekends and an optional explicit holiday-date list. No built-in exchange or country holiday calendar is included.

All rates are decimal annual rates (for example, `0.045` means 4.5%). Prices are expressed per `face_value` units. The yield input uses nominal annual yield compounded at the coupon frequency. Discount time uses the selected bond day-count convention. Sample data is synthetic and is not current market data.

## Run end to end

On Windows, run this single command from the project directory (Docker is not required):

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

The script sets the source path and runs the bundled synthetic example with Python's standard library. No package installation is needed.

For a container run, when Docker is installed, use this single command in PowerShell:

```powershell
docker run --rm (docker build -q -t yubi-bond-engine .)
```

The container uses Python 3.12.8 and pins the build backend. It prints JSON with future cash flows, accrued interest, clean and dirty price, solved yield, and risk measures.

For local development, you can install the project and invoke the CLI:

```powershell
python -m pip install -e .
bond-engine examples/sample_bonds.json
```

The test and benchmark scripts locate the local `src` package themselves, so no package installation or `PYTHONPATH` setting is needed for these commands. Run the invariant and edge-case suite with:

```powershell
python -m unittest discover -s tests -v
```

To collect a local microbenchmark (rather than quote unmeasured performance), run:

```powershell
python benchmarks/benchmark_engine.py
```

Record the emitted Python version, platform, iteration count, and latency percentiles in `SUBMISSION.md` after running it on the submission environment.

## Input

Pass a JSON file containing `{"bonds": [...]}`. Each bond has `issue_date`, `maturity_date`, `settlement_date`, `coupon_rate`, `yield_rate`, and `frequency`. Optional fields include `face_value`, `day_count`, `business_day_adjustment`, `end_of_month`, `holidays`, `currency`, and `bond_id`. An optional `market_curve` is an ordered array of `{ "tenor_years": number, "zero_rate": decimal_rate }` nodes. Provide all of `demand_reference_price`, `demand_reference_quantity`, and `price_elasticity` to include an estimated demand quantity based on clean price. Dates use ISO `YYYY-MM-DD` form. See `examples/sample_bonds.json`.

## Conventions and limits

- Settlement must be on/after issue and strictly before maturity.
- Coupon cash flows use face value times coupon rate times the day-count fraction for that accrual period; principal is repaid with the final coupon.
- Accrued interest is prorated within the coupon period using the selected day-count fraction.
- Non-business-day payment adjustment recognizes weekends and user-supplied holiday dates; production use needs an authoritative market calendar and governing convention.
- Market curves are supplied by the caller; the project does not fetch, clean, or calibrate live market data. Curve assumptions are linear zero-rate interpolation and flat zero-rate extrapolation.
- No floating-rate coupons, amortizing principal, calls/puts, taxes, settlement lag, ex-coupon periods, or issuer curves are modeled.
- 30/360-US applies 31st-day and February-end adjustments. Confirm the governing contract definition before using it for a specific security.
- The demand curve uses `Q(P)=Q0*(P/P0)^(-e)` for positive elasticity `e`; it is intentionally separate from bond valuation and has no fitted market parameters.

## Architecture

`conventions.py` contains calendar and day-count calculations; `schedule.py` builds coupon dates and cash flows; `pricing.py` computes yield-based price, yield and risk; `market_data.py` interpolates zero curves and values cash flows against them; `demand.py` models price-sensitive quantity; `cli.py` validates the input through typed domain objects and emits JSON. Domain logic is kept separate from I/O so it can be embedded in a service or benchmark harness.

## Reproducibility and defense

Runtime dependencies: none beyond Python 3.11+. The Docker image pins Python 3.12.8; the build backend is pinned in `pyproject.toml`. The sample bond is illustrative. Explain the supported conventions and limitations above during the defense, and do not describe synthetic output as a production-market benchmark.
