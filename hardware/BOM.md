# Bill of materials

Quantities are for one robot. **Check the kits first and buy only the shortfall.** Included parts are listed separately for assembly, not as extra purchases. See [power requirements](POWER.md) and [printed parts](PRINTING.md).

Buy **five arm servos total, two DDSM210 motor wheels and one of each HAT**. Both cameras are meant to plug straight into the Pi. That is not yet proven to stay inside the Pi's 1.6 A USB limit, so a powered hub stays on the list as a fallback.

The solder-free harness uses one input, a fused lead, two pre-made switch leads and a parallel Y. Check **metal contact** gender, wire gauge, tab thickness and space for boots before ordering. The harness has no low-voltage cutoff. Marketplace listings are sourcing candidates, not qualified assemblies. See [bench operation](docs/OPERATION.md).

## Purchased

| Item | Qty | Use / notes | Source |
|---|---:|---|---|
| **Raspberry Pi 5, 4 GB** | 1 | Local cameras, communications, control. Orbbec asks for 4 GB or more on a Pi 5 host. 85×56 mm PCB, normal GPIO HAT stack, powered by the HAT through the GPIO header; nothing in its USB-C port. | [The Pi Hut](https://thepihut.com/products/raspberry-pi-5) |
| **Raspberry Pi Active Cooler** | 1 | Pi 5 cooler, about 10.5–12.5 mm above the Pi board by a scaled drawing. Raspberry Pi states a HAT fits above it on 16 mm GPIO extenders. The dual-HAT layout uses a 20 mm gap between the Pi top and lower HAT PCB bottom. Gauge the seated coupler and cooler; do not rely on nominal standoff length. | [The Pi Hut](https://thepihut.com/products/active-cooler-for-raspberry-pi-5) |
| **Raspberry Pi microSD card, 64 GB A2, Pi OS pre-installed** | 1 | 64-bit Pi OS | [The Pi Hut](https://thepihut.com/products/noobs-preinstalled-sd-card) |
| **Waveshare IMX335 5MP USB Camera (B), SKU 26719** | 1 | Wrist camera, 25 × 24 mm PCB, fixed focus, 175° listed FOV, USB 2.0, 5 V. Use the custom PETG holder for **B**, not A or C. | [Buy at Waveshare](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) · [mount](docs/WRIST_CAMERA.md) |
| **Orbbec Gemini 335** | 1 | Main RGB-D camera. 90 × 25 × 30 mm, 97 g, USB-C (USB 3.0 and 2.0). Rear 2 × M3 at 45 mm, **3 mm maximum screw insertion**, 0.4 N·m. | [product](https://www.orbbec.com/products/stereo-vision-camera/gemini-335/), [datasheet](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini%20330%20series%20Datasheet-V1.8.pdf) |
| Right-angle USB-C to USB-A 3.x data cable, 50 cm, compact non-locking plugs | 1, part not chosen | Gemini → Pi USB 3 port. No cable was found with a published right-angle plug depth of 11 mm or less: measure the plug before buying. A full-size right-angle plug (20 mm boot) clears the wheel reservation but can foul the shell and front panel in CAD, and Orbbec's 3D model puts the socket on the camera's left end, centred in height, about 18 mm behind the face; the plug envelope in `tools/validate_gemini.py` is centred 16 mm behind, so re-run those checks at 18 mm before choosing a cable. The USB-A end can be straight if its plug body ends within about 28 mm of the port (see the harness in [electronics](docs/ELECTRONICS.md)). Route about 300 mm, plus slack to lift the shell 60 mm with it connected. | [Gemini mount](docs/GEMINI_MOUNT.md) |
| **Feetech STS3215 or Waveshare ST3215**, 12 V 1:345, horn, screws and lead | 5 | Compatible alternatives for shoulder lift, elbow, wrist flex, wrist roll and gripper (IDs 1–5). Choose the 30 kg·cm 12 V variant, not 7.4 V or HS. Use the five included leads: one from H2 to the shoulder and four between servos. No extra cable pack needed. | [Feetech STS3215](https://www.robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215) · [Waveshare ST3215 22414](https://www.waveshare.com/st3215-servo.htm?sku=22414) |
| **Waveshare DDSM210** direct-drive hub motor, SKU 26620 | 2 | Includes tyre, encoder and driver; 260 g each, 11–22 V. One ZH1.5 four-pin motor lead per wheel; check supplied length and polarity. | [Buy DDSM210](https://www.waveshare.com/ddsm210.htm) · [motor, drawing and STEP](https://www.waveshare.com/wiki/DDSM210) |
| **Waveshare Bus Servo Driver HAT (A)**, SKU 27577 | 1 | Lower board, 65×57 mm, 58×49 mm mounting centres, Ø3 mm holes. Direct USB, H2 feeds arm IDs 1–5, H3 unused. Its regulator alone powers the Pi. Y branch 1 into XT60. Full 5 V board rating unqualified. | [Buy servo HAT](https://www.waveshare.com/bus-servo-driver-hat-a.htm) · [wiki](https://www.waveshare.com/wiki/Bus_Servo_Driver_HAT_(A)) · [schematic](https://files.waveshare.com/wiki/Bus-Servo-Driver-HAT-(A)/Bus_Servo_Driver_HAT_(A)_Sch.pdf) |
| **Waveshare DDSM Driver HAT (A)**, SKU 27806 | 1 | Upper board, GPIO header unmated. Separate ESP32-USB link, one DDSM210 port per wheel, Y branch 2 into XT60. | [Buy motor HAT](https://www.waveshare.com/ddsm-driver-hat-a.htm) · [board, schematic and STEP](https://www.waveshare.com/wiki/DDSM_Driver_HAT_(A)) |
| Ready-made **3S drone LiPo**, factory XT60, capped balance lead | 1 | Fit candidate: Turnigy 1000 mAh 3S 40C, SKU 9067110024, 11.1 V nominal, 12.6 V full, JST-XH balance plug. At 78 × 33 × 19 mm it is smaller than the 100 × 46 × 21 mm CAD envelope. Check retention and lead reach. Pack protection is unconfirmed; do not run an unprotected pack. UK stock was unavailable when checked. | [HobbyKing UK · Turnigy 3S XT60](https://hobbyking.com/turnigy-1000mah-3s-40c-lipo-pack-xt60.html?countrycode=GB) · [power](POWER.md) |
| External 3S LiPo balance charger with main and balance mates | 1, off robot | Charge the removed pack per manufacturer limits. | [power](POWER.md) |
| **MINI inline fuse holder** F1, Littelfuse **0FHM0001ZXJ** | 1 | Specify a 14 AWG XT60-M → XT60-F lead, fused on positive near the input, negative straight through. The Littelfuse holder needs supplier-fitted ends. The pre-made 30 cm alternative has **unconfirmed blade size**. Before buying, ask whether it takes the regular MINI 029707.5WXNV and check routing. **Do not use its supplied 15 A fuse.** | [Amazon UK · pre-made XT60 lead, verify MINI first](https://www.amazon.co.uk/Be-Your-Mind-Extension-Connector/dp/B0D1413Z5Q) · [DigiKey UK · MINI holder only](https://www.digikey.co.uk/en/products/detail/littelfuse-commercial-vehicle-products/0FHM0001ZXJ/2004060) · [UK harness quote](https://www.leotronics.co.uk/cable-assemblies/custom-cable-assemblies/) |
| **MINI blade fuse** F1, Littelfuse **029707.5WXNV**, 7.5 A, 32 V DC | 2 (one spare) | Regular MINI, not low-profile MINI, Micro or full-size ATO. Provisional rating: confirm fault interruption, wire protection and inrush. Include separate prewired Y-branch protection if F1 cannot protect each leg. | [DigiKey UK · 297 series](https://www.digikey.co.uk/en/products/detail/littelfuse-inc/029707-5WXNV/146586) · [qualification](POWER.md) |
| **Round DPST rocker** S1, Bulgin / Arcolectric **R13244AAAA** | 1 | Black, maintained ON/OFF, Ø20.2 mm keyed snap-in. Four ¼″ quick-connect tabs per distributors. One pole per polarity. Require direct fit of all four insulated receptacles; confirm thickness and boot clearance before ordering. | [RS UK 533-2986](https://uk.rs-online.com/web/p/rocker-switches/5332986) · [DigiKey](https://www.digikey.com/en/products/detail/bulgin/R13244AAAA/9598467) · [fit checks](docs/REAR_CONTROLS.md) |
| **XT60-M to F2 spades**, pre-made input lead | 1 | Pins mate directly with the XT60-F output of the F1 fuse lead. Two insulated ¼″ female spades plug onto separate rocker poles. 14 AWG, 1 ft candidate. Confirm the listed 0.5 × 6.35 mm terminals accept the actual blades and load. | [eBay UK · male XT60](https://www.ebay.co.uk/itm/227027243743) |
| **XT60-F to F2 spades**, pre-made output lead | 1 | Sockets feed Y. Two insulated ¼″ female spades plug directly onto the corresponding outputs. Same 14 AWG, 1 ft and terminal checks. No splice or tab converters. | [eBay UK · female XT60](https://www.ebay.co.uk/itm/276887731167) |
| **XT60 parallel Y**, 14 AWG | 1 | Select **1 male to 2 female**, not series or a battery combiner. One output per HAT. Check actual contacts, protection and reach; lower plug needs a short side exit, not a forced straight boot. | [eBay UK · 135 mm candidate](https://www.ebay.co.uk/itm/194041021050) · [plug limits](docs/DDSM_STACK.md) |
| **Pololu Ball Caster #2692** (1" plastic ball, ball bearings) | 1 | Rear support, 29 mm tall, screwed to the underside of the printed caster mount with no spacers. 3 × M3 holes on a Ø14 circle; screws not included. | [Pololu 2692](https://www.pololu.com/product/2692) |
| **Pololu Ball Caster #955** (¾" metal ball) | 1 | Front anti-tip, screwed flat to the floor's underside with no spacers, 1.1 mm clear of the ground. Includes 2 × #2-56 × 7/16" screws and nuts, 15.5 mm apart. | [Pololu 955](https://www.pololu.com/product/955) |
| 20 mm soft keeper tape, retrieval ribbon, balance-lead ties and harness ties | 1 set | Form a loose loop with the 0.7 mm tape. Use insulated ties for strain relief. Use the pack's balance cap and avoid pressure on the pouch. | [assembly](docs/REAR_CONTROLS.md) |
| PETG chalk/graphite for custom parts; PLA+ for the official arm parts | — | See [PRINTING.md](PRINTING.md) | — |

## Hardware

Whole-build totals. Sort **M3 × 6, 8, 12 and 50 mm button heads** by length under the head. Only wheel feet take M3 locknuts. Measure the **KA2.5 × 12** countersunk hub screws including the head. Use the same M2.5 × 10 screws above and below the board stack. No heat-set inserts, washers or extra screws between posts. Check HAT packs first.

| Code | Item | Qty | Use | Source |
|---|---|---:|---|---|
| F-M3x6 | M3 × 6 button head, ISO 7380-1 | 5 | **3** through the rear caster and 1.6 mm disc into nuts. **2** into the [Gemini 335](docs/GEMINI_MOUNT.md); head Ø5.4–5.7 × ≤1.8 mm, no washers, maximum 3 mm camera entry. Never substitute 8 mm here. | [Accu SSB-M3-6-A2](https://www.accu.co.uk/socket-button-screws/8101-SSB-M3-6-A2) |
| F-M3x8 | M3 × 8 button head, ISO 7380-1 | 11 | Into Ø2.5 PETG pilots: shell/panel (4), Gemini arm bases (2), caster legs (3). Into nuts: wrist holder (2). Head ≤Ø5.7 × 1.8 mm. | [Accu SSB-M3-8-A2](https://www.accu.co.uk/socket-button-screws/8102-SSB-M3-8-A2) |
| F-M3x12 | M3 × 12 button head, ISO 7380-1 | 4 | Two up through the floor per wheel mount into F-M3-LOCK. 2 mm hex key. | [Accu SSB-M3-12-A2](https://www.accu.co.uk/socket-button-screws/8104-SSB-M3-12-A2) |
| F-M3x50 | M3 × 50 button head, ISO 7380-1 | 4 | Down through both decks and the chassis. Fit nuts underneath. Check full nut engagement at 47 mm grip. | [Accu SSB-M3-50-A2](https://www.accu.co.uk/socket-button-screws/8115-SSB-M3-50-A2) |
| F-M3-NUT | M3 hex nut, DIN 934, 5.5 mm across flats × 2.4 mm | 9 | Rear ball caster (3), underside of chassis for decks (4), wrist holder (2). Plain full nuts only. | [Accu HPN-M3-A2](https://www.accu.co.uk/hexagon-nuts/7888-HPN-M3-A2) |
| F-M3-LOCK | M3 nylon insert locknut, DIN 985, 5.5 mm across flats × 4 mm | 4 | Wheel feet only. Slide in with metal bearing face down, nylon end up. | [Accu HNN-M3-A2](https://www.accu.co.uk/hexagon-nylon-locking-nuts/7944-HNN-M3-A2) |
| F-M25x10 | M2.5 × 10 socket cap screw DIN 912, head ≤Ø4.5 × 2.5 mm | 8 | **Check kits first.** Four up through deck and Pi, four down through DDSM board. Upper posts need ≥9 mm usable thread. Gauge pack and roof clearance. | [Accu SSCF-M2.5-10-A2](https://www.accu.co.uk/metric-cap-head-screws/3806-SSCF-M2-5-10-A2) |
| F-HAT-POST | M2.5 male–female hex standoff, 20 mm body + 6 mm stud | 4 | **Check kits first.** These go above the supplied female–female posts. Check ≤5 mm across flats, ≥9 mm female depth and PCB isolation. | [Vital Parts HMF-M2.5-20-S5-NPB](https://www.vital-parts.co.uk/threaded-hex-standoffs-male-female/11325-hmf-m25-20-s5-npb) |
| F-HUB | KA2.5 × 12 mm countersunk self-tapping screw, 90°, pointed | 6 | Three per [recessed DDSM210 mount](docs/WHEEL_LINERS.md). Match the Waveshare model (head Ø3.68 × 1.2 mm, point 3 mm). Check 5 mm projection including point. Not M2.5 machine screws. | [Waveshare Suspension B CAD reference](https://www.waveshare.com/wiki/UGV_Suspension_(B)) |
| F-WRIST-M2 | M2 × 8 socket cap screw, head ≤ Ø3.8 mm | 4 | Fit the IMX335-B flush against the [wrist frame](docs/WRIST_CAMERA.md). No pads or spacers. | [Accu SSCF-M2-8-A4](https://www.accu.co.uk/metric-cap-head-screws/3954-SSCF-M2-8-A4) |

## Included hardware

Use these from the kits. Quantities below are installation counts, not order quantities.

| Code | Item | Qty | Use | Source |
|---|---|---:|---|---|
| F-PI-POST | M2.5 × 20 mm female–female hex post, 5 mm across flats | 4 | Included with the builder's Waveshare boards. Use one set between Pi and Bus Servo HAT. Check ≥5 mm usable thread at each end. | [Waveshare kit](https://www.waveshare.com/bus-servo-driver-hat-a.htm) |
| F-PI-HAT | 2×20 stacking header | 1 | Supplied with the lower HAT. Check seating at 20 mm. Leave the DDSM header unused. | [Bus Servo Driver HAT](https://www.waveshare.com/bus-servo-driver-hat-a.htm) |
| F-955 | #2-56 × 7/16" screws and nuts | 2 each | Supplied with front caster #955. Nuts on top of floor; check thread reach. Omit both kit spacers. | [Pololu #955](https://www.pololu.com/product/955) |
| F-SERVO | Servo and horn screws | 5 sets | Supplied with the five servos, including the shoulder fasteners. Confirm the accessory bags are present. | Servo kits |

## Included accessories

| Item | Qty | Use / notes | Source |
|---|---:|---|---|
| IMX335-B supplied USB data cable | 1, supplied with the camera | Check length, strain relief, joint travel and flex life before use. | [notes](docs/WRIST_CAMERA.md) |

## Optional purchases

| Item | Qty | Use / notes | Source |
|---|---:|---|---|
| Short USB-A to USB-C data cable | 0–2 replacements | Both the [Bus Servo HAT](https://www.waveshare.com/bus-servo-driver-hat-a.htm) and [DDSM HAT](https://www.waveshare.com/ddsm-driver-hat-a.htm) include a USB cable. Use one per board. Replace only cables that fail fit or data checks. The modelled upper USB-C boot overlaps the rear switch allowance. Check clearance with the insulated terminals, route lengths and VBUS isolation. | [The Pi Hut, 15 cm option](https://thepihut.com/products/usb-a-to-usb-c-cable-1m) |
| **Externally powered USB 3 hub**, regulated 5 V input | 0 intended / 1 contingent | Fallback only, if both cameras cannot run directly from the Pi; ≥1.5 A Gemini port, ≥2.5 A total, no upstream backfeed. No hub is selected or packaged. | [POWER.md](POWER.md) |
| Regulated 12 V DC supply and XT60-F adapter | Optional | Current-limited bench supply with protected lead. For compatible posts choose 4 mm banana plugs to XT60 female sockets. Plug in **instead of** the battery. | [eBay UK · adapter](https://www.ebay.co.uk/itm/267005353808) · [operation](docs/OPERATION.md) |

## Fastener selection

The four upper posts clamp the lower HAT and carry the DDSM board. No printed adapter or extra screws between posts. The Pi sits on the deck's integral seats. All stack threads are M2.5 × 0.45. Check electrical isolation, bearing lands and engagement before powering. See [wheel assembly](docs/WHEEL_LINERS.md) and the [stack schedule](docs/DDSM_STACK.md).
