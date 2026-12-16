# Bill of materials · Estimated total: $885.63 USD

December 2026 estimate for one robot, including the charger and filament. **≈** marks a budget allowance rather than a supplier price. The total assumes exact fastener counts and excludes optional purchases, tax and shipping.

Quantities are for one robot. **Check the kits first and buy only the shortfall.** Included parts are listed separately for assembly, not as extra purchases. See [power requirements](POWER.md) and [printed parts](PRINTING.md).

Buy **five arm servos total, two DDSM210 motor wheels and one of each HAT**. Both cameras are meant to plug straight into the Pi. That is not yet proven to stay inside the Pi's 1.6 A USB limit, so a powered hub stays on the list as a fallback.

The solder-free harness uses one input, a fused lead, two pre-made switch leads and a parallel Y. Check **metal contact** gender, wire gauge, tab thickness and space for boots before ordering. The harness has no low-voltage cutoff. Marketplace listings are sourcing candidates, not qualified assemblies. See [bench operation](docs/OPERATION.md).

## Purchased

| Item | Qty | USD each | Use / notes | Source |
|---|---:|---:|---|---|
| **Raspberry Pi 5, 4 GB** | 1 | $110.00 | Local cameras, communications, control. Orbbec asks for 4 GB or more on a Pi 5 host. 85×56 mm PCB, normal GPIO HAT stack, powered by the HAT through the GPIO header; nothing in its USB-C port. | [CanaKit](https://www.canakit.com/raspberry-pi-5-4gb.html) · [The Pi Hut](https://thepihut.com/products/raspberry-pi-5) |
| **Raspberry Pi Active Cooler** | 1 | $9.99 | Pi 5 cooler, about 10.5–12.5 mm above the Pi board by a scaled drawing. Raspberry Pi states a HAT fits above it on 16 mm GPIO extenders. The dual-HAT layout uses a 20 mm gap between the Pi top and lower HAT PCB bottom. Gauge the seated coupler and cooler; do not rely on nominal standoff length. | [Micro Center](https://www.microcenter.com/product/671930/raspberry-pi-5-active-cooler) · [The Pi Hut](https://thepihut.com/products/active-cooler-for-raspberry-pi-5) |
| **Raspberry Pi microSD card, 64 GB A2, Pi OS pre-installed** | 1 | $31.95 | 64-bit Pi OS | [PiShop US](https://www.pishop.us/product/official-raspberry-pi-microsd-card-with-raspberry-pi-os-64-bit-64gb/) · [The Pi Hut](https://thepihut.com/products/noobs-preinstalled-sd-card) |
| **Waveshare IMX335 5MP USB Camera (B), SKU 26719** | 1 | $49.99 | Wrist camera, 25 × 24 mm PCB, fixed focus, 175° listed FOV, USB 2.0, 5 V. Use the custom PETG holder for **B**, not A or C. | [Buy at Waveshare](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) · [mount](docs/WRIST_CAMERA.md) |
| **Orbbec Gemini 335** | 1 | $264.00 | Main RGB-D camera. 90 × 25 × 30 mm, 97 g, USB-C (USB 3.0 and 2.0). Rear 2 × M3 at 45 mm, **3 mm maximum screw insertion**, 0.4 N·m. | [Orbbec store](https://store.orbbec.com/products/gemini-335) · [product](https://www.orbbec.com/products/stereo-vision-camera/gemini-335/), [datasheet](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini%20330%20series%20Datasheet-V1.8.pdf) |
| Right-angle USB-C to USB-A 3.x data cable, 50 cm, compact non-locking plugs | 1, part not chosen | ≈$12.00 | Gemini → Pi USB 3 port. No cable was found with a published right-angle plug depth of 11 mm or less: measure the plug before buying. A full-size right-angle plug (20 mm boot) clears the wheel reservation but can foul the shell and front panel in CAD, and Orbbec's 3D model puts the socket on the camera's left end, centred in height, about 18 mm behind the face; `tools/validate_gemini.py` checks both 16 and 18 mm socket depths. Confirm the real cable and the shell fitting path. The USB-A end can be straight if its plug body ends within about 28 mm of the port (see the harness in [electronics](docs/ELECTRONICS.md)). Route about 300 mm, clear of the shell, with service slack at the fixed camera. | [Gemini mount](docs/GEMINI_MOUNT.md) |
| **Feetech STS3215 or Waveshare ST3215**, 12 V 1:345, horn, screws and lead | 5 | $20.63 | Price uses Waveshare SKU 22414. Compatible alternatives for shoulder lift, elbow, wrist flex, wrist roll and gripper (IDs 1–5). Choose the 30 kg·cm 12 V variant, not 7.4 V or HS. Use the five included leads: one from H2 to the shoulder and four between servos. No extra cable pack needed. | [Feetech STS3215](https://www.robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215) · [Waveshare ST3215 22414](https://www.waveshare.com/st3215-servo.htm?sku=22414) |
| **Waveshare DDSM210** direct-drive hub motor, SKU 26620 | 2 | $23.39 | Includes tyre, encoder and driver; 260 g each, 11–22 V. One ZH1.5 four-pin motor lead per wheel; check supplied length and polarity. | [Buy DDSM210](https://www.waveshare.com/ddsm210.htm) · [motor, drawing and STEP](https://www.waveshare.com/wiki/DDSM210) |
| **Waveshare Bus Servo Driver HAT (A)**, SKU 27577 | 1 | $18.99 | Lower board, 65×57 mm, 58×49 mm mounting centres, Ø3 mm holes. Direct USB, H2 feeds arm IDs 1–5, H3 unused. Its regulator alone powers the Pi. Y branch 1 into XT60. Full 5 V board rating unqualified. | [Buy servo HAT](https://www.waveshare.com/bus-servo-driver-hat-a.htm) · [wiki](https://www.waveshare.com/wiki/Bus_Servo_Driver_HAT_(A)) · [schematic](https://files.waveshare.com/wiki/Bus-Servo-Driver-HAT-(A)/Bus_Servo_Driver_HAT_(A)_Sch.pdf) |
| **Waveshare DDSM Driver HAT (A)**, SKU 27806 | 1 | $21.99 | Upper board, GPIO header unmated. Separate ESP32-USB link, one DDSM210 port per wheel, Y branch 2 into XT60. | [Buy motor HAT](https://www.waveshare.com/ddsm-driver-hat-a.htm) · [board, schematic and STEP](https://www.waveshare.com/wiki/DDSM_Driver_HAT_(A)) |
| Ready-made **3S drone LiPo**, factory XT60, capped balance lead | 1 | $10.99 | Fit candidate: Turnigy 1000 mAh 3S 40C, SKU 9067110024, 11.1 V nominal, 12.6 V full, JST-XH balance plug. At 78 × 33 × 19 mm it is smaller than the 100 × 46 × 21 mm CAD envelope. Check retention and lead reach. Pack protection is unconfirmed; do not run an unprotected pack. UK stock was unavailable when checked. | [HobbyKing](https://hobbyking.com/turnigy-1000mah-3s-40c-lipo-pack-xt60.html) · [HobbyKing UK · Turnigy 3S XT60](https://hobbyking.com/turnigy-1000mah-3s-40c-lipo-pack-xt60.html?countrycode=GB) · [power](POWER.md) |
| External 3S LiPo balance charger with main and balance mates | 1, off robot | ≈$60.00 | Charge the removed pack per manufacturer limits. | [Charger examples](https://www.progressiverc.com/collections/lipo-chargers) · [power](POWER.md) |
| **MINI inline fuse holder** F1, Littelfuse **0FHM0001ZXJ** | 1 | ≈$20.00 | Allowance includes fitted ends. Specify a 14 AWG XT60-M → XT60-F lead, fused on positive near the input, negative straight through. The Littelfuse holder needs supplier-fitted ends. The pre-made 30 cm alternative has **unconfirmed blade size**. Before buying, ask whether it takes the regular MINI 029707.5WXNV and check routing. **Do not use its supplied 15 A fuse.** | [Amazon UK · pre-made XT60 lead, verify MINI first](https://www.amazon.co.uk/Be-Your-Mind-Extension-Connector/dp/B0D1413Z5Q) · [DigiKey UK · MINI holder only](https://www.digikey.co.uk/en/products/detail/littelfuse-commercial-vehicle-products/0FHM0001ZXJ/2004060) · [UK harness quote](https://www.leotronics.co.uk/cable-assemblies/custom-cable-assemblies/) |
| **MINI blade fuse** F1, Littelfuse **029707.5WXNV**, 7.5 A, 32 V DC | 2 (one spare) | $0.39 | Regular MINI, not low-profile MINI, Micro or full-size ATO. Provisional rating: confirm fault interruption, wire protection and inrush. Include separate prewired Y-branch protection if F1 cannot protect each leg. | [DigiKey US](https://www.digikey.com/en/products/detail/littelfuse-inc/029707-5WXNV/146586) · [DigiKey UK · 297 series](https://www.digikey.co.uk/en/products/detail/littelfuse-inc/029707-5WXNV/146586) · [qualification](POWER.md) |
| **Round DPST rocker** S1, Bulgin / Arcolectric **R13244AAAA** | 1 | $4.58 | Black, maintained ON/OFF, Ø20.2 mm keyed snap-in. Four ¼″ quick-connect tabs per distributors. One pole per polarity. Require direct fit of all four insulated receptacles; confirm thickness and boot clearance before ordering. | [RS UK 533-2986](https://uk.rs-online.com/web/p/rocker-switches/5332986) · [DigiKey](https://www.digikey.com/en/products/detail/bulgin/R13244AAAA/9598467) · [fit checks](docs/REAR_CONTROLS.md) |
| **XT60-M to F2 spades**, pre-made input lead | 1 | ≈$10.00 | Pins mate directly with the XT60-F output of the F1 fuse lead. Two insulated ¼″ female spades plug onto separate rocker poles. 14 AWG, 1 ft candidate. Confirm the listed 0.5 × 6.35 mm terminals accept the actual blades and load. | [eBay UK · male XT60](https://www.ebay.co.uk/itm/227027243743) |
| **XT60-F to F2 spades**, pre-made output lead | 1 | ≈$10.00 | Sockets feed Y. Two insulated ¼″ female spades plug directly onto the corresponding outputs. Same 14 AWG, 1 ft and terminal checks. No splice or tab converters. | [eBay UK · female XT60](https://www.ebay.co.uk/itm/276887731167) |
| **XT60 parallel Y**, 14 AWG | 1 | ≈$8.00 | Select **1 male to 2 female**, not series or a battery combiner. One output per HAT. Check actual contacts, protection and reach; lower plug needs a short side exit, not a forced straight boot. | [eBay UK · 135 mm candidate](https://www.ebay.co.uk/itm/194041021050) · [plug limits](docs/DDSM_STACK.md) |
| **Pololu Ball Caster #2692** (1" plastic ball, ball bearings) | 1 | $9.95 | Rear support, 29 mm tall, screwed to the underside of the printed caster mount with no spacers. 3 × M3 holes on a Ø14 circle; screws not included. | [Pololu 2692](https://www.pololu.com/product/2692) |
| **Pololu Ball Caster #955** (¾" metal ball) | 1 | $4.49 | Front anti-tip, screwed flat to the floor's underside with no spacers, 1.1 mm clear of the ground. Includes 2 × #2-56 × 7/16" screws and nuts, 15.5 mm apart. | [Pololu 955](https://www.pololu.com/product/955) |
| 20 mm soft keeper tape, retrieval ribbon, balance-lead ties and harness ties | 1 set | ≈$10.00 | Form a loose loop with the 0.7 mm tape. Use insulated ties for strain relief. Use the pack's balance cap and avoid pressure on the pouch. | [assembly](docs/REAR_CONTROLS.md) |
| PETG chalk/graphite for custom parts; PLA+ for the official arm parts | 1 set | ≈$60.00 | Two PETG spools and one PLA+ spool at $20 each, not a measured print yield. See [PRINTING.md](PRINTING.md) | — |

## Hardware

**21 pieces, four purchase lines, ≈$8.00** before applying kit spares or pack rounding. Each drive wheel uses two M3 × 12 through-bolts and two M3 nylon-insert locknuts. The front caster retains its supplied screws and nuts. The pointed **KA2.5 × 12** hub screws include the head in their length and cannot be replaced with machine screws.

Print the four [PCB clips](docs/DDSM_STACK.md) and adjustable battery stop from the [print inventory](PRINTING.md). No threaded board standoffs, deck bolts, washers or inserts. The upper HAT is not mated to GPIO.

**Use spare horn screws first.** The [SO-101 assembly guide](https://huggingface.co/docs/lerobot/so101) calls for M3 × 6 between the printed links and the rotating servo discs. Reserve the full arm set first. [Gauge the spares](fit-check/README.md); reject damaged threads, sharp points, wrong heads or wrong lengths. Order **7 minus the number of suitable spares**, minimum zero. Seven matches leave 14 pieces to buy for the wheels (≈$4.50; build estimate **$882.13**). Never use the short screws for the drive wheels. The headline assumes no spares.

| Code | Item | Qty | USD each | Use | Source |
|---|---|---:|---:|---|---|
| F-M3x6 | M3 × 6 button head, ISO 7380-1 | 7 | ≈$0.50 | **3** rear caster, **2** wrist saddle, **2** [Gemini](docs/GEMINI_MOUNT.md). M3 × 0.5, head Ø5.4–5.7 × ≤1.8 mm. Measure under the head. Only count Gemini spares that pass the [wing gauge](fit-check/Gemini-only.stl) and both actual seats: **3 mm maximum projection**. Reject a 6.2 mm screw in a 3.0 mm seat. | Spare servo horn screws first; [Accu SSB-M3-6-A2](https://www.accu.co.uk/socket-button-screws/8101-SSB-M3-6-A2) for shortfall |
| F-M3x12 | M3 × 12 button head, ISO 7380-1 | 4 | ≈$0.50 | Two up through the floor per wheel mount into F-M3-LOCK. 2 mm hex key. | [Accu SSB-M3-12-A2](https://www.accu.co.uk/socket-button-screws/8104-SSB-M3-12-A2) |
| F-M3-LOCK | M3 nylon insert locknut, DIN 985, 5.5 mm across flats × 4 mm | 4 | ≈$0.25 | Wheel feet only. Slide in with metal bearing face down, nylon end up. | [Accu HNN-M3-A2](https://www.accu.co.uk/hexagon-nylon-locking-nuts/7944-HNN-M3-A2) |
| F-HUB | KA2.5 × 12 mm countersunk self-tapping screw, 90°, pointed | 6 | ≈$0.25 | Three per [recessed DDSM210 mount](docs/WHEEL_LINERS.md). Match the Waveshare model (head Ø3.68 × 1.2 mm, point 3 mm). Check 5 mm projection including point. Not M2.5 machine screws. | [Waveshare Suspension B CAD reference](https://www.waveshare.com/wiki/UGV_Suspension_(B)) |

## Included hardware

Use these from the kits. Quantities below are installation counts, not order quantities.

| Code | Item | Qty | USD each | Use | Source |
|---|---|---:|---:|---|---|
| F-WRIST-M2 | M2 × 8 socket cap screw, head ≤ Ø3.8 mm | 4 | $0.00 | Supplied with the IMX335-B USB camera. Fit the PCB flush against the [wrist frame](docs/WRIST_CAMERA.md). No pads or spacers. | [Waveshare camera kit](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) |
| F-PI-HAT | 2×20 stacking header | 1 | $0.00 | Supplied with the lower HAT. Check seating at 20 mm. Leave the DDSM header unused. | [Bus Servo Driver HAT](https://www.waveshare.com/bus-servo-driver-hat-a.htm) |
| F-955 | #2-56 × 7/16" screws and nuts | 2 each | $0.00 | Supplied with front caster #955. Nuts on top of floor; check thread reach. Omit both kit spacers. | [Pololu #955](https://www.pololu.com/product/955) |
| F-SERVO | Servo and horn screws | 5 sets | $0.00 | Supplied with the five servos, including the shoulder fasteners. Confirm the accessory bags are present. | Servo kits |

## Included accessories

| Item | Qty | USD each | Use / notes | Source |
|---|---:|---:|---|---|
| IMX335-B supplied USB data cable | 1, supplied with the camera | $0.00 | Check length, strain relief, joint travel and flex life before use. | [notes](docs/WRIST_CAMERA.md) |

## Optional purchases

| Item | Qty | USD each | Use / notes | Source |
|---|---:|---:|---|---|
| Short USB-A to USB-C data cable | 0–2 replacements | ≈$6.00 | Both the [Bus Servo HAT](https://www.waveshare.com/bus-servo-driver-hat-a.htm) and [DDSM HAT](https://www.waveshare.com/ddsm-driver-hat-a.htm) include a USB cable. Use one per board. Replace only cables that fail fit or data checks. The modelled upper USB-C boot overlaps the rear switch allowance. Check clearance with the insulated terminals, route lengths and VBUS isolation. | [The Pi Hut, 15 cm option](https://thepihut.com/products/usb-a-to-usb-c-cable-1m) |
| **Externally powered USB 3 hub**, regulated 5 V input | 0 intended / 1 contingent | ≈$35.00 | Fallback only, if both cameras cannot run directly from the Pi; ≥1.5 A Gemini port, ≥2.5 A total, no upstream backfeed. No hub is selected or packaged. | [POWER.md](POWER.md) |
| Regulated 12 V DC supply and XT60-F adapter | Optional | ≈$80.00 | Current-limited bench supply with protected lead. For compatible posts choose 4 mm banana plugs to XT60 female sockets. Plug in **instead of** the battery. | [eBay UK · adapter](https://www.ebay.co.uk/itm/267005353808) · [operation](docs/OPERATION.md) |

## Fastener selection

Keep the supplied stacking header; set aside any included board screws and posts. Check electrical isolation, bearing lands and engagement before powering. See [wheel assembly](docs/WHEEL_LINERS.md) and the [clip installation](docs/DDSM_STACK.md).
