# trade-spend-leakage — Handoff Log

Session-by-session state. Updated by /log mid-session and /wrap at
session end.

---

## 2026-12-12 (NEEDS-YOU fix brief): Moves 2/3/5 fixed, README claim cut, figures not re-run

- 2026-12-12 #5 REWORKED: `62982ed` summed every SKU per store-week (Walmart 6.8 -> 87; owner rejected). Move 2 now counts only each promotion's own SKU rows; on the 2026-12-02 backup Walmart is 2.38, Regional Group 0.65. ACCEPTED by owner 2026-12-12 with all promos counted; `data/results.db` Move 2 table and golden updated. Not published.
- 2026-12-12 Move 2 copy flags -- APPLIED same day with the owner's exact text (items 1-5; workbook header "Lift Measurable" -> "Ratio Available", results.db column unchanged). Original flags: (owner asked: flag, don't rewrite; the measure is total promoted-product sales, not lift). No README or page sentence quotes the old numbers; the page reads them from results.db. Sentences to pass on:
  1. `app/layout.py` section intro: "The right panel shows revenue generated per promotional dollar invested during promotional periods." -- "generated" and "invested" imply the promo caused the revenue.
  2. `app/layout.py` footnote: "Revenue per promo dollar: total scan revenue across all stores during promotional periods ÷ total promo cost." -- describes the old method; it is now the promoted product's sales at that retailer's stores in its promo weeks.
  3. `app/charts.py` right-panel title "Revenue per Promo Dollar Invested" -- "Invested" implies a return.
  4. `workbook/tab_efficiency.py` B2: "...and revenue generated per promotional dollar." -- "generated" implies lift.
  5. `workbook/tab_efficiency.py` note: "Revenue per promo dollar: total scan revenue during promotional periods ÷ total promo cost." -- old method; and the column header "Lift Measurable" says lift.
  Also check: `app/layout.py` intro opener "Not all trade spend is equally productive." frames the right panel as productivity. Planning docs (`docs/brainstorms` R13, `docs/portfolio_project_brief_...md` line 72) say "incremental lift per trade spend dollar"; not shown on the page.
- 2026-12-12 #6 DONE: Move 3 matches billbacks on SKU via order lines; double_funded takes precedence over rate_discrepancy (`aed4d63`, DECISIONS 2026-12-12).
- 2026-12-12 #7 DONE: Move 5 actual is trade deductions only (promo_billback, slotting); off-invoice residual disclosed in footnotes (`4091249`).
- 2026-12-12 #7 REWORKED (owner ruling pending): Move 5 actual adds the remittance trade allowance. Backup copy: gap +$1,420,705 (was +$3,074,404; live +$2,786,263). The remaining gap is entirely retail vs wholesale base (DECISIONS 2026-12-12 Move 5 rework). `data/results.db` not regenerated. Copy flags (not rewritten): `app/layout.py` Move 5 footnote ("Actual: trade deductions (promo billbacks, slotting)…" and "Off-invoice allowances … no counterpart in actual"); `workbook/tab_accrual.py` B2 ("versus actual trade deductions", "(under-billed)", "over-billed") and the note ("Actual: trade deductions…", "Off-invoice allowances … appear in accrued only").
- 2026-12-12 Move 5 WITHDRAWN (owner, Option A): page section, workbook tab, Summary block and README line 21 print the owner's withdrawal wording only; no chart, table or figure. Pipeline and `results.db` unchanged. Supersedes the #7 copy flags above (that copy is gone). Open before merge: the chat's question whether Moves 2 and 3 have the same weakness (generator read in chat-review/FOR-CHAT.md); Move 1 "revenue" wording flagged, not rewritten.
- 2026-12-12 CHECKS NOT FINDINGS (owner): owner headline + "About this data" note on page and workbook Summary; Move 4 withdrawn (notice only); Move 2 footnote drops the Move 4 pointer; README line 20. Pipeline and `results.db` unchanged. Branch still not to merge until the chat reviews this and the post fixes are planned (chat-review/POSTS.md).
- 2026-12-12 #8 DONE: README "#1 account is often one of its worst" sentence cut (`65c8f5b`).
- 2026-12-12 ce-code-review (report-only, base origin/main): fixed SKU-match copy (order-level, not same SKU), unclassified-billback disclosure + test, deterministic promo_id tie-break, DECISIONS/PLAN supersede marks, README duckdb note (`e3beeaf` + docs commit). Deferred for owner: rate_discrepancy dollars use whole billback not overage; Move 2 all-SKU revenue makes revenue-per-promo-$ a store-level ratio; ghost rule SKU-level or new bucket; Move 5 B2 subtitle could carry the off-invoice caveat.
- 2026-12-12 Figures not re-run: no non-production copy of the current data (archived SQLite snapshot predates the re-export). results.db unchanged. **Next:** re-run Moves 2, 3, 5 against cinderhaven-db, update the results.db golden, then merge. Check on the re-run: count promo_billback rows with NULL order_id, and confirm double_funded / rate_discrepancy are still > 0.

---

## 2026-12-11 (/improve batch): stale docs, Move 5 warning, figure questions logged

**Started from:** /improve overdue since 2026-10-21 (last entry 2026-09-23 audit). Batch run, no owner interview.

**Did:** Branch `claude/improve-2026-12-11`, worktree `C:/Users/mssha/projects/published/trade-spend-leakage-improve-2026-12-11`, from origin/main `224c1e3`. (1) Move 5 typed empty deductions frame: no pandas FutureWarning, figures unchanged, new test `test_actual_and_variance_are_float_when_no_deductions_exist`. (2) CLAUDE.md data-architecture bullets brought up to date. (3) ce-code-review run; one P3 spacing fix applied. The 2026-09-23 gitleaks-hook concern was already fixed by `d74ef6f`.

**State:** Local commits only; not pushed or merged. CI commands green: drift gate clean, golden 4 passed, client-mode 7 passed; full suite 66 passed / 34 skipped (was 65 / 34). gitleaks: 6 history and 4 tree findings, all placeholder DSNs.

**Needs you:**
1. ~~Move 2 (`pipeline/move2_efficiency.py` `deduped_promo_weeks`): `DISTINCT ON (retailer_id, store_id, week_ending)` keeps one arbitrary SKU row per store-week, but `raw.scan_data` is per SKU. Promo-period revenue and "revenue per promo dollar" are likely understated and non-deterministic. Recommendation: sum `dollars_sold` per (retailer, store, week, sku) over distinct promo weeks, then re-run Move 2. This moves a published figure.~~ Fixed 2026-12-12 (see top entry).
2. Move 3 (`pipeline/move3_leakage.py`): a billback can be counted in both `double_funded` and `rate_discrepancy` (no exclusion), and `DISTINCT ON` orders by `d.amount` (constant per deduction), so the attributed promo is arbitrary. Billbacks still match by retailer and date window only, no SKU (2026-09-23 audit). Recommendation: make the buckets exclusive and order by promo proximity, then re-run.
3. Move 5: accrual is rate-card trade on scan revenue, actual is all deductions, so the net variance (+$2.79M in the committed results.db: $3.18M accrued vs $0.39M actual) is definitional (2026-09-23 audit, still open). Recommendation: filter actual to trade deduction types, or relabel the section.
4. README "Why it matters" says the analysis shows a brand's #1 account is often one of its worst after trade spend; DECISIONS 2026-06-29 says no rank flips in this data. Recommendation: reword to the gap-compression finding.

**Others' work found (left alone):** local branches `u19-bootstrap`, `client-mode-2026-08`, `claude/busy-liskov-0ae8c8`; worktree `.claude/worktrees/busy-liskov-0ae8c8` (detached `0d6e038`) inside the shared checkout; remote branches `dashes`, `footer-line-add`. The shared checkout is on `main` at `f5be48b`, behind origin/main `224c1e3`.

**Next:** Owner rules on Needs you 1-4. Then merge this branch (docs + a test + a dtype fix; no deploy-visible change, but main auto-deploys to Fly).

---

## 2026-12-07 16:47 (wrap): Prompt B wording and display fixes

**Started from:** Prompt B, job 5: the 12.8% bar label was clipped at 375px.

**Did:** PR #3 (`pb/narrow-375`), merged by the owner. Plotly clipped outside bar text at the panel edge at every width (`cliponaxis` default); set `cliponaxis=False` on both bar traces, and the chart keeps a 760px minimum inside a sideways-scroll wrapper on narrow screens.

**State:** Merged to main. Verified with Playwright at 375 and 1440.

**Next:** Remove worktree `trade-spend-leakage-pb-375` and delete the merged branch.

## 2026-08-12

**Started from:** Delegated task on `client-mode-2026-08`: resolve the dormant defect from `5a96fd6` — `app/layout.py` hardcoded trailing-window footnote labels ("Trailing 52 weeks.", "trailing-12-month") that assert a span independent of the data. Worktree started on a stale ancestor; fast-forwarded to the branch tip first.

**Did:** Derived all three Dash-demo footnote spans from the pipeline output. Move 1 now persists the actual distinct-week count to a new `results_net_revenue_window` table (`pipeline/move1_net_revenue.py`); `app/db.py` `get_net_revenue_window_weeks()` reads it; `app/layout.py` renders the count for Move 1 (@208) and Move 2 (@272), and the accrual month count (`len(results_accrual)`) for Move 5 (@470), omitting the span when unavailable. Fixed line 272 too (identical defect not named in the task). Backfilled the committed `results.db` offline — `week_count=52` verified against `reference/canonical_values.json` + scan_data provenance. Added `tests/test_window_labels.py` (8 tests). Bumped the demo golden SHA deliberately (figures unchanged; rendered text byte-identical for canonical data, so no screenshot move). Base branch advanced mid-session → rebased and reconciled DECISIONS.md (struck through the resolved dormant entry, bidirectional links).

**State:** 54 passed / 34 skipped, drift gate clean, layout builds. Commit `f68af56` on `claude/busy-liskov-0ae8c8`, a clean fast-forward descendant of `client-mode-2026-08`. `main` untouched. Not pushed. Working tree clean.

**Next:** (1) Integrate `f68af56` onto `client-mode-2026-08` from the primary worktree: `git merge --ff-only claude/busy-liskov-0ae8c8`. (2) Tracked sibling — the identical hardcoded-window defect lives in the Excel workbook (`workbook/tab_net_revenue.py` ~77/~145, `tab_efficiency.py` ~133, `tab_accrual.py` ~101/~165, `tab_summary.py` ~293), checked but not fixed; flagged via spawn_task and DECISIONS "Still open". Derive those from data the same way (week count from `results_net_revenue_window`, month count from `len(results_accrual)`).

---

## 2026-07-24

**Started from:** Prior session (2026-06-30) removed bracket annotations from slopegraph and deployed. `/improve` overdue since 2026-07-01.

**Did:**

1. Removed bracket annotations from Section 01 slopegraph (49 lines). Tightened margins (r: 220→180, l: 80→60, x-range [-0.12, 1.22] → [-0.05, 1.08]). Deployed to Fly.io.
2. Added `tests/test_palette_adherence.py` — regression guard scanning chart/layout/constants modules for hex literals not in `lailara_palette`. Fixed 4 existing violations: 3 status-text hexes in `constants.py` now from `LL_STATUS`, button `#ffffff` in `layout.py` now `CARD_TEXT`.

**State:** Dashboard live at https://trade-spend.lailarallc.com/. 18/18 offline tests pass. All committed, pushed, deployed. No open tasks.

**Next:** `/improve` overdue by 23 days — run it next session.

---

## 2026-06-29

**Started from:** Project deployed but serving stale results.db. Prompted to re-run pipeline, fix Section 02 copy bug, and investigate flat slopegraph.

**Did:**

1. **Fixed Section 02 copy bug:** "Orange bars exceed the 17% specialty food average" replaced with "All six retailers fall well below the 17% specialty food average" — no bars are orange because all are 7–13%.

2. **Redefined Move 1 net revenue:** Was gross − structural rate-card trade spend only (7–12%, too compressed to flip ranks). Now: gross − structural trade − operational deductions (damaged, spoilage, late delivery, etc. from retailer_deductions; promo billbacks and slotting excluded to avoid double-counting with rate card). Added `_DEDUCTIONS_SQL` as a second query, merged in Python.

3. **Fixed Kroger rate bug:** `trade_spend_pct_kroger` column existed in sku_costs but was never referenced in the CASE statement — Kroger fell into the ELSE (regional at 7%) instead of its actual 10%. Added Kroger branch to the CASE.

4. **Re-ran full pipeline** (all 5 moves). Numbers: 2,569 leakage instances / $248,314. 123 promo events, 110 measurable. 5 product lines (CHP-AS, CHP-DG, CHP-PS, CHP-SB, CHP-SC). 12 accrual months, +$2.6M net variance.

5. **Slopegraph ranks do NOT flip.** Revenue gaps ($350K–$1.7M between adjacent retailers) are too large for trade cost differences ($20K–$220K) to bridge. Rewrote Section 01 copy: dropped "the lines that cross tell the story" narrative, reframed around gap compression (top 3 gross spread $820K compresses to $586K net, 29% absorption).

**State:** Deployed and live at https://trade-spend.lailarallc.com/. 17/17 offline tests pass. All committed and pushed.

**Move 1 key figures (new definition):**
| Retailer | Gross | Trade Cost | Net | Eff Rate |
|----------|-------|-----------|-----|----------|
| National mass retailer | $7,480,454 | $958,702 | $6,521,752 | 12.8% |
| Club retailer | $7,021,732 | $738,596 | $6,283,136 | 10.5% |
| Conventional grocer | $6,660,048 | $723,912 | $5,936,136 | 10.9% |
| Natural grocer | $5,644,049 | $504,758 | $5,139,291 | 8.9% |
| Regional natural grocer | $3,900,857 | $396,528 | $3,504,329 | 10.2% |
| Regional | $1,765,601 | $154,433 | $1,611,168 | 8.7% |

**Next:** No active tasks. Leakage/promo numbers unchanged ($248,314 / 2,569 / 123 promos). README figures still accurate. Next `/improve` due 2026-07-01.

---

## 2026-06-01

**Started from:** Project complete and client-ready. One open task: fix the compound doc that described the slug_map CTE as the fix when it was actually the bug.

**Did:** Rewrote `docs/solutions/logic-errors/retailer-id-format-mismatch-join-produces-wrong-leakage-2026-06-01.md` from scratch. The original doc had the root cause and fix backwards — it said "deductions uses lowercase slugs, add slug_map" when the truth is both tables use RET-* and the fix was removing the slug_map. Verified against current code and DECISIONS.md before rewriting. Committed.

**State:** Compound doc accurate. Project otherwise unchanged — dashboard live, 37 tests pass, all committed. No open tasks.

**Next:** No active tasks. Next `/improve` due 2026-07-01. If returning before then: (a) data refresh — `fly proxy 5434:5433 -a cinderhaven-db` → `python pipeline/run.py --moves 1 2 3 4 5` → `fly deploy`; (b) adapt for a real client's data.

---

## 2026-06-01 (second entry)

**Started from:** Project deployed, client-ready. HANDOFF recommended data refresh + live tests.

**Did:** Fixed Fly Postgres auth (pg_hba.conf md5→scram-sha-256 + password reset via sftp/SSH). Ran full pipeline. Live tests surfaced critical bug: slug_map from prior session mapped deductions to lowercase slugs but both tables use RET-* format — double-dip and ghost-promo detection returned 0 rows silently. Removed slug_map from move3_leakage.py, rewrote 3 queries with direct joins. Replaced slug_map tests with test_promotions_and_deductions_use_same_retailer_id_format. Fixed test_pipeline_db raw.scan_data. 37/37 pass. Redeployed. Correct numbers: 2,512 instances / $235,760 (173 double-funded · 817 ghost promos · 1 rate discrepancy · 1,521 unauthorized).

**State:** Dashboard live at https://trade-spend.lailarallc.com/ with correct data. 37 pass, 2 skip. All pushed. Fly proxy must use local 5434 → remote 5433 (not standard 5432). pg_hba.conf now uses scram-sha-256. Compound doc contains incorrect format description (marked as next task).

**Next:** Update docs/solutions/logic-errors/retailer-id-format-mismatch-join-produces-wrong-leakage-2026-06-01.md — it states "raw.retailer_deductions uses lowercase slugs" which is wrong; both tables use RET-* format. The slug_map was never needed.

---

## 2026-06-01

**Started from:** Project client-ready. HANDOFF recommended adding integration tests for leakage detection (compound doc suggestion).

**Did:** Added two @_LIVE slug-map coverage tests to tests/test_move3_leakage.py — one checking raw.promotions retailer_ids against _SLUG_MAP_CTE, one checking raw.retailer_deductions retailer_ids. Committed and pushed (60a4286). Note: the len > 0 tests the HANDOFF had listed as "Next" were already in place from the second /improve session.

**State:** 17/17 offline tests pass. 11 live tests in test_move3_leakage.py require DATABASE_URL + fly proxy. Dashboard live and correct at https://trade-spend.lailarallc.com/. No open tasks.

**Next:** No open tasks. If returning: (a) run full live test suite to verify new slug-map tests pass (`fly proxy 5432 -a cinderhaven-db`, then `pytest`); (b) data refresh if Cinderhaven data has updated; (c) adapt for real client data.


For durable choices, see DECISIONS.md.
For the current work arc, see PLAN.md.
For things that didn't work, see FAILURES.md.

---

## 2026-06-01 — Wrap: second /improve pass + /ce:compound

**Started from:** Project deployed, tagged v1.0-client-ready. No open tasks. HANDOFF recommended /improve and /ce:compound.

**Did:** Second /improve pass with security + data-analysis deep reviews. Found and fixed critical Move 3 leakage SQL bug (RET-* vs lowercase slug retailer_id mismatch — double-dip and rate-discrepancy returned 0 rows; ghost promos inflated all billbacks). Re-ran pipeline Move 3, redeployed. Corrected leakage: 1,521 instances / $144,320. Also fixed Move 5 accrual footnote, debug=True, removed incremental_margin duplicate column, added Move 2 unknown-slug warning. Ran /ce:compound — documented the leakage SQL bug in docs/solutions/logic-errors/; updated CLAUDE.md and plan doc.

**State:** Dashboard live with correct data. All commits pushed. docs/solutions/ initialized. 17/17 tests pass. Project complete and client-ready.

**Next:** No open tasks. If returning: (a) add integration test for leakage detection functions (assert len > 0 per function against live Postgres — recommended by compound doc); (b) data refresh — run pipeline → fly deploy; (c) adapt for real client data.

---

## 2026-05-31 — Wrap: /improve complete, project client-ready

**Started from:** Project fully shipped (U8 complete). Dashboard live at https://trade-spend.lailarallc.com/. HANDOFF recommended a pre-client `/improve` pass.

**Did:** Ran full `/improve` audit. Fixed all 6 findings: README updated with live URL + deployed-state context + data refresh pattern; stale "75 rows" docstring removed from `app/db.py`; dead ImportError fallback removed from `app/app.py`; portfolio brief moved from root to `docs/`; empty `src/CLAUDE.md` removed; bare `except Exception` narrowed to `except sqlite3.OperationalError` across all 6 db readers. 18/18 tests pass.

**State:** Project is complete and client-ready. No open tasks. Dashboard live and stable.

**Next:** No active work. If returning: (a) data refresh — run pipeline locally → `fly deploy`; (b) new analytical move; or (c) adapt for a real client's data.

---

## 2026-05-31 23:00 — Wrap: U8 complete, project deployed

**Started from:** U7 complete, all 5 analytical moves functional, U8 (Fly.io deployment) the only remaining task.

**Did:** Wrote Dockerfile + fly.toml + run.py + .dockerignore. Created Fly app. Hit Depot DNS wall (build-time pipeline approach failed — Depot servers can't reach cinderhaven-db.internal). Switched to pre-generated results.db baked in via COPY. Deployed successfully. Phase 2 definition of done fully satisfied.

**State:** Dashboard live at https://trade-spend.lailarallc.com/ — health check 200, all 5 moves functional, workbook download wired. Two Fly machines running. results.db baked into image (352 KB). All 8 units complete.

**Next:** Phase 2 is done. Run /improve for a pre-client cleanup pass. Also document the refresh pattern (run pipeline locally → fly deploy) in README.

---

## 2026-05-31 22:00 — Full Heavy-tier planning complete

**Started from:** Fresh project with only the portfolio brief. No git, no scaffolding, no spec.

**Did:** Ran the full Heavy-tier workflow in one session: /new-project → /clarify → /office-hours → /plan-ceo-review → /plan-eng-review → /ce:brainstorm → /ce:plan. Key discoveries during /ce:plan: (1) `trade-spend-data-diagnostic` already exists with the Excel workbook fully built — this project is primarily the Dash dashboard layer on top; (2) Cinderhaven data is a SQLite snapshot exported from Postgres, not a live connection; (3) brief's leakage dollar amounts ($340K double-dips) are aspirational — actual data has 3 double-dips totaling $19K and 137 ghost promos at ~$96K.

**State:** All planning gates complete. Requirements doc at `docs/brainstorms/trade-spend-leakage-requirements.md`. Implementation plan at `docs/plans/2026-05-31-001-feat-trade-spend-leakage-dashboard-plan.md`. No code written. Stack: Dash + Fly.io + SQLite snapshot + pre-computed `results.db`. Build order: U1 (setup) → U2 (Move 1 bump chart) → U3 (Move 3 leakage) → U4–U6 (Moves 2, 4, 5) → U7 (workbook) → U8 (deploy).

**Next:** Start `/ce:work` on U1 — add `cinderhaven-data` as git submodule at `data/cinderhaven-data/`, scaffold `pipeline/db.py` with SQLite connection helpers (source + results), scaffold `app/app.py` Dash entry point. Reference: `retail-velocity-decision-tool/app/db.py` and `trade-spend-data-diagnostic/scripts/build_db.py`.

---

## 2026-05-31 — Project initialized

**Started from:** New project setup via /new-project.

**Did:** Created repo, set up CLAUDE.md/DECISIONS.md/HANDOFF.md/PLAN.md/
FAILURES.md, .gitignore, README.md, src/ and tests/ directories.
Tier: Heavy. Stack: TBD (to be determined during /clarify and /ce:brainstorm).
Project brief (portfolio_project_brief_trade_spend_leakage.md) preserved in root.

**State:** Foundation in place. PLAN.md Phase 1 arc defined. Ready to begin
Phase 1 — run /clarify next.

**Next:** Run /clarify to scope the work. Then /office-hours, /plan-ceo-review,
/plan-eng-review to complete the Heavy-tier gates before any code is written.

---

## 2026-05-31 23:30 — U1 complete: submodule, pipeline scaffold, app skeleton

**What changed:** U1 shipped — git submodule, pipeline/db.py, pipeline/run.py, app/app.py, app/constants.py, requirements.txt, 4 passing tests.

**Why:** First buildable unit of Phase 2. Establishes the data path (cinderhaven-data → pipeline → results.db) and Dash entry point before any analytical code.

**State:** `pipeline/run.py --moves none` exits 0. `from app.app import app` imports cleanly. `tests/test_pipeline_db.py` 4/4 green. `data/cinderhaven-data/data/cinderhaven_product_master.db` present (copied from published project — not git-tracked). No move modules exist yet (U2+).

**Next:** `/ce:work` U2 — `pipeline/move1_net_revenue.py` + `app/layout.py` + `app/charts.py` + `app/callbacks.py` + `app/db.py` (results reader). First shippable dashboard milestone.

---

## 2026-05-31 14:55 — Wrap: U1.5 + U2 complete

**Started from:** U1 complete (submodule, pipeline scaffold, Dash skeleton). U1.5 (Postgres source_conn switch) was the required gate before any move pipeline logic.

**Did:** U1.5 — switched source_conn() to Fly.io Postgres via DATABASE_URL (psycopg2), updated tests. U2 — full vertical slice for Move 1: pipeline query (scan_data→stores→sku_costs CTE), results.db writer, bump chart (go.Scatter, click-to-pin), dark callout card, section layout, callbacks. 3 tests pass, 5 skip (need DATABASE_URL).

**State:** App imports and serves. Bump chart renders empty state until pipeline runs with DATABASE_URL set. No U3+ code exists.

**Next:** Set DATABASE_URL to Fly.io Postgres, run `python pipeline/run.py --moves 1` to populate results.db and verify live data, then `/ce:work` U3 — Move 3 leakage detection ledger + AG Grid expand.

---

## 2026-05-31 14:54

**What changed:** U2 shipped — Move 1 bump chart + app shell (pipeline, app layer, callbacks, tests)

**Why:** First shippable milestone. Establishes the full vertical slice: Postgres query → results.db → Dash chart → click-to-pin callout card.

**State:** App imports and serves cleanly. 3 tests pass, 5 skip (need DATABASE_URL). Bump chart renders empty state until `pipeline/run.py --moves 1` is run with DATABASE_URL set. No move modules beyond Move 1 exist yet.

**Next:** Set DATABASE_URL to Fly.io Postgres, run `python pipeline/run.py --moves 1` to populate results.db, verify bump chart renders live data, then `/ce:work` U3 (Move 3 leakage detection ledger).

---

## 2026-05-31 14:36

**What changed:** U1.5 shipped — source_conn() switched from SQLite snapshot to Fly.io Postgres via DATABASE_URL (psycopg2)

**Why:** SQLite approach in U1 was a placeholder; Postgres is the only SSOT. Must be wired before any move pipeline logic is written against it.

**State:** `pipeline/db.py` source_conn() requires DATABASE_URL env var. results_conn() unchanged (SQLite). 3 tests pass, 1 live Postgres test skips when DATABASE_URL absent. No move modules yet.

**Next:** Set DATABASE_URL to the Fly.io Postgres connection string, then `/ce:work` U2 — `pipeline/move1_net_revenue.py` + bump chart layout/charts/callbacks.

---

## 2026-05-31 23:45 — Wrap: U1 complete, Phase 2 underway

**Started from:** All Heavy-tier planning done, no code written.

**Did:** Executed U1 end-to-end — cinderhaven-data submodule, pipeline/db.py (SQLite connection helpers), pipeline/run.py (--moves orchestrator), app/app.py (Dash skeleton), app/constants.py (Lailara tokens + channel rate map), requirements.txt, 4 passing tests. Key discovery: submodule clone omits the .db file (gitignored) — copy from trade-spend-data-diagnostic's submodule or export from Fly.io.

**State:** `pipeline/run.py --moves none` exits 0. `from app.app import app` clean. 4/4 tests green. DB present locally at `data/cinderhaven-data/data/cinderhaven_product_master.db`. No move modules (U2+) exist yet.

**Next:** Before U2 — switch `pipeline/db.py` `source_conn()` from SQLite snapshot to Postgres (cinderhaven-data-platform on Fly.io via `DATABASE_URL`). The SQLite approach in U1 is a placeholder; the Cinderhaven Data Platform Postgres is the only SSOT. Once source_conn() is wired to Postgres, proceed with U2: `pipeline/move1_net_revenue.py` + `app/db.py` + `app/layout.py` + `app/charts.py` (`bump_chart()`) + `app/callbacks.py` (click-to-pin).

---

## 2026-05-31 15:12

**What changed:** U2 verified against live Postgres data — 6 retailers populate the bump chart correctly.

**Why:** Two SQL bugs were blocking live data: bare table names needed `raw.` schema prefix, and `stores.retailer` doesn't exist (column is `chain_name`). Also fixed Decimal→float casting for SQLite write, and sys.path for `python app/app.py` launch mode.

**State:** `pipeline/run.py --moves 1` populates `results_net_revenue` with 6 retailers. App serves full layout with 6 populated chart traces. `.env` with Fly proxy DATABASE_URL is in place (gitignored). Proxy must be running (`fly proxy 5432 -a cinderhaven-db`) for pipeline to execute.

**Next:** `/ce:work` U3 — Move 3 leakage detection ledger + AG Grid expand.

---

## 2026-05-31 15:29

**What changed:** U3 complete — leakage detection pipeline + dashboard ledger + AG Grid drill-down.

**Why:** Second shippable milestone. Four sub-type detection queries against live Postgres; clickable summary ledger; instance AG Grid expands on row click.

**State:** `pipeline/run.py --moves 3` populates 2,512 instances / $235,760 total leakage. Dashboard renders Move 1 bump chart + Move 3 leakage ledger. 12 tests pass (3 offline, 9 live). Proxy must be running for pipeline. U4–U8 not started.

**Next:** `/ce:work` U4 — Move 2 Trade Spend Efficiency dual-measure chart.

---

## 2026-05-31 15:33

**Started from:** U2 code-complete but never run against live Postgres. DATABASE_URL unset.

**Did:** Wired Fly.io Postgres locally (proxy + .env). Fixed 4 bugs in move1 SQL (raw. prefix, chain_name, Sprouts rate, Decimal cast). Fixed sys.path in app.py and run.py. Verified U2 live (6 retailers). Implemented U3 full vertical slice: 4 leakage detection functions, 2,512 instances / $235,760, ledger + AG Grid click-to-expand, 12 passing tests. Updated plan with actual Postgres numbers.

**State:** Move 1 bump chart + Move 3 leakage ledger fully functional against live Postgres. `fly proxy 5432 -a cinderhaven-db` must be running for pipeline. Preview screenshot tool times out with Plotly — use `/_dash-layout` JSON to verify instead. U4–U8 not started.

**Next:** `/ce:work` U4 — Move 2 Trade Spend Efficiency dual-measure chart. Read U4 section of implementation plan, then check `trade-spend-data-diagnostic` for efficiency query pattern.

---

## 2026-05-31 16:10

**What changed:** U4 complete — Move 2 Trade Spend Efficiency pipeline + dual-measure chart

**Why:** Third dashboard section. Per-retailer structural trade spend % + promo revenue-per-dollar from Postgres. Key discovery: `promotions.retailer_id` uses `RET-WALMART` format (not lowercase slugs like deductions); slug_map corrected mid-run.

**State:** All three sections functional (Move 1, Move 2, Move 3). `python pipeline/run.py --moves 2` writes `results_trade_efficiency` — 6 retailers, trade spend 7–12%, all measurable. Chart renders as dual horizontal bar with HK teal gradient + 17% reference line. U5–U8 not started.

**Next:** `/ce:work` U5 — Move 4 Promotional ROI scatter chart + rolling-median baseline.

---

## 2026-05-31 16:15

**Started from:** U3 complete. Move 1 bump chart + Move 3 leakage ledger verified against live Postgres.

**Did:** U4 full vertical slice — `pipeline/move2_efficiency.py` (Postgres CTE with DISTINCT ON dedup, RET-* retailer_id format), `get_trade_efficiency()` db reader, `efficiency_chart()` make_subplots dual horizontal bar (HK teal gradient), `_section_efficiency()` section in layout between Move 1 and Move 3. Hit and fixed RET-* slug format mismatch mid-run.

**State:** Three sections functional (Move 1, 2, 3). All 6 retailers measurable in Move 2. `python pipeline/run.py --moves 1 2 3` populates all tables. App imports and serves cleanly. U5–U8 not started.

**Next:** `/ce:work` U5 — Move 4 Promotional ROI. Read U5 spec in plan. Adapt `retail-velocity-decision-tool/app/decisions/promo_roi.py`. Note: `promotions.retailer_id` uses `RET-*` format — carry into U5 SQL.

---

## 2026-05-31 16:30 — Wrap: U6 complete, all 5 moves functional

**Started from:** U5 committed, PLAN.md not yet updated. U6 (Move 5 Accrual Reconciliation) was the next task.

**Did:** Marked U5 complete in PLAN.md. Implemented U6 full vertical slice — `pipeline/move5_accrual.py` (two Postgres CTEs: monthly accrued via rate card × scan revenue, monthly actual via retailer_deductions; merge + variance), `get_accrual()` db reader, `accrual_chart()` (grouped bars + secondary-y variance line), `_section_accrual()` in layout. Ran pipeline against Fly.io Postgres — 12 months, +$2.4M net variance. Pushed and tagged `v0.5-all-moves`.

**State:** All 5 analytical moves functional. Five sections render in dashboard. results_accrual has 12 rows. App imports and serves cleanly. No workbook (U7) or deployment (U8) yet. Fly proxy must be running for pipeline.

**Next:** `/ce:work` U7 — Excel workbook generation + download button. Start with `workbook/styles.py` (copy from trade-spend-data-diagnostic verbatim), then `workbook/generator.py`, then one tab at a time. Wire `dcc.Download` callback last.

---

## 2026-05-31 16:25 — U6 complete: Move 5 Accrual Reconciliation

**What changed:** U6 shipped — Move 5 Accrual Reconciliation pipeline + grouped bar chart + variance line

**Why:** Fifth and final analytical move. Monthly accrued (rate card × scan revenue) vs actual deducted (retailer_deductions) — the $2.4M net positive variance is the punchline for this move.

**State:** All five analytical moves functional (Moves 1–5). Five sections render in the dashboard. `python pipeline/run.py --moves 5` writes 12 rows to results_accrual. App imports and serves cleanly. No workbook or deployment yet (U7–U8). Fly proxy must be running for pipeline.

**Next:** `/ce:work` U7 — Excel workbook generation + download button. Read U7 spec in plan; adapt `trade-spend-data-diagnostic/workbook/` modules to read from results.db.

---

## 2026-05-31 17:30

**What changed:** U5 shipped — Move 4 Promotional ROI scatter chart + rolling-median baseline pipeline

**Why:** Fourth dashboard section. Per-promo incremental revenue vs cost, 8-week pre-promo rolling median baseline. Key discovery: Postgres `promotions` table uses column `sku` (not `sku_id`) — fixed mid-run. Postgres dataset has 138 distinct promo events (vs plan's SQLite-based estimate of 75); 131 have sufficient baseline.

**State:** Four sections functional (Moves 1, 2, 3, 4). `python pipeline/run.py --moves 4` writes `results_promo_roi` — 138 events, 131 measurable, 121 money-losing. Scatter chart renders with break-even line; click-to-pin callout works. 14 tests pass (7 offline, 7 live). U6–U8 not started.

**Next:** `/ce:work` U6 — Move 5 Accrual Reconciliation: `pipeline/move5_accrual.py` + grouped bar chart (accrued vs actual by month, last 12 months). Reference: `trade-spend-data-diagnostic/workbook/tab_executive_pulse.py`.

---

## 2026-05-31 21:00

**What changed:** U7 shipped — Excel workbook generation + download button

**Why:** CFO credibility artifact. Six-sheet openpyxl workbook (Summary, Net Revenue Ranking, Leakage Detection, Trade Spend Efficiency, Promotional ROI, Accrual Reconciliation) generated server-side from results.db; streamed via `dcc.Download`. Handles partial build state — missing tables produce a placeholder row, not an error.

**State:** All 7 units through U7 complete. 18 offline tests pass (21 skip, need DATABASE_URL). App imports clean. `workbook/` package with 8 modules committed. "Download Workbook" button wired in layout + callbacks. U8 (Fly.io deployment) is the only remaining task.

**Next:** `/ce:work` U8 — Dockerfile + fly.toml + run.py entry point. Follow `retail-velocity-decision-tool/Dockerfile` pattern. Bake results.db into the image during build (pipeline runs at build time, no live DB at runtime).

---

## 2026-05-31 21:15 — Wrap: U7 complete

**Started from:** U6 complete, all 5 analytical moves functional (`v0.5-all-moves`). U7 (workbook) was next.

**Did:** Built full `workbook/` package — `styles.py`, `generator.py` (returns bytes via BytesIO), and six tab modules each reading from `results.db`. Wired "Download Workbook" button + `dcc.Download` callback. 5 new tests (18 total offline pass). Fixed missing `ALIGN_LEFT` import caught by tests.

**State:** U7 complete and committed. App imports clean. 18/18 offline tests pass. U8 (Fly.io deployment) is the only remaining unit. Phase 2 definition of done is one deploy away.

**Next:** `/ce:work` U8 — `Dockerfile` + `fly.toml` + `run.py`. Follow `retail-velocity-decision-tool/Dockerfile` exactly. Bake `results.db` into the image at build time (no live DB at runtime). `internal_port = 8050`, always-on service. Read the reference Dockerfile before writing.

---

## 2026-12-12 17:35

**What changed:** Efficiency chart fits its container at every width (PR #7, merged 62666fd): stacked panels below a 760px container; copy says first/second panel.

**Why:** Owner rulings 2026-12-11 and 2026-12-12: a chart never scrolls sideways at any width; the design-system rule now says so (lailara-design-system#2, merged d595d8c).

**State:** Live on Fly v54, both machines; live check passed at 375, 700 and 1440 (page equals viewport, no scrollers). 1440 chart byte-identical to before. Only the instances AG Grid scrolls (kept by ruling).

**Next:** Nothing open for charts here. Next: the workbook's hardcoded window labels (DECISIONS "Still open").

---

## 2026-12-17 19:11

**What changed:** `pipeline/db.py` now load secrets from this repo's gitignored `.env` (PR #13).

**Why:** Secrets come from the repo's own `.env`, never from Windows variables (global CLAUDE.md, 2026-12-17). CI and live apps keep their own secrets.

**State:** The cinderhaven-db superuser password was rotated today and this repo's `.env` holds the new one; one script was proven to connect from `.env` alone.

**Next:** Nothing open from this change.

---

## 2026-12-17 23:07

**What changed:** prod_guard re-vendored to the current fleet-ops master (sha256 d0e34af6431a), PR #15.

**Why:** The old copy misread some connection forms, so a target pointing at a production tunnel could pass.

**State:** The copy matches the master byte for byte; CI on main is green. No other file changed.

**Next:** Nothing open from this change.

---

## 2026-12-18 18:22

**What changed:** Tests no longer read the local .env (shared fixture in tests/conftest.py), PR #17.

**Why:** Since 2026-12-17 the scripts load .env for unset variables; in a folder that has one, one test failed.

**State:** Same test result with and without a .env; CI on main is green. CI does not run this test. No script or CI file changed.

**Next:** Nothing open from this change.

---

## 2026-12-20 10:45

**What changed:** CI runs the full suite with a decoy .env, Fly deploys wait for it, and setup-flyctl is pinned to 1.6

**Why:** A failing test could still reach the live app, and the deploy tool was an unpinned master (NEEDS-YOU #144). The .env fallback tests had never run in CI.

**State:** Workflow files only; no app code or figure changed. With the .env protection removed, one test fails, so the check works.

**Next:** Nothing open from this change.

---

## 2026-12-21 12:30

**What changed:** `permissions: contents: read` in every workflow that lacked it.

**Why:** OPEN-ITEMS #75. The code scan asks each workflow to say how little access its token needs.

**State:** Workflow files only; no app code or figure changed.

**Next:** Nothing open from this change.

---

## 2026-12-23 23:07

**What changed:** Voice v3 replaces the Economist style bullet.

**Why:** Shawn approved voice v3 on 2026-12-23; it replaces the Economist voice.

**State:** `CLAUDE.md` only; no code or figure changed.

**Next:** Nothing open from this change.

---
