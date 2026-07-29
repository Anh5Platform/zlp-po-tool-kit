# Data Source Catalog — TEMPLATE (fill with your own paths)

> This is a **generic, sanitised template**. Replace every placeholder with your team's
> real (private) paths and keep this file **outside** `SKILL.md` so a PO can update it
> without editing the workflow. The skill reads this file at Step 4 (map data). The PO
> confirms the final path.

Assumes a columnar data lake (e.g. Spark/parquet), optionally field-level encrypted
(decryption handled by the delegated `jupyter-skill`), partitioned by `ym=/ymd=`.

| # | Purpose | Path (placeholder) | Note |
|---|---------|--------------------|------|
| 1 | Backend transaction log | `<warehouse>/transactions/txn_log/ym=/ymd=/*` | payments / transactions |
| 2 | Frontend event log — **Surface A** (embedded) | `<warehouse>/fe_events/surface_a/event_log/ym=/ymd=/*` | event_id prefix **`AA.xxxx.xxx`** |
| 3 | Frontend event log — **Surface B** (standalone) | `<warehouse>/fe_events/surface_b/action_log/ym=/ymd=/*` | event_id prefix **`BB.xxxx.xxx`** |
| 4 | **App-id mapping** | `<warehouse>/mapping/app_id/*` | app_id → app name / type / classification. Used to union & normalise Surface A + B |
| 5 | Identity-verification snapshot | `<warehouse>/users/identity_status/ymd=` | point-in-time: verification status per user + completion time |
| 6 | Checkout FE — Surface B | `<warehouse>/checkout/event_tracking/surface_b/ym=/*` | screen filter as applicable |
| 7 | Checkout FE — Surface A | `<warehouse>/checkout/event_tracking/surface_a/ym=/*` | screen filter as applicable |
| 8 | Paying-users benchmark segment | `<warehouse>/segments/key_metrics/paying_users/` | monthly benchmark — use as denominator / sanity-check |

## Prefix rule (Surface A / Surface B)
- **`AA.` = Surface A** (embedded) · **`BB.` = Surface B** (standalone).
- **Full = the union of both surfaces.** Read both FE sources (event_log `AA.` + action_log
  `BB.`), or both checkout paths, and normalise via the app-id mapping. **Never silently drop one surface.**
- Two FE-log families: a shared `fe_events/{event_log,action_log}` family vs a checkout-specific
  `checkout/event_tracking/{surface_a,surface_b}` family. Use the family that matches the analysis
  scope; the PO confirms when ambiguous.

## Scratch / export
- Temp table convention: `<warehouse>/tmp/<your-user>/<yyyymmdd>_<name>_by_ymd`.
- CSV export: `<warehouse>/export_csv/...` (result pre-aggregated small enough to pull locally).

> Update whenever a new path appears; the skill always reads the latest version of this file.
