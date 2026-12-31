# TidyBot power and harness

**Design only. Do not energise the prototype.** Battery protection, fuse coordination, connector fit, DC switching under load and HAT power paths are not qualified. See [operation](docs/OPERATION.md), [parts and purchase links](BOM.md) and the [wiring contract](power/source-selector.json).

## Physical build: Pi and driver connections

```text
UPS 5 V OUT ──────────────→ Pi 5 USB-C power input
Pi USB-A ── USB data ─────→ lower Bus Servo Driver HAT (A) Type_C1 (SW1 USB)
Pi USB-A ── USB data ─────→ upper DDSM Driver HAT (A) Type_C2 (ESP32-USB)
```

The boards are mechanically stacked. **Neither GPIO header is mated.** No GPIO power or UART link; do not fit a stacking coupler or parallel supplies. USB includes ground and may carry VBUS. The two links do not establish motor power, electrical isolation or safe operation. The UPS output rating under load, cable drop, backfeed and exact motor-board supply wiring require independent verification. Stop on any power warning. Do not infer its cause from the LED alone.

## Level-chassis baseline: one motor-harness input, two loads

The XT60 diagram below describes the baseline driver branches, **not** the UPS wiring or the Pi supply. Never route raw pack or bench voltage to Pi USB-C.

```text
3S pack OR regulated 12 V bench adapter (XT60-F)
                    │ one removable connection behind the hatch
             XT60-M → F1 MINI fuse in positive → XT60-F
                    │
          XT60-M to two female spades
             + ── S1 pole A ── +     both poles operated by one rocker
             − ── S1 pole B ── −
          two female spades to XT60-F
                    │
             XT60-M parallel Y
             ├─ protected XT60-F → Bus Servo Driver HAT (A) → H2 → arm IDs 1–5
             └─ protected XT60-F → DDSM Driver HAT (A) → two DDSM210 hubs
```

M/F means **metal pins/sockets**, not the plastic outline. Verify on both boards and every cable; seller names vary. Leave both GPIO headers unmated. The Y splits one supply between the two drivers; **never connect two sources to the motor harness**. There is no charging circuit or external power socket on the shell.

## Solder-free switch module

Use one [Bulgin R13244AAAA](docs/REAR_CONTROLS.md) and the two pre-made XT60-to-F2 leads in the [BOM](BOM.md). Four insulated female spades push directly onto the four tabs. No cutting, crimping, soldering, splices or size converters.

1. With everything disconnected, meter the bare switch. Identify two separate pairs that close only in ON. Mark them A and B; do not infer pairs from layout. Identify each lead’s polarity from its moulded XT60 markings and a continuity test.
2. Put the two positives on A and the two negatives on B. **Each pole takes one wire from each lead. Putting both wires from the same lead on one pole shorts the supply in ON.** Never parallel poles. Verify full seating and insulated boot clearance without forcing, spreading or trimming terminals.
3. Plug the switch module’s XT60-M directly into the fused lead’s XT60-F. Connect the parallel Y to the switch output. With no boards or sources attached, meter the complete harness. In OFF both input conductors must be open to both outputs. In ON, input positive reaches both output positives and input negative reaches both output negatives. Neither polarity may connect to the other in either position. Removing F1 must open only the positive path to both branches.

## Protection and qualification

- **F1 holder:** specify the covered [Littelfuse 0FHM0001ZXJ](https://www.littelfuse.com/products/fuses-overcurrent-protection/fuse-holders-fuse-blocks-accessories/fuse-holders/in-line-fuse-holders/mini-fhm/0fhm0001zxj) on a preterminated 14 AWG XT60-M → XT60-F lead. The holder alone has no XT60 ends. Have the harness supplier put it in positive immediately after the shared input, with negative straight through. Protect the short unfused section against chafing.
- **F1 fuse:** use a regular [297 series MINI blade](https://www.littelfuse.com/assetdocs/littelfuse-datasheet-297-mini32v?assetguid=42c9dd21-a88e-4328-8e67-2f832444faf1), not low-profile MINI. Littelfuse **029707.5WXNV**, 7.5 A at 32 V DC, is a test candidate, not a load rating. Confirm fault current, interrupt capacity, time/current curve and I²t against the weakest conductor and terminal, including the switch leads. Verify protection of **each** Y leg; specify separate preterminated branch fuses at the split wherever F1 cannot protect the branch. A plain Y provides no protection. Do not upsize a fuse to cure nuisance trips. Protect the bench lead at the supply too.
- **Battery and restart limits:** F1 protects against overcurrent, not over-discharge. The harness has no automatic voltage cutoff or restart lockout. Do not use an unprotected LiPo. With S1 left ON, restoring the source can immediately power both HATs. Switch OFF before connecting a source. OFF removes holding torque but leaves upstream wiring live. Unplug for service.
- **Voltage and current:** the [DDSM210](https://www.waveshare.com/wiki/DDSM210) needs 11–22 V **at the hub**, while the arm sees raw input. A 3S LiPo is 11.1 V nominal and 12.6 V full. Verify the operating range under load, accounting for servo limits, cable drop, sag and braking. The hubs may fall below 11 V before a protected pack cuts out. Two hubs alone can draw 6 A locked at 14.4 V before other loads. Verify inrush, switching, simultaneous motion, stalled loads, far-end voltage and heating. A DC contact rating is not a motor-load test. Qualify regenerative energy handling, especially on a supply that cannot sink current.
- **Pi:** qualify the UPS 5 V output and USB-C cable with dummy loads first. Check voltage at the Pi, ripple, start-up, thermal limits and transient loads. Pi USB budget is 600 mA by default, 1.6 A in high-current mode; test both cameras and both USB data links together or qualify a powered hub. Check VBUS backfeed in all power orders. See [electronics](docs/ELECTRONICS.md) and [stack clearances](docs/DDSM_STACK.md).

Use a protected source emulator and dummy loads first. Nothing here establishes safe motion, runtime or a completed battery build.
