# trade-spend-leakage — Decisions Log

Permanent record of choices that should survive session turnover.
If a decision is reversed, strike it through and add the replacement
below — don't delete.

---

## Format

Each entry:
- **Date** — when decided
- **Decision** — one sentence, imperative voice
- **Why** — the reasoning, including what was tried and rejected
- **Scope** — what this applies to (file, chunk, deliverable, or "global")
- **Do not** — explicit anti-instructions, if any

---

## Architecture & Pipeline

### 2026-05-31 — Reuse `trade-spend-data-diagnostic` workbook/query logic; own adapted copies in this repo
- **Why:** The workbook (7 tabs, 60 validation checks) and SQL queries (22 queries across all 5 analytical moves) are fully built and verified in `trade-spend-data-diagnostic`. Rebuilding from scratch wastes effort and risks drift. Cross-repo imports create coupling — adapted copies in this repo maintain independence while avoiding duplication.
- **Scope:** `workbook/` and `pipeline/` modules
- **Do not:** Import directly from `trade-spend-data-diagnostic`. Copy and adapt the relevant modules into this repo at U1/U7 setup.

### 2026-05-31 — Tier: Heavy
- **Why:** Portfolio piece maintained long-term; high analytical complexity; dual deliverable (dashboard + Excel); warrants full 11-step workflow with gstack gates.
- **Scope:** Global
- **Do not:** Skip /office-hours, /plan-ceo-review, or /plan-eng-review gates.

### 2026-05-31 — Dual delivery: Excel workbook (lead) + interactive dashboard (hook)
- **Why:** CFO needs to audit join logic and trace data lineage — Excel is the operational engine. CEO needs the net-revenue reframe visually — dashboard is the "aha" moment. Both, not either.
- **Scope:** Global deliverable structure
- **Do not:** Collapse to a single deliverable format.

---

## Data & Schema

### ~~2026-05-31 — Use SQLite snapshot via `cinderhaven-data` git submodule, not live Postgres connection~~ *(superseded 2026-05-31 — see Postgres entry below)*
- ~~**Why:** Every other Cinderhaven portfolio project uses this pattern. Live Postgres adds connection pooling complexity.~~
- ~~**Scope:** Data architecture globally~~
- ~~**Do not:** Add a live DATABASE_URL Postgres connection.~~

### 2026-05-31 — `source_conn()` must connect to Postgres (cinderhaven-data-platform), not SQLite snapshot *(supersedes SQLite entry above)*
- **Why:** The Cinderhaven Data Platform (Fly.io Postgres + dbt pipeline) is the only SSOT. The SQLite approach was adopted following other portfolio projects, but this project's pipeline must query the live platform. SQLite submodule may be kept for offline reference only.
- **Scope:** `pipeline/db.py` `source_conn()` and all pipeline move modules (U2–U6). `results_conn()` remains SQLite — that's pipeline output, not source data.
- **Do not:** Build pipeline query logic against the SQLite submodule. Do not silently fall back to SQLite if `DATABASE_URL` is unset — fail loudly so the misconfiguration is visible.

### 2026-05-31 — Query live Postgres schema before writing any pipeline SQL against a new source table
- **Why:** Postgres schema diverges from the SQLite snapshot in column names (`chain_name` not `retailer`), schema prefix (`raw.scan_data` not `scan_data`), missing flags (`is_double_dip` doesn't exist), and ID formats (`RET-WALMART` not `walmart`). Writing SQL against assumptions produces silent wrong results; discovering at verification time costs a full debug cycle.
- **Scope:** All pipeline move modules (U4–U6 and any future moves).
- **Do not:** Write pipeline SQL against a new source table without first running `information_schema.columns` + `SELECT DISTINCT` on key fields + row count. 5 minutes of schema exploration prevents hours of debugging.

### 2026-05-31 — Pipeline move modules use psycopg2 cursor pattern, not SQLite conn.execute()
- **Why:** `source_conn()` yields a psycopg2 connection. psycopg2 connections don't have `.execute()` — callers must create a cursor. Without `RealDictCursor`, rows are plain tuples and column-name access breaks silently.
- **Scope:** All pipeline move modules (U2–U6).
- **Do not:** Call `conn.execute()` on a source connection — that's the SQLite pattern. Always use `conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)`.

### 2026-05-31 — Cast Postgres numeric results to float before writing to SQLite via pandas to_sql
- **Why:** Postgres returns `numeric` columns as `decimal.Decimal` objects. SQLite's `sqlite3` module doesn't support `decimal.Decimal` as a bind parameter — raises `ProgrammingError: type 'decimal.Decimal' is not supported`. The cast must happen before `df.to_sql()`, not after.
- **Scope:** All pipeline `run()` functions (U2–U6) that read from Postgres and write to results.db.
- **Do not:** Pass a DataFrame with `decimal.Decimal` columns to `df.to_sql()` on a SQLite connection. Always cast numeric columns with `df[col] = df[col].astype(float)` first.

### ~~2026-05-31 — promotions.retailer_id uses RET-\* format; retailer_deductions uses lowercase slugs~~ *(superseded 2026-06-01 — see entry below)*
- ~~**Why:** Discovered during U4 when the slug_map VALUES CTE produced zero matches. `raw.promotions.retailer_id` = `RET-WALMART`. `raw.retailer_deductions.retailer_id` = `walmart`. Two different conventions coexist.~~
- ~~**Do not:** Use slug keys for promotions joins.~~

### 2026-06-01 — Both raw.promotions and raw.retailer_deductions use RET-\* retailer_id format *(supersedes 2026-05-31 entry above)*
- **Why:** Live data query confirms both tables use `RET-WALMART`, `RET-COSTCO`, etc. The prior entry was based on a U4 debugging session that misidentified the deductions format. A slug_map CTE built on the wrong assumption killed double-dip and ghost-promo detection silently for two sessions.
- **Scope:** All pipeline modules joining `raw.promotions` to `raw.retailer_deductions` (move3_leakage.py and any future moves). Direct equality join: `ON p.retailer_id = d.retailer_id`.
- **Do not:** Add a slug_map or format-translation CTE between these two tables. Do not assume the tables use different formats without running `SELECT DISTINCT retailer_id` on both first.

### 2026-05-31 — scan_data retailer names come from stores join, not a direct column
- **Why:** `scan_data` has `store_id`, not `retailer_id`. Retailer display names (`'Walmart'`, `'Whole Foods'`, etc.) come from `JOIN stores ON store_id`. Pipeline SQL CASE statements must match these display names. `constants.py` slug keys (`'walmart'`, `'whole_foods'`) are an app-layer convention only. Getting this wrong silently produces NULL trade rates.
- **Scope:** All pipeline move modules that aggregate by retailer (U2–U6 and any future moves).
- **Do not:** Reference `scan_data.retailer_id` — it doesn't exist. Do not use slug keys in pipeline SQL CASE statements.

### 2026-05-31 — Use actual Cinderhaven data numbers; brief's leakage targets were aspirational
- **Why:** The brief's specific dollar amounts ($340K double-dips, $180K phantom promos, $95K rate discrepancies) were written before the data was built. Verified actual numbers: 3 double-dips / $19K, 137 ghost promos / ~$96K, trailing-365 deductions $1.2M, structural trade spend $4.4M (17.3%). The story is still compelling on real numbers and more credible than inflated targets.
- **Scope:** All dashboard displays and workbook figures
- **Do not:** Hard-code the brief's aspirational dollar amounts. Dashboard and workbook must show whatever the actual Cinderhaven data produces.

### 2026-05-31 — Use synthetic Cinderhaven data
- **Why:** Trade spend rates by retailer are among the most sensitive numbers a brand has — proprietary negotiation data. Cinderhaven is the standard synthetic brand for all Lailara portfolio pieces.
- **Scope:** All data used in this project
- **Do not:** Use real brand data.

### 2026-05-31 — Pipeline moves use separate queries + Python merge, not single JOIN
- **Why:** Easier to debug each data source independently; avoids complex multi-source CTEs. Consistent with the pattern established in move2_efficiency (one Postgres query + one SQLite read merged via pandas). Each query can be run and inspected in isolation, and merge logic is visible as ordinary DataFrame code.
- **Scope:** All pipeline move modules that draw from multiple source tables (U5–U6 and any future moves).
- **Do not:** Combine accrued and actual deduction logic (or any other multi-source aggregation) into a single Postgres CTE or JOIN. Debug isolation is worth the extra round-trip.

### 2026-05-31 — Use `/_dash-layout` JSON to verify dashboard, not preview screenshot
- **Why:** Preview screenshot tool times out (30s) with Plotly's JS bundle. `/_dash-layout` returns the full component tree and figure data as JSON — verifies component IDs, trace counts, callback wiring, and data values reliably and instantly.
- **Scope:** All dashboard verification for this project (U4–U8).
- **Do not:** Rely on `preview_screenshot` to verify that chart data rendered correctly. Use it only for visual spot-checks where a timeout is acceptable. Use `curl http://127.0.0.1:<port>/_dash-layout | python -c "..."` for data/structure verification.

### 2026-06-01 — Use `fly proxy 5434:5433 -a cinderhaven-db` for local pipeline runs
- **Why:** `cinderhaven-db` Postgres listens on port 5433 (not standard 5432). Local port 5432 is occupied by a local Postgres install. `fly proxy 5433:5432` silently forwards to the wrong remote port; `fly proxy 5434:5433` is the correct mapping. DATABASE_URL must use port 5434: `postgres://postgres:<pass>@localhost:5434/cinderhaven`.
- **Scope:** All local `python pipeline/run.py` runs and live `pytest` runs requiring DATABASE_URL.
- **Do not:** Use `fly proxy 5432 -a cinderhaven-db` (port conflict) or `fly proxy 5433:5432 -a cinderhaven-db` (wrong remote port — Postgres is on 5433, not 5432).

### 2026-06-29 — Move 1 net revenue = gross − structural trade − operational deductions
- **Why:** Prior definition used only structural rate-card spend (7–12%), which was too compressed to differentiate retailers meaningfully. The dashboard claims to show revenue "after all trade costs," which requires actual deductions too. Operational deductions (damaged, spoilage, late delivery, short ship, label/pallet fines, pricing errors) from retailer_deductions are additive to the structural rate. Promo billbacks and slotting are excluded because the structural rate already funds those — including both would double-count.
- **Scope:** `pipeline/move1_net_revenue.py`. Move 2 derives trade_spend_pct from Move 1 results, so it inherits the fix automatically.
- **Do not:** Include promo_billback or slotting in the deduction add-on — they overlap with the structural rate card. Do not use total deductions as a replacement for structural trade spend — they measure different things (chargebacks vs off-invoice allowances).

### 2026-06-29 — Kroger uses dedicated trade_spend_pct_kroger column, not the regional ELSE
- **Why:** The sku_costs table has a `trade_spend_pct_kroger` column (10%) but the CASE statement was missing a Kroger branch, causing it to fall through to the ELSE (regional at 7%). Kroger's trade cost was understated by 3pp.
- **Scope:** `pipeline/move1_net_revenue.py` SQL CASE statement.
- **Do not:** Assume sku_costs column set matches the CASE branches without checking — query `information_schema.columns` when adding new retailers.

### 2026-06-29 — Section 01 slopegraph shows gap compression, not rank flips
- **Why:** With the corrected net-revenue definition (structural + operational deductions), no retailer changes rank gross→net. Revenue gaps between adjacent retailers ($350K–$1.7M) are too large for trade cost differences ($20K–$220K) to bridge. Rather than manufacture a finding, the copy was rewritten to frame what the data actually shows: trade costs compress the top-3 gap from $820K to $586K (29%). The slopegraph still communicates the compression visually through converging lines even without crossings.
- **Scope:** `app/layout.py` Section 01 copy and footnote.
- **Do not:** Hard-code aspirational rank flip narratives. The chart shows whatever the data produces.

### 2026-07-24 — Palette adherence regression test guards against ad-hoc hex drift
- **Why:** `constants.py` had 3 hardcoded hex literals copy-pasted from `LL_STATUS` values and `layout.py` had `#ffffff` instead of `CARD_TEXT` — all invisible to code review since they matched the palette by value. A systematic scan is the only reliable way to catch this class of drift. The test walks every public attribute of `lailara_palette` (including nested lists/dicts) to build the allowed set dynamically.
- **Scope:** `tests/test_palette_adherence.py` scans `app/charts.py`, `app/layout.py`, `app/constants.py`.
- **Do not:** Whitelist violations instead of fixing them. The `_STRUCTURAL_EXCEPTIONS` set exists for non-palette structural values only (e.g., rgba overlays defined in the spec) — keep it empty or near-empty.

### 2026-06-30 — Remove bracket annotations from Section 01 slopegraph; compression story lives in prose
- **Why:** The left/right vertical brackets, "$820K"/"$586K" dollar labels, and "Top-3 gap..." caption collided with y-axis ticks and end labels even after adjusting positions. The body copy already states the $820K → $586K / 29% compression, and the converging lines show it visually — the annotations were redundant. Removing them also let the right margin shrink from 220→180 and x-range from 1.22→1.08.
- **Scope:** `app/charts.py` `bump_chart()`.
- **Do not:** Re-add chart-level gap annotations. If the compression numbers change, update the Section 01 body copy in `app/layout.py`.

### 2026-08-06 — Derive trailing-window footnote spans from pipeline output; never hardcode them
- **Resolves:** the dormant-defect entry under "Known Defects (dormant)" below (now struck through) — this is the dedicated pass that entry deferred.
- **Decision:** The Dash demo footnotes state their week/month span from the data, not from a literal string.
- **Why:** `app/layout.py` hardcoded "Trailing 52 weeks." (Move 1), "trailing 52 weeks" (Move 2, "as computed in Move 1"), and "trailing-12-month" (Move 5). All three were TRUE for the fixed canonical Cinderhaven dataset but assert a data-dependent span independent of the data: a reseed or window change would leave the text asserting a span the data no longer has — the silent-misstatement class that motivated the trade-spend `warehouse_adapter` fix (commit 4e2a6d9, Meridian dry run). Move 1 now persists the actual distinct-week count to a `results_net_revenue_window` table; the layout reads it (and the accrual month count from `len(results_accrual)`) and renders the number. `week_count = 52` is verified against `reference/canonical_values.json` (`scan_weeks.trailing_12m = 52`) and the `scan_data` provenance (2023-01-07..2025-12-27 = 156 weeks, so `LIMIT 52` yields exactly 52). For the canonical data the rendered footnote text is byte-identical (52 weeks / 12 months), so the screenshots do NOT change; only the `results.db` SHA golden moved (a table was added) and was updated deliberately in `tests/test_demo_golden.py`.
- **Scope:** `app/layout.py` footnotes (Moves 1, 2, 5), `pipeline/move1_net_revenue.py`, `app/db.py` (`get_net_revenue_window_weeks`), `tests/test_window_labels.py`, `tests/test_demo_golden.py` golden SHA. Branch `client-mode-2026-08` only — not deployed (main-gated).
- **Do not:** Re-hardcode a week or month count in any rendered surface. If a span must appear, read it from the pipeline output and omit it when unavailable.
- **Follow-up landed:** The Excel workbook (the other rendered surface) now derives the same spans via `workbook/windows.py` (`read_trailing_weeks` / `read_trailing_months`), consumed by `tab_net_revenue.py`, `tab_efficiency.py`, `tab_accrual.py` (month count from `len(rows)`), and `tab_summary.py`. Locked by the window-label tests in `tests/test_workbook.py`. Rendered text is byte-identical for canonical data (52 weeks / 12 months) and the workbook is generated on the fly (no byte-golden), so nothing else moved.

### 2026-05-31 — results.db is pre-generated locally and baked into the Docker image via COPY
- **Why:** Fly Depot build servers don't have access to the Fly private network, so the pipeline can't connect to `cinderhaven-db.internal` during `fly deploy`. Pre-generating locally and including via `COPY` is simpler and equally reliable for synthetic data that doesn't change frequently.
- **Scope:** trade-spend-leakage Dockerfile and deployment process
- **Do not:** Attempt to run `pipeline/run.py` during Docker build via a build secret or build arg — Depot DNS will fail on any `.internal` / `.flycast` hostname. To refresh data: run pipeline locally, then `fly deploy`.

---

## Visualization

### 2026-05-31 — Do not use Streamlit for the dashboard
- **Why:** User strongly dislikes Streamlit.
- **Scope:** Dashboard / interactive deliverable
- **Do not:** Suggest or implement Streamlit. Alternatives: Dash, Evidence, Observable, Panel, plain HTML/JS with D3/Vega.

---

## Output Formats

### 2026-05-31 — Each workbook tab handles its own missing-data state
- **Why:** `generate_workbook()` iterates over all six tab builders regardless of which pipeline moves have run. Centralising a guard in the generator would require it to know which tables each tab needs — coupling that belongs in the tab. Each tab's `_read()` catches `Exception` on the SQLite query and returns `None`; the `build_*()` function writes a placeholder row. This keeps partial-build-state behaviour (only Move 1 populated → only Net Revenue sheet has real data) without generator logic.
- **Scope:** All `workbook/tab_*.py` modules.
- **Do not:** Add table-existence checks or try/except guards to `generator.py`. The guard lives in the tab, not the orchestrator.

---

## Writing & Voice

### 2026-05-31 — Economist style for all written output
- **Why:** Lailara design system standard. Sober, declarative, data-forward. No marketing voice.
- **Scope:** All written deliverables
- **Do not:** Use "leverage," "synergy," "best-in-class," "unlock," "drive value," or hedging language that softens a real finding.

### 2026-05-31 — Frame "ineffective promotions" as leverage, not blame
- **Why:** The $500K ineffective-promotion finding implicates the sales team. Framing it as "money to redeploy" rather than "money wasted" is both more accurate (it IS reallocatable) and preserves the relationship with the VP Sales buyer.
- **Scope:** All written output referencing ineffective/low-ROI promotions
- **Do not:** Call it a "sales mistake," "wasted spend," or imply the sales team made poor decisions.

---

### 2026-11-05: Render trade partners by public label, never by real name, beside a dollar figure
- **Why:** Owner rule of 2026-11-05 (lailara-website DECISIONS): a Cinderhaven dollar figure never shares a sentence, row, chart label, card, tooltip, or download row with a real trade-partner name. `app/labels.py` `display_label()` reads the vendored `reference/retailer_display_labels.json` and is applied where names render: Move 1 lead sentence, slopegraph end labels and hovers, retailer callout card, efficiency chart axis, promo ROI hover and callout card, leakage instance grid, and the four workbook tabs that list retailers. The lead sentence gives each label "the" ("The national mass retailer, the club retailer, and ...") so it reads as prose.
- **Scope:** Display layer of the dashboard and the downloadable workbook. Data keys stay real: `results.db` columns, `retailer_id`, and the slopegraph pin key (`customdata`, compared against `results_net_revenue.retailer`) are unchanged, so the real name still travels in the figure JSON but is never rendered. The leakage grid drops `retailer_id` from its row data so sort and filter run on the label. Client mode is untouched (it renders the client's own partners).
- **Do not:** Render `retailer` or `retailer_id` directly in any new chart, card, tooltip, grid, or workbook cell; pass it through `display_label()`. Do not hardcode label strings; refresh the JSON with `scripts/refresh_canonical.py`. Gate: `scripts/check_retailer_labels.py` on the rendered page text.

### 2026-12-11: Improvement pass calls (batch /improve, recorded for owner review)
- ~~**Decision:** Leave every figure-moving pipeline question (Move 2 promo-period revenue grain, Move 3 bucket overlap and promo attribution, Move 5 accrual definition) unchanged and list it under Needs you in HANDOFF.~~ Superseded by 2026-12-12 (fixed under the owner-approved brief).
- ~~**Why:** Each would move a published dashboard or workbook figure, which is the owner's ruling, and verifying a fix needs a live pipeline run against cinderhaven-db, which this pass may not open. Safe default is no change.~~
- ~~**Scope:** `pipeline/move2_efficiency.py`, `pipeline/move3_leakage.py`, `pipeline/move5_accrual.py`.~~
- ~~**Decision:** Leave the README sentence "the retailer a brand treats as its #1 account is often one of its worst after trade spend" as is and flag it.~~ Superseded by 2026-12-12 (sentence cut).
- ~~**Why:** It conflicts with the 2026-06-29 entry (no rank flips in the data), but rewording it changes the project's story, which is owner-class.~~
- **Decision:** Do not add a gitleaks allowlist for the placeholder DSNs in README.md, DECISIONS.md and pipeline/db.py.
- **Why:** All 10 findings (6 history, 4 tree) are placeholders (`user:pass`, `<password>`, `<pass>`). The pre-commit hook scans staged changes only, so they do not block commits. Narrowing a secret scanner is a security-control call better made deliberately than as a drive-by.
- **Decision:** Do not add `python-dotenv` to requirements.txt even though the live tests import it.
- **Why:** The batch brief forbids dependency changes; the live tests are skipped without DATABASE_URL, so offline runs are unaffected.

### 2026-12-12: NEEDS-YOU #5-#8 fixed (owner-approved brief, calls recorded for review)
- **Supersedes:** the 2026-12-11 calls above to leave Move 2/3/5 and the README sentence unchanged. The owner approved the fixes in advance (NEEDS-YOU-FIX-BRIEF-2026-12-12).
- ~~**Move 2:** promo-period revenue sums `dollars_sold` over every SKU per (store, week), then counts each store-week once per retailer. All SKUs in the store-week count, not just promoted SKUs.~~ Superseded by the next entry (2026-12-12 Move 2 rework).
- **Move 3 precedence rule:** `double_funded` and `rate_discrepancy` are mutually exclusive. A billback that qualifies for both is counted once, as `double_funded`. **Why:** the off-invoice match makes the whole billback a double charge, which covers any overage against a second promotion. (Open, pre-existing, owner ruling: `_build_summary` totals every bucket on `actual_amount`, so a rate discrepancy's published dollars are the whole billback, not the `variance` overage. Not changed here.) Enforced by `_apply_precedence` in `run()`; `detect_rate_discrepancies()` on its own still returns the raw matches.
- **Move 3 SKU match:** `raw.retailer_deductions` has no `sku` column, so a billback matches a promotion when the deduction's order (`raw.retailer_order_lines`) carries the promoted SKU on any line. This is order-level: on a multi-SKU order a billback cannot be tied to one SKU, so an off-invoice promo on another SKU of the same order still matches (and wins precedence). Copy says "SKU on the deduction's order", not "same SKU". A billback with no `order_id` matches no SKU and so cannot be double-funded or a rate discrepancy. The `DISTINCT ON` now tie-breaks on `promo_id`, so the attributed promo is deterministic.
- **Move 3 ghost rule left retailer-level:** ghost (no promotion within ±14 days) still matches on retailer + date only, outside the item's scope. A billback that matches a promotion on retailer/date but not on SKU now lands in no bucket; the dashboard and workbook footnotes say so and a test pins it. Owner can rule whether ghost should also be SKU-level or an "SKU unconfirmed" bucket added.
- **Move 5:** actual = trade deductions only (`promo_billback`, `slotting`), the exact set Move 1 excludes from its operational add-on (2026-06-29), so accrued and actual both measure trade. A test locks the two lists together. *(Allowance half superseded by the 2026-12-12 Move 5 rework entry below.)* **Known remaining gap, disclosed in the footnotes:** off-invoice allowances are taken in the invoice price, not as deductions, so they sit in accrued with no counterpart in actual. That part of the variance stays definitional.
- **README:** cut "the retailer a brand treats as its #1 account is often one of its worst after trade spend" (no rank flips in this data, 2026-06-29). Nothing added in its place.
- **Tests run the real SQL on in-memory DuckDB** (`tests/duckdb_source.py`), via `pytest.importorskip("duckdb")`. DuckDB is not a declared dependency (the brief forbids dependency changes), so these tests skip where it is absent; CI runs only the client-mode and golden suites and is unaffected.
- **Not re-run:** `data/results.db` is unchanged (still the pre-fix figures). The only local SQLite snapshot (`archived/cinderhaven-data`) is a pre-re-export copy with a different schema (no `retailer_order_lines`, promotions keyed by `retailer`, 816,903 scan rows vs canon 1,323,569), so it cannot reproduce these figures. **Do not merge to main (auto-deploys to Fly) until Moves 2, 3 and 5 are re-run against cinderhaven-db and the results.db golden is updated;** until then the new Move 3/5 footnotes describe logic the baked figures do not yet reflect.

### 2026-12-12 — Move 2 counts only the promoted SKU's revenue (rework of NEEDS-YOU #5)
- **Decision:** promo-period revenue is the promoted SKU's own `scan_data` rows at the retailer's stores during that promotion's weeks, summed across promoted SKUs. A (SKU, store, week) counts once when two promotions on the same SKU overlap.
- **Why:** each `raw.promotions` row covers one SKU. The first #5 fix summed every SKU in the store-week, so Walmart's revenue per promo dollar went from about 6.8 to 87; the owner rejected it. main's `DISTINCT ON (retailer, store, week)` kept one arbitrary SKU row, so its answer changed between runs. Checked on the 2026-12-02 backup: `scan_data` is unique per (sku, store, week) (1,323,569 rows, 1,323,569 keys), and all 123 promotions run Monday to Sunday while `week_ending` is always a Saturday, so `BETWEEN start_week AND end_week` takes every promo week.
- **Evidence (2026-12-02 backup copy, run twice, identical):** Walmart 2.38, Costco 1.91, Kroger 1.24, Whole Foods 2.56, Sprouts 1.48, Regional Group 0.65. Published golden: 6.80 / 5.35 / 7.84 / 6.05 / 3.88 / 4.37.
- **Owner accepted 2026-12-12, all promos counted:** the figure falls about 3x and Regional Group drops under $1 per promo dollar (0.65). The published figures came from code that gave a different answer each run; these repeat exactly. Only 1 of 123 paid promotions ($949, PROMO-0118) is for a product that never sold at its retailer, so the denominator issue below is immaterial. `data/results.db` `results_trade_efficiency` rewritten from the 2026-12-02 backup (other tables row-for-row unchanged); golden SHA bumped and figures pinned in `tests/test_demo_golden.py`. The measure is total sales of the promoted product in promo weeks, not lift; page and workbook copy flagged in HANDOFF, not rewritten. Open, pre-existing: the denominator counts every promotion with cost > 0, including any whose SKU never scanned at the retailer. 
- **Scope:** `pipeline/move2_efficiency.py`, `tests/test_move2_efficiency.py`.
- **Do not:** sum every SKU in a promo store-week; it counts unpromoted products and inflated the ratio about 13x.

### 2026-12-12 — Move 5 actual adds the remittance trade allowance (rework of NEEDS-YOU #7; owner ruling pending)

- **Decision:** Move 5 actual = `raw.retailer_remittances.trade_allowance` (by month of `received_date`) + `promo_billback` + `slotting` deduction lines, all in the same trailing-365-day window. Accrued is unchanged.
- **Why:** the #7 fix (`4091249`) dropped operational charges from actual but left out the largest trade line. The allowance is recorded on every remittance (canon `trade.structural_allowance`), so the old docstring's "no counterpart in actual" was wrong. Checked on the 2026-12-02 backup copy: every remittance has total_deductions = allowance + chargebacks + timing residual + its deduction lines (222/222), and every deduction line has a remittance, so the allowance and the billback/slotting lines do not overlap.
- **Evidence (backup copy, each version run twice, identical):** accrued $3,177,051 in all three. Actual: main $390,787 (all deduction types), `4091249` $102,646, rework $1,756,346 (allowance $1,653,700 + billbacks $51,214 + slotting $51,432). Gap: +$2,786,263 / +$3,074,404 / **+$1,420,705**.
- **What the remaining gap is:** the rate card is flat per retailer (every SKU carries the same rate), and the allowance equals that rate × the wholesale invoice gross ($17.38M) exactly. Accrued applies the same rate to retail scan revenue ($32.3M). So the whole remaining gap is the base: rate × (retail − wholesale) = $1,523,351, less the $102,646 of billbacks and slotting taken on top of the rate card. On the wholesale base, accrued would equal the allowance and the gap would be −$102,646. Move 1 uses the same retail base for structural trade.
- **Simple vs sales-weighted rate:** no difference. The rate is flat per retailer, so both give the same accrued.
- **Direction:** a positive gap means the brand booked more trade than retailers took (over-accrued). The old "under-billed" label in the docstring was wrong and is corrected; the workbook still uses it (flagged, copy not changed).
- **Owner ruling needed:** (1) accept +$1,420,705 as the Move 5 figure, or (2) move accrued to the wholesale base, which turns the finding into "retailers took the rate card plus $102,646". Option 2 also bears on Move 1's structural trade. Page and workbook copy describing the old actual is flagged in HANDOFF, not rewritten. `data/results.db` not regenerated.
- **Scope:** `pipeline/move5_accrual.py`, `tests/test_move5_accrual.py`.
- **Do not:** compare the rate card to deduction lines alone; the allowance is where most of the trade is taken.

### 2026-12-12 — Move 5 withdrawn until data model v2.0 (owner, Option A)

- **Decision (owner, 2026-12-12).** Move 5 (Accrual Reconciliation) is withdrawn from the dashboard, the workbook and the README until version 2.0 of the Cinderhaven data model (due early 2027). The page section keeps its heading and prints the owner's intro and footnote; the workbook tab prints its title, the owner's notice and the build date; the Summary block is one line. Wording is the owner's, verbatim (chat review of 2026-12-12).
- **Why.** In the current data the retailer invoices are each month's ordered value, and orders are drawn at random with fixed per-retailer weights, never from scan data (`generation/seed_retailer.py:95-96, :328`). Invoice ÷ (scanned units × wholesale) runs 0.62 (Costco) to 2.12 (Regional) in the trailing 52 weeks. Any accrued-vs-actual gap therefore describes the generator, not trade management: +$1,420,705 on the scan base is built in, and −$102,646 on the invoice base rests on the generator's definition, which the signed v2.0 A4.14 contradicts (billbacks inside the rate card).
- **What stays.** `pipeline/move5_accrual.py` and `results_accrual` are unchanged, so `data/results.db` and its golden SHA do not move; the workbook Summary callout still reads its month span from `results_accrual`. `accrual_chart` and `get_accrual` were removed as dead; git history has them for v2.0.
- **Supersedes** the presentation in the entry above ("Move 5 actual adds the remittance trade allowance"); that entry's owner ruling is no longer needed. The base question is settled by signed v2.0 doctrine (A4.14 / A4.15 in `cinderhaven-data-realism`), implemented in U9.
- **Do not** restore a Move 5 gap, chart or total before U9's invoice-based data exists, whichever base it uses.

### 2026-12-12 — The page shows checks, not findings; Move 4 withdrawn until data model v2.0 (owner)

- **Decision (owner, 2026-12-12).** The dashboard and workbook present the checks as method demonstrations on synthetic data:
  - The header's computed "$… of trade-spend leakage found across … instances" line is replaced by the owner's headline, "Checks for trade-spend leakage, shown on synthetic data", followed by the owner's "About this data" note. The same two texts head the workbook Summary (B2, B5).
  - Move 4 (Promotional ROI) is withdrawn the same way as Move 5: the page section and workbook tab show the owner's notice only, and the Summary shows one line.
  - The Move 2 footnote no longer says "See Move 4 for incremental lift."
  - Moves 1–3 stay, under the note.
  - All wording is the owner's, verbatim (chat review of 2026-12-12). The exception is the Summary line "Withdrawn until version 2.0 of the data model (see Promotional ROI tab).", which follows the owner's Move 5 pattern.
- **Why.** A generator read (`cinderhaven-data-platform/generation/`) found that none of Moves 1–4 rests on inputs that respond to each other:
  - Promotions are random draws (`seed_shared.py:221-247`): retailer, SKU, weeks, and a cost of $200–5,000.
  - Scan sales never respond to a promotion. `seed_scan_data.py` has no reference to promotions.
  - Deductions are random types and amounts on random orders (`seed_retailer.py:417-468`).
  - So Move 4's incremental revenue is noise around the baseline, and Move 2's and Move 3's dollar figures describe generator settings.
- **What stays.** `pipeline/move4_promo_roi.py` and `results_promo_roi` are unchanged, so `data/results.db` and its golden SHA do not move. `promo_roi_chart`, `promo_callout_card`, `get_promo_roi`, the promo ROI callbacks and the pin store were removed as dead; git history keeps them for v2.0.
- **Do not** restore the "leakage found" headline or a Move 4 figure before v2.0 data exists in which promotions move sales and billbacks sit on promoted units (realism plan U9, A4.13).
- **Open (owner):** the 8 live blog posts that quote these figures (chat-review/POSTS.md); edlp-vs-high-low-pricing to come off the blog listing (ruled 2026-12-12, not yet done; website repo); the Move 1 "revenue" wording pass.

### 2026-12-24 — Trade is never counted twice (Claude, for owner review)

**Decision:** Move 5's actual trade leaves out a billback the platform marks as inside the trade allowance.

**Why:** In the rebuilt world a promo billback is one part of its payment's trade allowance (platform U11, ruling 20261223-2316), so adding the two counts trade twice. Today's production still has billbacks on top of the allowance, so today's figures must not move. The code reads the platform's own flag, `int_all_deductions.inside_trade_allowance`, through `to_jsonb`: missing or false, every row counts as before; true, the row is left out. No switch to remember on go-live day.

**Scope:** `pipeline/move5_accrual.py`. Move 3 is unchanged: it flags only billbacks that match nothing, or match twice, so it already expects right ones. tests.yml now installs DuckDB, so the 34 offline SQL tests that were skipped on GitHub can run there; DuckDB is an in-memory test library and no app dependency.

## Reversed / Superseded

When a decision is overturned:
1. Strike through the original entry above (don't delete)
2. Add a new entry below with the replacement decision
3. Note the link in both directions

---

## Known Defects (dormant)

### ~~2026-08-06 — Dormant defect: Dash "Trailing 52 weeks" / "trailing-12-month" window footnotes (DO NOT fix now)~~ *(RESOLVED 2026-08-06 — fixed in the dedicated pass it called for; see "Derive trailing-window footnote spans from pipeline output" under Architecture & Pipeline)*
- **Resolved:** The dedicated fix this entry deferred has now landed. `app/layout.py` derives the Move 1/2 week span (from `results_net_revenue_window`, written by `pipeline/move1_net_revenue.py`) and the Move 5 month span (from `len(results_accrual)`), omitting the span when unavailable. `tests/test_window_labels.py` locks the behavior. The rendered text is byte-identical for the canonical data (52 weeks / 12 months) so screenshots did not change; only the `results.db` SHA golden moved and was updated deliberately. The trigger conditions below (reseed / window change) are now handled automatically — kept here as history.
- ~~**Decision:** Leave the hardcoded trailing-window labels in the Dash dashboard as-is for now; fix them in a dedicated pass, not as a drive-by.~~
- **Why (history):** `app/layout.py:208` rendered the Move 1 footnote "Trailing 52 weeks." and `app/layout.py:470` rendered "Accrued trade spend: trailing-12-month scan revenue × structural...". Both were **hardcoded strings that assert a data-dependent span independent of the data** — the exact defect class the Meridian dry run caught in `trade-spend-data-diagnostic/warehouse_adapter.py` (fixed in that repo's commit 4e2a6d9: labels clamp to actual coverage + honor config). They were **correct** only because the Dash app runs on the fixed canonical Cinderhaven dataset, which genuinely spans 52 weeks / 12 months; the correctness was an accident of the current data, not a computed fact. (A third instance — Move 2's "trailing 52 weeks, as computed in Move 1" at `app/layout.py:272` — was the same defect and was fixed in the same pass.)
  - The **client-mode adapter was unaffected**: `client_mode.py` derives its window label from `basis.window_label` + `as_of_date` (config), pinned by `tests/test_client_mode.py::test_window_label_and_as_of_track_config_not_hardcoded`.
- **Trigger that unmasked it (now handled):** any **data reseed** of the Cinderhaven platform, or any **window/config change** making the actual trailing coverage ≠ 52 weeks / 12 months. The label now recomputes from the pipeline output, so divergence self-corrects instead of silently misstating.
- **Also resolved:** The same defect class in the Excel workbook (`workbook/tab_net_revenue.py`, `tab_efficiency.py`, `tab_accrual.py`, `tab_summary.py`) was fixed in the same session via `workbook/windows.py` + `tests/test_workbook.py` window-label tests. See the resolution entry's "Follow-up landed" note under Architecture & Pipeline.
