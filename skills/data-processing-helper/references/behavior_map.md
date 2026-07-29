# Behavior → Event map — TEMPLATE (fill with your own event IDs)

> This is a **generic, sanitised template**. The event IDs below are **placeholders**
> (`<...>`) — replace them with your product's real event dictionary and keep this file
> outside `SKILL.md`. The skill reads it at Step 3/4 to self-map a behavior → event_id when
> the PO does not specify one. **Always check app-version + snapshot date** (event IDs often
> change by version). Treat this map as versioned and evolving.

| Behavior | Key event_id(s) (placeholder) | Note |
|---|---|---|
| Create account | `<create_account>` | registration / upgrade by phone number |
| Complete identity verification | start `<idv_start>` · end `<idv_end>` (result = success) | support: doc scan, chip/NFC submit, ID validation |
| Bank linking | load list `<bank_list>` · success `<bank_success>` · confirm `<bank_confirm>` | direct vs full flows |
| Access Home | load full home `<home_full>` · load home `<home_load>` | metadata version new/old |
| Explore services from Home | shortcut `<home_shortcut>` · highlight zone `<home_highlight>` · merchant zone `<home_merchant>` | metadata: profile_id/name, position |
| Search a service | click search `<search_click>` | support: click bar, submit, load result |
| Explore promotions | popup `<promo_popup>` · banner `<promo_banner>` · campaign `<promo_campaign>` | metadata: product_line, screen, order |
| Engage ads | ads banner `<ads_banner>` · "see all" `<ads_seeall>` | use display event as exposure denominator |
| Claim promotion / voucher | confirm popup `<voucher_confirm>` · claim `<voucher_claim>` · redeem-with-points `<voucher_points>` | |
| Check-in / Loyalty hub | check-in `<checkin>` · loyalty home `<loyalty_home>` · task `<loyalty_task>` | |
| Play loyalty game | load game `<game_load>` · start earning `<game_start>` | |
| Redeem loyalty reward | success `<reward_success>` | support: redeem-now, load success popup |
| Add money to wallet | top-up `<topup>` · choose source of fund `<topup_sof>` | |
| Transfer money | result page `<transfer_result>` | |
| Explore financial products | load hub `<fs_hub>`; per-product loads `<fs_product_*>` | status metadata per product |
| Complete FS registration | success `<fs_register>` | package_code = full/basic |
| Make QR payment | result success `<qr_success>` | support: scan QR, tap "Pay" |
| Quick Pay | initiate `<quickpay_init>` | starting point to measure submit/success |
| **Checkout** (funnel) | load `<checkout_load_*>` · confirm `<checkout_confirm_*>` · view promo `<checkout_promo>` · apply promo `<checkout_apply>` · select SoF `<checkout_sof>` | app-version sensitive |
| Notification | push in-app `<noti_push_in>` / out-app `<noti_push_out>` · touch in `<noti_touch_in>` / out `<noti_touch_out>` | receive = exposure, touch = response |
| Onboarding | home game `<onb_game>` · new-home component `<onb_component>` · landing `<onb_landing>` | starting population for activation/retention |

> Full definition, rationale, and supporting events belong in **your team's own event
> dictionary** (kept private). When a new mapping is provided, update this table.
