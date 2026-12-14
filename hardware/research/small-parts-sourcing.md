# Small parts: where to buy (RS, Digi-Key, Accu, eBay)

**Parts survey only, not a shopping list.** Use the [current BOM](../BOM.md) for all power, harness and drive parts. The specified MINI fuse and holder are listed below; the holder needs supplier-fitted XT60 ends. The surveyed inlet, loose connectors, wheel shims and charging parts do not belong in this build.


Read on 2026-11-18. Prices exclude VAT and are only a guide. Nothing has been bought. Each line says whether it matches the BOM part exactly or is a substitute to check.

Delivery thresholds: RS is free over £60; Digi-Key UK is free over £65 and charges £22 below that; Accu sells single screws with no minimum order.

## Connectors, jack, button and fuse

| BOM item | RS | Digi-Key UK | Match |
|---|---|---|---|
| Amass XT60 male + female | [RS PRO 180-5368 male](https://uk.rs-online.com/web/p/compact-power-connectors/1805368) (10 for £12.74), [180-5369 female](https://uk.rs-online.com/web/p/compact-power-connectors/1805369) (10 for £17.91) | [SparkFun 10474 XT60 male/female pair](https://www.digikey.co.uk/en/products/detail/sparkfun-electronics/10474/8258064), £1.87 per pair, 8,525 in stock | **Digi-Key is the better buy:** it is listed as XT60 and sold as single pairs. RS doesn't call its part XT60 and sells packs of 10. Neither is Amass-branded, so check the fit with the pack's plug |
| Same Sky PJ-005A supply inlet | [259-6436](https://uk.rs-online.com/web/p/dc-power-connectors/2596436), currently unavailable | [PJ-005A](https://www.digikey.co.uk/en/products/detail/same-sky-formerly-cui-devices/PJ-005A/165838), £2.34, 16,642 in stock | **Exact part, Digi-Key.** Its nut and washer are listed as an associated product, [PJ-005X-HDW](https://www.digikey.co.uk/en/products/detail/same-sky-formerly-cui-devices/PJ-005X-HDW/2170691) (£0.69); check whether the jack already comes with them |
| Littelfuse 029707.5WXNV fuse, 7.5 A MINI (2 needed) | [174-0711](https://uk.rs-online.com/web/p/car-fuses/1740711), 50 for £12.10 | [029707.5WXNV](https://www.digikey.co.uk/en/products/detail/littelfuse-inc/029707-5WXNV/146586), £0.29 each, 54,676 in stock | **Exact part. Digi-Key sells singles** |
| Littelfuse 0FHM0001ZXJ inline MINI holder | Not on RS (0FHM0002ZXJ, 12 AWG leads, [170-6112](https://uk.rs-online.com/web/p/fuse-holders/1706112), £7.41) | [0FHM0001ZXJ](https://www.digikey.co.uk/en/products/detail/littelfuse-commercial-vehicle-products/0FHM0001ZXJ/2004060), £7.21, 14,267 in stock | **Exact part, Digi-Key** |

## Wire: eBay, cut lengths

The BOM needs about 0.75 m each of red and black 16 AWG, and 0.3 m of 24 AWG.

| BOM item | eBay listing (UK seller) | Price |
|---|---|---|
| **16 AWG silicone, 1 m red + 1 m black** | [Component-Shop, 1 m red & 1 m black](https://www.ebay.co.uk/itm/232943113931) | **£2.95** for both, 1,151 sold, 99.9% feedback |
| 16 AWG, alternative | [16 AWG red & black, 0.5/1/2/5/10 m options](https://www.ebay.co.uk/itm/204708090870) | £4.25–£11.75 |
| **24 AWG silicone, button to switch** | [Logic RC 24 AWG, 1 m black + 1 m red](https://www.ebay.co.uk/itm/404992509856) (jadlamracing) | **£4.49** |
| 24 AWG, alternative | [Logic RC 24 AWG, 1 m black + 1 m red](https://www.ebay.co.uk/itm/152736186695) (midlandhelicopters) | £4.21 |

## Standoffs

| BOM item | Source | Price | Match |
|---|---|---|---|
| Pi to Bus Servo HAT, M2.5 (F-PI-POST) | Four 20 mm female–female posts supplied with the Waveshare boards | No separate purchase | Check the seated header and thread depth. The deck seats are printed. The four upper posts are [M2.5 male–female, 20 mm body + 6 mm stud](https://www.vital-parts.co.uk/threaded-hex-standoffs-male-female/11325-hmf-m25-20-s5-npb); see [stack schedule](../docs/DDSM_STACK.md). |

## Screws, nuts and inserts

Use the [hardware checklist](../BOM.md#hardware) for the complete order. These are alternative suppliers, not additional parts. Check kit head and standoff sizes first.

Accu sells single screws, with prices falling as quantity rises. Supplier pack sizes are not installation counts.

| BOM code | Qty | Accu listing | Price at that qty |
|---|---:|---|---|
| F-M3x8 M3 × 8 button head (head 5.7 mm) | 15 | [SSB-M3-8-A2](https://www.accu.co.uk/socket-button-screws/8102-SSB-M3-8-A2) | Check at order |
| F-M3x6 M3 × 6 button head | 3 + 2 = 5 | [SSB-M3-6-A2](https://www.accu.co.uk/socket-button-screws/8101-SSB-M3-6-A2) | £0.43 each at 2+ |
| F-M3-NUT M3 hex nut | 13 | [HPN-M3-A2](https://www.accu.co.uk/hexagon-nuts/7888-HPN-M3-A2) | Check at order |
| F-M3x50 M3 × 50 button head | 4 | [SSB-M3-50-A2](https://www.accu.co.uk/socket-button-screws/8115-SSB-M3-50-A2) | Check at order |
| F-M25x10 M2.5 × 10 socket cap | 8 | [SSCF-M2.5-10-A2](https://www.accu.co.uk/metric-cap-head-screws/3806-SSCF-M2-5-10-A2) | Check both HAT kits first |

## Straps, ties and tape (RS)

| Item | RS part | Pack / price |
|---|---|---|
| Cable ties 100 × 2.5 mm | [HellermannTyton T18R, 686-8638](https://uk.rs-online.com/web/p/cable-ties/6868638) | 100 for £3.46 |
| Hook-and-loop straps 150 × 12.5 mm | [HellermannTyton TEXTIE, 216-034](https://uk.rs-online.com/web/p/cable-ties/0216034) | 10 for £9.27 |
| Double-sided foam tape, 12 mm × 3 mm | [RS PRO 567-963](https://uk.rs-online.com/web/p/foam-tapes/0567963) | 10 m for £5.57 |

## eBay alternatives for the other items

UK sellers, read 2026-11-18. Most of these listings offer several sizes or pack sizes under one link, so the price shown is the cheapest option in the listing, not necessarily the size you need. Choose the size, check the price and delivery before buying, and check sizes against the BOM. Brands are mostly unbranded or generic.

| BOM item | eBay listing | Listed price | Notes |
|---|---|---|---|
| XT60 male + female | [Pair male + female XT60, gold plated, with cap, "Amass"](https://www.ebay.co.uk/itm/264567093902) | from £2.99, free delivery | Seller says Amass. Also [AMASS XT60H with cap](https://www.ebay.co.uk/itm/283719073886) (from £2.99, 702+ sold) and [genuine Amass XT60H with insulated caps](https://www.ebay.co.uk/itm/192043665540) (from £4.75). Cheaper than Digi-Key once its delivery is counted |
| 7.5 A MINI blade fuse | [10 × 7.5 A mini blade fuse, 32 V DC](https://www.ebay.co.uk/itm/253030084585) | £3.79 for 10 | Generic, not Littelfuse. Unbranded fuses are less certain to open at their rating: the Littelfuse part is the safer choice for F1 |
| MINI inline fuse holder | [In-line mini blade fuse holder](https://www.ebay.co.uk/itm/402943931078) | from £2.89 | Generic. Check the wire gauge (the BOM uses 14–16 AWG) and the body size against the F1 space in the left side bay |
| Rear button, 12 mm momentary | none suitable found | — | eBay had mostly latching or 25 mm buttons; the Bulgin MAV0120 is not listed. Stay with the RS/Digi-Key Bulgin |
| M3 button head screws (6 and 8 mm) | [Bolt Base M3 A2 button head, ISO 7380](https://www.ebay.co.uk/itm/221299712136) | from about £1.55 per pack | Separate packs; M3 head listed as Ø5.7 × 1.65 mm. Confirm received dimensions and seating. |
| M3 hex nuts | [A2 hex full nuts, DIN 934, M2–M16](https://www.ebay.co.uk/itm/305434480639) | price not read | Same plain nuts for wheel feet, decks, rear caster and wrist. |

Worth noting: Accu also sells on eBay (for example [100 × Accu M3 × 25 countersunk](https://www.ebay.co.uk/itm/406570092610)), but its own site sells single screws, which is cheaper for this BOM.

## Open

- XT60: neither source sells Amass-branded parts. Check that the plug fits the pack's own XT60.
- MAV0120/1D: on back-order at Digi-Key until March 2027. Decide whether to wait or to check the /3D against the CAD.
- Cut tape of the SXH-001T-P0.6 terminals on Digi-Key was not confirmed.
