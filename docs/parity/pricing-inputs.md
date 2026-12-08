# Pricing inputs: everything that can change what a charge costs

Built 2026-12-07 from the old code (sublytics 0a3a5a6db), read today, not from our earlier documents. Purpose: the list the pairwise pricing runs are drawn from. Vrio's own description is the page "Pricing logic" (docs.vrio.com/docs/pricing-logic), read 2026-12-07; its statements are in the last column. Where it says nothing, the cell is blank. The other Vrio pages it links to (pricing overrides, item variants, custom and shared offer pricing, quantity discount setup, promotions and discounts, shipping logic, tax profile) are not read yet.

"Tested" means run on the local copy with a control. "Read" means traced in code only.

## 1. How one charge's price is built (old system)

1. **Unit price** from the step, adjusted for the item and variation (`Offer_m::update_offer_cycle_price`), or replaced by a signup price override on charge 1 (`Sublyticsbilling.php` 2532 to 2534).
2. **Line price** = unit price × subscription quantity, as a float (`_transaction_id` 3949). Exception: the staff item swap on a waiting charge (§4, N2).
3. **Discounts collected** (`calculate_discount` 7243): sticky dunning (7249), order discount (7259), discount code (7265), quantity discount unless overridden (7284), promotional profile on charge 1 unless overridden (7287), current dunning discount on a retry, which replaces a sticky one (7299).
4. **Discounts applied** in a fixed order (`format_discounts` 7454): promotional (7484), order (7494), dunning (7512), quantity (7530), discount code (7559). Room left = line − floor × quantity (7470); each later discount is cut to the room left; the promotional discount ignores the room. Percentages are taken from what is left or from the original line, by the step's basis switch. Total discount capped at the line (7612).
5. **Shipping**: step shipping × quantity at signup unless a signup shipping amount is posted (2544); on renewals, step shipping, profile and campaign flag (`_campaign_shipping` 3393); shipping-only codes (`format_discount_shipping` 7637).
6. **Tax** (`calculate_tax` 12337): posted amount; else tax connection; else the merchant account's rate when the shipping state is the account's state; else the campaign's tax profile. Shipping taxed when company setting 6 is on (12354). On renewals tax is worked out at process time (4007).
7. **Settlement**: customer balance and gift cards reduce the total due (`apply_balance` 6842, `apply_gift_cards` 6912).

## 2. Paths that price a charge

The same two functions are called from 13 places, each assembling its own inputs. A setting can therefore price differently by path.

| Path | Where | Line total passed | Cart passed (for cart-level codes) | Dunning |
|---|---|---|---|---|
| Cart preview (three builders) | `CartUtil.php` 309, 1173, 1946 | worked out in the cart | the cart | none |
| Signup validation | `_validate_order_offers` 3246 | own check | | |
| Shipping profile thresholds | `_campaign_shipping` 3415 | unit × quantity, charge 1 discounts | yes | none |
| Signup processing | `_process_transaction_new` 3516, 3552 | unit × quantity | yes | none |
| Group processing | `process_group` 3766 | unit × quantity | yes | none |
| Charge created | `_transaction_id` 3961 | unit × quantity | charge 1: all lines priced above 0; renewals: this line only | as passed |
| Renewal and retry scheduled | `schedule_transaction` 5469, 5481, 5691 | via `_transaction_id` | | 5691 passes current and sticky; 5469 and 5481 pass none |
| Offer swap | `swap_order_offer` 9548 | via `_transaction_id` | | worked out as a success (DEF-030) |
| Subscription item swap | `swap_order_offer_item` 9637 | via `_transaction_id` | | as a success (DEF-030) |
| Waiting-charge item swap (staff) | `swap_transaction_item` 9709, 9718 | **unit only** | none | the charge's own |
| Staff price edit | `controllers/Transaction.php` 2032 | as typed | | |

## 3. Inputs

| # | Input | Set where | Code | What it does | Couples with | Our rows | Status | Vrio doc says |
|---|---|---|---|---|---|---|---|---|
| P1 | Step price | offer step | `Offer_m` 398; column is `float` | unit price; 0.00 counts as unset when a variation is chosen | P2, P3, P4, P6, L1 | 031 | tested (DEF-021) | custom offer, no variations: step price used |
| P2 | Step price for a variation | offer step, per variation | `Offer_m::offer_cycle_variation_price` 527; `decimal(10,2)` | replaces the step price when set; a typed 0.00 counts as set | P1 | 031 | tested | first in the custom-offer order |
| P3 | Variation's own price | item variation | `Offer_m` 398 | used only when the step price is 0 or empty | P1 | 031 | tested | not in the custom-offer order (doc goes step-variation, step, item) |
| P4 | Item price | item | `Offer_m` 398 | last fallback | P1, P3 | 031 | read | last in both orders |
| P5 | Shared-offer (dynamic item) chain | offer item prices | `Offer_m` 376 to 391 | offer item variation, variation, offer item, item | P10 | 032 | read | four levels; the page's prose and its flow chart differ |
| P6 | Signup price override | API `order_offer_price`, admin field | 2532 to 2534 | charge 1 only; sets a flag on the subscription for good | D1, D5, D9, P7 | 030 | read | first purchase only; renewals use normal pricing |
| P7 | Upsell parent price | offer setting | 2532 | an offer priced from its parent never counts as overridden | P6 | 030 | read | |
| P8 | Staff price edit on a waiting charge | charge screen | `Transaction.php` 2032 | floor compared without quantity | L1 | 035, 045 | read (DEF-023, DEF-026) | |
| P9 | Vrio billing its own merchants | `admin` host | 5640 | renewal price = last charge's price | | PAR-PAY rows | read | |
| P10 | Quantity | subscription | 3949 | multiplies the unit price; also multiplies flat discounts, promotional amounts and the floor | D1, D5, D6, L1, S1 | 029, 035, 038 | partly tested | bulk pricing carries forward while quantity stays the same |
| P11 | Override initial item or variation | API | 2626, 2698 | charge 1 on another item | P1 to P4 | none found | not covered | |
| D1 | Promotional profile | promotions | 7287, 7484; `check_offer_cycle_promotion` 7736 | charge 1 only; first active profile that matches; a profile with no offers matches every offer; amount × quantity; ignores the floor | P6, P10, L1 | 034, PAR-CAT-014 to 017 | read (DEF-022) | listed, not explained |
| D2 | Order discount (%) | order (all its subscriptions) | 482, 7259, 7494 | every charge; not recorded on the charge (DEF-079) | L2 | 040 | read | |
| D3 | Dunning discount (%) | dunning profile | 7299, 7512 | on retries; replaces a sticky one | D4 | 039 | tested | |
| D4 | Sticky dunning discount | dunning profile | 7249 | carries to later charges after a recovery | D3 | 039 | tested (design gap) | applies to future charges once recovered |
| D5 | Quantity discount | step or item profile | 7284, 7530; `check_offer_quantity_discount` 5897 | step 1 only; % or flat × quantity; quantity counted per line or per cart (company setting 1) | P6, P10, D9 | 038 | tested (DEF-024) | after item and variation pricing, before overrides |
| D11 | Quantity restriction | quantity discount profile (`quantity_discount_restrict`) | signup validation | a restricting profile on the step refuses any other quantity at signup ("Quantity of 1 not allowed for offer 20", `order_offer_quantity_invalid`) | D5, P10 | G2 run | tested (2026-12-07) | |
| D6 | Discount code | campaign or API | 7265, 7559 | %, flat × quantity, or cart-level flat split across lines; per-charge, recurring or final | D9, D10, cart lines | 036, 037 | read | listed, not explained |
| D7 | Shipping-only code | discount code | 7637 | reduces shipping only | S1, S3 | 043 | read | |
| D8 | Referral reward discount | `referral_token` | 2547 | used when no other code | D6 | PAR-ORD-001 | read | |
| D9 | Discounts stored only | company setting 1 | `discount_store_only` 7713 | product type 4 or an override: code recorded, not applied | P6, D6 | PAR-TEN | read | |
| D10 | "No discounts" on the offer | offer | | blocks codes only | D1 to D6 | 047 | read (DEF-027) | |
| L1 | Price floor | step | 7470; `Transaction.php` 2032 | per unit × quantity; the promotional discount ignores it | D1 to D6, P8, P10 | 034, 035 | read | |
| L2 | Percentage basis | step | 7454 onward | each % from what is left, or from the original line | D2, D3, D5, D6 | 033 | read | |
| L3 | Rounding and storage | | throughout | each discount rounded to cents as taken; line price is a float; step price column is float | everything | DEF money columns | read | |
| S1 | Step shipping | step | 2544, 3393 | × quantity at signup; on renewals only with the campaign flag | P10, S4 | 041 | tested (DEF-025) | |
| S2 | Signup shipping amount | API `order_offer_shipping` | 2544 | charge 1 only, not × quantity | S1 | 030 | read | |
| S3 | Shipping profile and thresholds | campaign | 3393, 3415 | thresholds use charge 1 discounts | D1 to D7 | 042, PAR-CAT-019 to 023 | read (DEF-065) | |
| S4 | Campaign recurring-shipping flag | campaign | 3406 | gates renewal shipping × quantity | S1 | 041 | tested | |
| S5 | Posted shipping price | API `order_shipping` | 6812 | replaces the profile tier's price for that call | S3 | none | read | |
| T1 | Posted tax | API `order_tax` | 12339 | used as is | | PAR-ORD-007 | read (design gap) | |
| T2 | Tax connection | campaign | 12360 | outside service | | PAR-PAY rows | read | |
| T3 | Merchant account rate | gateway account | 12371 | used when shipping state = account's state, so routing changes tax | routing | PAR-PAY-038 | read (DEF-057) | |
| T4 | Campaign tax profile | campaign | 12384 | rate by state and country | | PAR-PAY-038 | read | |
| T5 | Tax on shipping | company setting 6 | 12354 | adds shipping to the taxed amount | S1 to S4 | PAR-TEN | read | |
| B1 | Customer balance | customer | 6842, 6088 | spread across lines by weight | T1 to T5 | 044 | read | |
| B2 | Gift cards | checkout | 6912 | spread across lines | | 046 | read | |
| C1 | Currency | offer, API | `_convert_currency` | offers priced per currency; USD copies for reports | P6 | PAR-OFF-029 to 031 | read | no automatic conversion; one offer per currency; API override can convert charge 1 |
| H1 | Host-specific branches | host name | 7571; 5640 | `hemper`, `local`, `crm`, `everything420` split cart-level flat codes by subtotal; `demo`, `staging` count as `crm` | D6, P9 | DEF-058 family | read | |

39 inputs (D11 found in the G2 run, S5 while preparing G6). My earlier guess of 25 to 30 was low.

## 4. New readings from today (code only, to confirm)

- **N1 Flat quantity discounts are multiplied by the quantity** (7537); measured in the PAR-OFF-038 run (flat 20.00, quantity 3, discount 60.00). Open question for Vrio: per unit or per line? A $20 flat "Buy 2 Get 1 Free" profile at quantity 3 takes $60, so every unit becomes free. This explains the $60 off $60 seen in the PAR-OFF-038 run. The promotional amount is multiplied the same way (7486). Whether merchants mean per unit or per line is not stated anywhere in the screens read so far.
- **N2 Staff item swap on a waiting charge prices one unit** (`swap_transaction_item` 9709, 9718; called from `controllers/Transaction.php` 2383). Every other path passes unit × quantity. **Confirmed 2026-12-07 as DEF-078** (`par_pricing_n2.py`): quantity 3, swap 2.00 → 4.00 on the waiting charge gave 4.00; the same swap on the subscription gave 12.00.
- **N3 A retry's dunning discount replaces a sticky one** (7249 then 7299 write the same slot), so a customer with a sticky 10% who hits a 5% retry pays with 5%. Possibly intended; to confirm.
- **N4 The first matching active promotional profile wins** (7736), in load order, and a profile with no offers attached matches every offer.
- **N6 Shipping tiers have no maximum and no working on/off switch** (`load_config_single_last` 343): the highest minimum at or below the total wins; `shipping_profile_config_active` is never read or shown. Measured in the G6 run (tiers stored inactive applied).
- **N5 Demo and staging take a host branch production does not** (`check_subdomain` treats `demo` and `staging` as `crm`, which is in the cart-split list at 7571). Cart-level flat codes tested on Vrio's demo environment split differently from most production tenants. Our local runs must record the host the code sees.

## 5. Where the doc and the code differ

Items 3 and 4 measured 2026-12-07 (G2 run, `pricing-pairs.md` Results).

1. Custom offer with variations: the doc leaves out the variation's own price, and a 0.00 step price is not treated as a price (P1 to P3; tested).
2. Quantity discounts on renewals: the doc says they carry forward; the code applies them on step 1 only (D5; tested).
3. Overrides: the doc says first purchase only; the code agrees for the price but keeps a flag that switches off quantity discounts on every charge and the promotional discount on charge 1 (P6; read).
4. The doc places quantity discounts "before any offer-level overrides"; in the code an override switches them off (P6, D5; read).

## 6. Run plan (proposal; not started)

- **Couplings**: 77 pairs, listed and grouped in `pricing-pairs.md` (the column's 63 plus the 14 discount pairs it missed). Pairs that never meet in the code are not run.
- **Paths**: each pricing pair runs on the charge-created path; pairs involving quantity, cart codes or dunning also run on the paths in §2 that build those inputs differently (preview, swap, staff edit).
- **Each run has a control** that must give the expected baseline price, as in the existing scripts.
- Estimate (rough): 60 to 90 runs, grouped into 10 to 15 scripts by shared setup. Measured count to follow once pairs are listed.
- First: N2 (new candidate), N1 (explains an open observation), then P6 × D5 and P6 × D1 (doc conflict 3 and 4), then the read-only rows with "wrong money" impact.
