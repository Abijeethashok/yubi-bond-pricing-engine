# Problem 1 – High-Precision Bond Pricing Engine
Candidate Name: Abijeeth Ashok
Institution & Roll Identifier: VIT | Registration No. 23BAI1452
GitHub Repository Link: https://github.com/Abijeethashok/yubi-bond-pricing-engine
Target Commit Hash: Provided separately to the coordinator with the repository link. A commit cannot contain its own exact SHA because changing the file changes that SHA.

## 1. Problem Definition
Price fixed-rate bullet bonds deterministically from explicit terms and settlement inputs. Return future cash flows, accrued interest, clean/dirty price, yield to maturity and interest-rate risk measures.

## 2. Solution Approach with usecase
The user supplies bond terms and a market yield in JSON. The engine generates the schedule, computes each coupon and principal flow, discounts those flows, and returns valuation fields as JSON. Optional zero-curve nodes value the same flows from market spot rates; optional demand inputs apply a constant-elasticity model to clean price. A CLI and synthetic example make the run repeatable.

## 3. User Interface Design
Command-line JSON input/output; no interactive UI is needed for this calculation tool.

## 4. System Architecture & Technical Approach
The standard-library Python code separates conventions, schedules, pricing, market data, demand sensitivity, and CLI. Coupon frequencies are 1, 2, 4, or 12. The schedule steps backward from maturity; coupon amount equals face value × annual coupon rate × period year fraction. Yield-based dirty price discounts future flows by `(1 + y/m)^(m*t)`, with nominal annual yield `y`, frequency `m`, and settlement-to-payment year fraction `t`. Optional caller-supplied zero curves use linearly interpolated continuously compounded spot rates, with flat extrapolation. Clean price equals dirty price less accrued interest. Yield is solved with bracketed bisection. Duration and convexity are computed from discounted cash flows. Day counts are ACT/ACT-ISDA, ACT/360, ACT/365F, and 30/360-US; payment adjustment uses weekends and explicit holiday dates.

## 5. Invariants, Concurrency & Edge Conditions
Inputs reject invalid dates, unsupported frequencies, non-positive face values, malformed zero curves, and yields at or below `-m`. Future cash flows alone contribute to price; maturity includes principal and its coupon; clean + accrued equals dirty. The 15 unittest cases passed on Python 3.13.3 (Windows 11) in 0.236 seconds. They cover multiple day counts and frequencies, schedule ordering, holiday adjustment, curve interpolation, pricing monotonicity, positive and negative yield round trips, risk signs, demand direction, and invalid inputs.

## 6. Empirical Benchmarks & Performance Metrics
On Windows 11 (10.0.26200), Python 3.13.3, the included 5-year semiannual synthetic bond measured 20,000 single-process `dirty_price` calls: mean 52,425 ns, p50 44,100 ns, p95 70,700 ns, and p99 98,300 ns. The harness does not exclude warm-up; this is one local microbenchmark run, not a production throughput claim. Runtime has no third-party dependencies.

## 7. Trade-Off Analysis & Scalability Limits
The scalar, standard-library implementation favors auditability and reproducibility over vectorized portfolio throughput. At higher volume, batch cash-flow generation, reuse schedules, and profile before adding vectorized or compiled kernels. Live curve ingestion/calibration, official holiday feeds, ex-coupon rules, irregular stubs beyond the generated first stub, floating coupons, amortization, and embedded options are outside scope.

## 8. AI Assistance Audit Log
OpenAI Codex (GPT-6) assisted with implementation and documentation. During implementation, an AI-generated backward-schedule draft duplicated the maturity date and omitted the first coupon cash flow. Code review identified the boundary error; schedule construction was corrected and a regression invariant was added. The test suite is included in `tests/test_engine.py`.
