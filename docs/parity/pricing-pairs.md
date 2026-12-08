# Pricing pairs: which inputs to run together

Generated 2026-12-07 from the "Couples with" column of `pricing-inputs.md`, plus the 14 pairs among D1 to D6 that the column left out: in `format_discounts` every discount draws on the same room under the floor (`Sublyticsbilling.php` 7470) and, with the basis switch off, each percentage is taken from what the earlier ones left, so every pair among D1 to D6 interacts.

**78 pairs, 60 already run** (D11, found in the G2 run, adds D5×D11). Couplings that are not inputs: D6 with the other lines in the cart; T3 with routing (which gateway account is chosen); L3 (rounding and float storage) with everything, checked in every run rather than paired.

| Group | Pairs | Run | Pairs (run ones marked with the test) |
|---|---|---|---|
| G1 price sources | 8 | 5 | P1×P11, P1×P2 (031), P1×P3 (031), P1×P4, P11×P2, P11×P3, P11×P4, P3×P4 |
| G2 signup override | 6 | 5 | C1×P6, D1×P6 (G2), D5×P6 (G2), D9×P6 (G2), P1×P6 (G2), P6×P7 (G2) |
| G3 quantity | 6 | 6 | D1×P10, D5×P10 (038), D6×P10, L1×P10, P10×P5, P10×S1 (041) |
| G4 floor and percentage basis | 12 | 11 | D1×L1, D2×L1, D2×L2, D3×L1, D3×L2, D4×L1, D5×L1, D5×L2, D6×L1, D6×L2, L1×P1, L1×P8 |
| G5 discounts together | 25 | 17 | D5×D11, D1×D10, D1×D2, D1×D3, D1×D4, D1×D5, D1×D6, D10×D2, D10×D3, D10×D4, D10×D5, D10×D6, D2×D3, D2×D4, D2×D5, D2×D6, D3×D4 (039), D3×D5, D3×D6, D4×D5, D4×D6, D5×D6, D5×D9, D6×D8, D6×D9 |
| G6 shipping | 14 | 14 | D1×S3, D2×S3, D3×S3, D4×S3, D5×S3, D6×S3, D7×S1, D7×S3, S1×S2, S1×S4 (041), S1×T5, S2×T5, S3×T5, S4×T5 |
| G7 tax and settlement | 5 | 2 | B1×T1, B1×T2, B1×T3, B1×T4, B1×T5 |
| G8 host branches | 2 | 0 | D6×H1, H1×P9 |

## Results
- **G2 signup override, run 2026-12-07** (`tools/oldsys/par_pricing_g2.py`): all 8 cases as read from code. Step 1 at 40.00, quantity 3, quantity discount flat 20 per unit, promotional flat 5 per unit. No override: 120 less 15 promotional and 60 quantity = 45. Override 30.00: 90, flag set, no discounts at all (Vrio's doc says quantity discounts apply before overrides: they do not apply). Override typed equal to the step price (40.00): not an override, 45. Override 30.00 on an offer priced from its upsell parent: no flag, so both discounts apply to the posted 90 (total 15). Renewal after an override: step 2 price × 3 = 45 (the flag's lasting effect on quantity discounts cannot show on step 2 because of DEF-024). Company setting 1 with an override: the code is stored and not applied (0 off); without the override: 9 off; setting off with the override: the code applies (3.00). C1×P6 (currency) not run: the currency path is not read yet.
- **G4/G5 part A, charge 1, run 2026-12-07** (`tools/oldsys/par_pricing_g45a.py`): pairs D1×D5, D1×D6, D5×D6, D1×L1, D5×L1, D6×L1, D5×L2, D6×L2, D1×D10, D5×D10, D6×D10. All six priced cases matched a model of `format_discounts` to the cent (37.80, 39.00, 60.00, 15.00, 75.00, control 0.00). DEF-022 and DEF-027 confirmed. With "no discounts" on, a posted code refuses the whole order. 
- **G4/G5 part B, renewals and retries, run 2026-12-07** (`tools/oldsys/par_pricing_g45b.py`): pairs D2×D3, D2×D4, D2×D6, D3×D6, D4×D6, D2×L1, D3×L1, D2×L2, D3×L2. Every total matched the model (retry 15.84, 18.00, 15.84, 9.00; charge 3 5.70, 6.00, 10.56, 0.00; control 0.00). New: DEF-079 (the order-discount part is not recorded on the charge). The order discount is per order, not per subscription (PAR-OFF-040 corrected, now a design gap).
- **G3 quantity, from earlier runs:** D1×P10 (promotional 5.00 per unit × 3 = 15.00, G2 and G4/G5 A), L1×P10 (floor per unit × 3, G4/G5 A cases c3 and c4), P10×P5 (dynamic item 2.00 × 3 = 6.00, DEF-078 run). Left: D6×P10 (flat code × quantity, cart split).
- **G6 shipping, run 2026-12-07** (`tools/oldsys/par_pricing_g6.py`): pairs D1×S3, D3×S3, D6×S3, D7×S3, S1×S2. All 9 cases as read. DEF-010 confirmed both ways (renewal of 50.00 charged shipping after charge-1 discounts; retry at 40.00 shipped free). DEF-065 confirmed, narrowed to orders below the lowest tier. New DEF-080 (offer-level shipping codes do nothing on profile shipping). Posted signup shipping 7.00 not multiplied by quantity; step shipping 5.00 × 2 = 10.00. Tier on/off flag ignored. Left in G6: D2, D4, D5 × S3; D7×S1; T5 pairs (with tax).
- **G7 tax and balance, run 2026-12-07** (`tools/oldsys/par_pricing_g7.py`): pairs B1×T4, B1×T5, S1×T5, plus the tax sources against each other. All 6 cases as read: profile 10% on 40.00 = 4.00 (shipping not taxed) and 5.00 with company setting 6 (on by default locally); the merchant account's 6% replaced the profile on charge 1 and renewal (DEF-057 confirmed); a posted tax (3.33) is used as is and does not carry to the renewal (PAR-ORD-007); a 20.00 balance did not lower tax (5.00 on 50.00, total 35.00). Renewal tax is 0 when scheduled and set when processed. First run's t3 to t5 ran with setting 6 on through a script error (it restored the setting after t2); corrected and rerun clean. Not runnable locally: T2 (outside tax connection). Left: B1×T1, B1×T2, B1×T3.
- **H2 renewal side, run 2026-12-07** (`tools/oldsys/par_pricing_h2.py`): pairs D4×L1, D10×D2, D10×D3, D10×D4, D2×S3, D4×S3, D5×S3, S4×T5; all 7 cases as read. Sticky and dunning cut to the floor's room (6.00); "no discounts" let order, dunning and sticky through on renewals (DEF-027 widened); step 1's quantity discount made every renewal pay shipping above the free line, and sticky was left out of the threshold (DEF-010 widened); renewal tax 5.50 on 45.00 + 10.00 shipping. Counted now as well: D5×D11 and D6×D9 (run in G2).
- **H1 signup side, run 2026-12-07** (`tools/oldsys/par_pricing_h1.py`): pairs P1×P4, P3×P4, P1×P11, D6×P10, D7×S1, S2×T5, S3×T5, L1×P8. As read except the 10.00 staff edit, which validation refused before the floor replacement (DEF-023 confirmed either way). A 0.00 step with the variation's price left empty billed the item's 15.00; with it stored as 0.00, 0.00 (DEF-021 widened). Overriding the initial item: charge 1 on item 2 at the step price, renewal back on the offer's item. Flat code × 3 = 15.00 on charge 1 and the renewal. Offer-level recurring shipping code: 10.00 off at signup, nothing on the renewal with the campaign flag off (DEF-080 widened). Tax with shipping taxed: 4.70 on posted 7.00 shipping, 5.00 on profile 10.00. Not run: P11×P2, P11×P3 (override item with variations), the cart-level flat split (DEF-011, needs a multi-line cart).

## Remaining (2026-12-07, after G7; checked by hand, not by the table's markers)

- **Run already, under another spelling:** D10×D1, D10×D5, D10×D6 (G4/G5 part A); D5×D11 (G2, the restriction refused quantity 1); D6×D9 (G2 cases f, g, h).
- **Cannot meet in the old code** (nothing to run; the new design must still define them): D1×D3, D1×D4 (promotional is charge 1 only; dunning and sticky apply from charge 2); D3×D5, D4×D5 (quantity discounts apply on step 1 only, DEF-024; dunning and sticky from charge 2).
- **Reachable only through two-step checkout** (`order/doAddProcessOrder` then `order/doProcess`, with the order discount set between): D1×D2, D2×D5. Not run yet.
- **To run, signup side (script H1):** P1×P4, P3×P4 (item price as the last fallback); P1×P11, P11×P2, P11×P3, P11×P4 (overriding the initial item or variation); D6×P10 (flat code × quantity, and the cart-level split across two lines); D7×S1 (offer-level shipping code against step shipping); S2×T5, S3×T5 (tax on posted and profile shipping); L1×P8 (staff price edit against the floor, DEF-023).
- **To run, renewal side (script H2):** D4×L1 (sticky dunning and the floor); D10×D2, D10×D3, D10×D4 ("no discounts" with order, dunning, sticky); D2×S3, D4×S3, D5×S3 (renewal shipping threshold with order discount, sticky, quantity discount); S4×T5 (tax on recurring shipping).
- **Needs code not yet read:** C1×P6 (override and currency).
- **Needs Vrio:** T2 pairs (outside tax connection); G8 (host branches: which tenants run on `hemper`, `everything420`, `crm`, `demo`, `staging`).

## Paths
Pairs that involve quantity (P10), a cart-level code (D6) or dunning (D3, D4) also run on the paths in `pricing-inputs.md` §2 that assemble those inputs differently: cart preview, the swaps and the staff price edit. DEF-078 is the first finding from this.

## Order
1. G2 signup override (doc conflicts 3 and 4; 0 of 6 run).
2. G4 floor and percentage basis, G5 discounts together (12 + 24 pairs; all discount maths; one script each, several pairs per order where the expected values stay separable).
3. G3 quantity, then G6 shipping.
4. G7 tax and settlement (needs tax set up locally: merchant account rate and a campaign tax profile).
5. G1 remaining price sources (P4, P11).
6. G8 host branches: not runnable by changing data; record the host each run sees and ask Vrio which tenants run on those hosts.

Estimate (rough): about 12 scripts. One order can often cover two or three pairs, so fewer than one run per pair.
