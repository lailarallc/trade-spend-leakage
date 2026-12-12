# trade-spend-leakage — Current Work Plan

The current arc of work. Updated when the arc changes, not every
session. For session-by-session state, see HANDOFF.md.

---

## Goal

Complete Phase 1 (scoping and planning) so the project is ready to build.

## Why this arc, why now

Project just initialized. No stack, no spec, no plan. Phase 1 gates the build — nothing gets built until /clarify, /office-hours, /plan-ceo-review, and /plan-eng-review are done.

## Business question this arc answers

What exactly are we building, for whom, and how — so the build phase has no ambiguity about scope or deliverables.

## Goal — 2026-05-31 (confirmed via /clarify)

A portfolio piece demonstrating trade spend domain expertise to CFO/CEO buyers. Two linked deliverables:

1. **Interactive dashboard** — hosted at a public URL (Fly.io or Vercel), fully self-serve, covering all 5 analytical moves: net revenue ranking, trade spend efficiency, leakage detection (4 sub-types), promotional ROI, accrual reconciliation. Backed by read-only Cinderhaven Postgres on Fly.io.
2. **Excel workbook** — downloadable from the dashboard. CFO can click a finding on screen, then trace it to specific rows in the workbook. Credibility artifact ("this is the depth of what you'd get"), not a self-serve tool.

**What done looks like:** Live URL a client opens independently, all 5 moves functional, Excel downloadable and traceable to dashboard numbers.

**Out of scope:** Modifying Cinderhaven SSOT, self-serve client data input, ongoing TPM tooling.

**Constraints:** Read-only Postgres on Fly.io. No Streamlit. No Netlify. Stack decided during /ce:brainstorm to serve the deliverable.

---

## Tasks

- [x] Run /clarify to reach 95% confidence on scope and requirements
- [x] Run /office-hours to stress-test the idea and approach
- [x] Run /plan-ceo-review for the product gate
- [x] Run /plan-eng-review for the architecture gate
- [x] Determine and record the stack (Dash + Fly.io + SQLite snapshot)
- [x] Define the Cinderhaven synthetic data schema (verified via trade-spend-data-diagnostic codebase)
- [x] Update PLAN.md with Phase 2 (build) arc

## Out of scope for this arc

- Any actual code
- Data generation / synthetic dataset creation
- Visualization implementation
- Excel workbook generation

## Definition of done for this arc

- [x] /clarify complete — business question, deliverables, success criteria all written down
- [x] Stack chosen and recorded in DECISIONS.md
- [x] Cinderhaven synthetic data schema defined
- [x] All four Heavy-tier gate commands run
- [x] Phase 2 arc defined in PLAN.md

---

## Phase 2 — Build (complete)

See `docs/plans/2026-05-31-001-feat-trade-spend-leakage-dashboard-plan.md` for full implementation plan.

### Goal

Ship the Dash dashboard and linked Excel workbook across 8 implementation units, built in sales-impact order.

### Tasks

- [x] U1 — Project setup: `cinderhaven-data` submodule, `pipeline/db.py`, `app/app.py` skeleton
- [x] U1.5 — Switch `pipeline/db.py` `source_conn()` from SQLite to Postgres (`DATABASE_URL` via psycopg2) — required before any move pipeline logic is written
- [x] U2 — Move 1: Net Revenue Ranking bump chart + app shell (first shippable milestone)
- [x] U3 — Move 3: Leakage Detection ledger + AG Grid expand (second shippable milestone)
- [x] U4 — Move 2: Trade Spend Efficiency dual-measure chart
- [x] U5 — Move 4: Promotional ROI scatter chart + rolling-median baseline
- [x] U6 — Move 5: Accrual Reconciliation bar chart
- [x] U7 — Excel workbook generation + download button
- [x] U8 — Fly.io deployment

### Definition of done for Phase 2

- [x] Dashboard accessible at a public Fly.io URL without login — https://trade-spend.lailarallc.com/
- [x] All 5 analytical moves functional
- [x] "Download workbook" produces a valid xlsx with 6 sheets
- [x] Workbook numbers match dashboard numbers

---

## Improvement pass 2026-12-11 (current arc)

### Goal

Improvement pass: retire stale project docs, clear the Move 5 pandas warning, and put the open figure questions in front of the owner.

### Why this arc, why now

Scheduled /improve run on 2026-12-11; review was overdue since 2026-10-21. No interview (batch run). Owner concerns taken from the 2026-09-23 audit: stale CLAUDE.md/PLAN.md, Move 5 accrual comparison, Move 2/Move 3 matching rules. The audit's gitleaks-hook concern was already fixed (`d74ef6f`, `scripts/git-hooks/pre-commit`).

### Tasks

- [x] Type Move 5's empty deductions frame so `actual` stays float (no pandas FutureWarning); test locks it
- [x] Replace CLAUDE.md's stale "PENDING CHANGE" SQLite-to-Postgres note and the wrong results.db/submodule bullets
- [x] Log Move 2 / Move 3 / Move 5 figure questions and the README headline claim under Needs you (HANDOFF)
- [x] 2026-12-12 (owner-approved brief, NEEDS-YOU #5-#8): Move 2 counts only each promotion's own SKU rows (reworked 2026-12-12 after the all-SKU sum was rejected; owner ruling on the new figures pending); Move 3 SKU match + double_funded precedence; Move 5 actual = trade deductions; README "#1 account" sentence cut
- [ ] Re-run Moves 2, 3, 5 against cinderhaven-db, update the results.db golden, then merge (blocks merge)

### Out of scope

- ~~Any change that moves a published figure (Move 2 promo-period revenue, Move 3 overlap and attribution, Move 5 accrual definition): owner-class, and verifying needs a live pipeline run.~~ Brought in 2026-12-12 by owner approval (NEEDS-YOU fix brief).
- ~~README headline-finding sentence: company story, owner-class.~~ Brought in 2026-12-12, same approval.
- Adding `python-dotenv` to requirements.txt (dependency change).
- A gitleaks allowlist for placeholder DSNs (all 10 findings are placeholders).

### Definition of done

- `pytest tests` runs with no FutureWarning and the new test fails on the old code (verified).
- CLAUDE.md data-architecture bullets match `pipeline/db.py`, `.gitignore` and the absent `.gitmodules`.
- CI commands (drift gate, golden, client-mode) green before and after.

---

## Arc history

### 2026-05-31 — Phase 1: Planning complete
- Outcome: All Heavy-tier gates run, requirements doc and implementation plan written
- Tag: v0.1-foundation

### 2026-05-31 — Project initialized
- Outcome: Repo created, scaffolding complete, state files in place
- Tag: v0.1-foundation

---

## Improvement history

<!-- Entries are added by /improve — don't delete this section -->

### 2026-05-31 — Improvement pass
- **Trigger:** User-initiated, post-ship pre-client cleanup
- **What was reviewed:** README, app/app.py, app/db.py, project root, src/ directory, error handling
- **What was fixed:**
  - README: added live URL, "Deployed state" context, and data refresh pattern (fly proxy → pipeline → fly deploy)
  - `app/db.py`: removed stale "75 rows" docstring from `get_promo_roi()`; narrowed all bare `except Exception:` to `except sqlite3.OperationalError:` for consistent, non-swallowing error handling; added same guard to `get_net_revenue()`
  - `app/app.py`: removed dead try/except ImportError fallback that could never trigger
  - Moved `portfolio_project_brief_trade_spend_leakage.md` from root to `docs/`
  - Removed empty `src/CLAUDE.md` (src/ had no source code — conventions doc was misleading)
- **Deferred:** None
- **Next review:** 2026-07-01 (stable project, ~30-day cadence)

### 2026-06-01 — Improvement pass
- **Trigger:** User-initiated, second pass after v1.0-client-ready tag. Included security + data-analysis deep reviews.
- **What was reviewed:** Security audit (all Python + Dockerfile), code review (diff clean), data analysis correctness review (all 5 pipeline moves + charts + footnotes)
- **What was fixed:**
  - **Critical** — `pipeline/move3_leakage.py`: added `_SLUG_MAP_CTE` to `_DOUBLE_DIP_SQL`, `_GHOST_PROMO_SQL`, `_RATE_DISCREPANCY_SQL`. The `RET-*` vs lowercase-slug `retailer_id` mismatch was causing double-dip and rate-discrepancy queries to return 0 rows, and ghost-promo to flag all billbacks. Leakage numbers were materially wrong. Reran pipeline → redeployed. New numbers: 1,521 instances / $144,320 (was 2,512 / $235,760 due to inflation).
  - **Important** — `app/layout.py`: Move 5 accrual footnote updated to explicitly state "actual" includes all deduction types (operational + trade), not a pure trade-spend comparison.
  - **Important** — `app/app.py`: `debug=True` gated on `DASH_DEBUG` env var (defaults `False`).
  - **Nice to have** — `incremental_margin` duplicate column removed from pipeline, db reader, workbook tab, and tests. Column was identical to `incremental_revenue` but implied net-of-cost margin.
  - **Nice to have** — `pipeline/move2_efficiency.py`: `warnings.warn` added for unmapped `promotions.retailer_id` slugs.
- **Deferred:** Move 5 `actual` could be further filtered to trade-only deduction types for a cleaner comparison — deferred; footnote clarification is sufficient for the portfolio piece.
- **Next review:** 2026-07-01

### 2026-09-23 — Audit (health check only)
- **Findings:** 0 critical, 7 important, 5 nice-to-have
- **Top concerns:** The gitleaks pre-commit hook never runs because core.hooksPath points at scripts/git-hooks (pre-push only), so secret scanning is silently off. Move 5 accrual compares rate-card accrual (~$3.2M) to all deductions (~$0.4M), so the +$2.6M variance is a definitional artifact, and Move 2/Move 3 matching rules (promo cost summed across duplicate promo rows; billbacks matched to off-invoice promos by retailer only, no SKU) may inflate figures. PLAN.md/CLAUDE.md are stale (Phase 1 goal, pending SQLite-to-Postgres note) and the local checkout sits on a merged feature branch behind origin.
- **Action taken:** Audit only — no fixes this session
- **Next review:** 2026-10-21

### 2026-12-11 — Improvement pass
- **Trigger:** Scheduled review (overdue since 2026-10-21), batch run with no owner interview
- **What was reviewed:** Workflow files, pipeline Moves 1-5, app and workbook readers, tests and CI filters, git history secrets (gitleaks), hooks, README; ce-code-review on the diff
- **What was fixed:**
  - `pipeline/move5_accrual.py`: typed empty deductions frame; removes the pandas fillna downcasting FutureWarning (figures unchanged). New test `test_actual_and_variance_are_float_when_no_deductions_exist`.
  - `CLAUDE.md`: stale SQLite-to-Postgres "PENDING CHANGE" banner and wrong results.db/submodule bullets replaced with current state.
- **Deferred:** Move 2 promo-period revenue dedup grain, Move 3 bucket overlap and promo attribution, Move 5 accrual definition, README headline claim (all owner-class; see HANDOFF Needs you). python-dotenv missing from requirements.txt. gitleaks placeholder false positives.
- **Next review:** 2027-01-08 (active: commits in the last 2 weeks)
