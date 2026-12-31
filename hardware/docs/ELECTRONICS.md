# Electronics

**Architecture and plan. The populated stack is not qualified for power.** Power ratings and wiring are in [POWER.md](../POWER.md); cameras are in [SENSING.md](../SENSING.md).

## System

- **Raspberry Pi 5, 4 GB**, with the Raspberry Pi Active Cooler. It captures the cameras, talks to the host and drives the servos. Heavy inference runs on an external GPU computer.
- **Waveshare Bus Servo Driver HAT (A)** on standoffs only. Both driver boards connect to the Pi by separate USB cables. Neither GPIO header is mated; the stacking adapter stays out.
- **Direct USB servo mode.** The Pi talks to the servo bus through the HAT's USB port that the schematic labels **Type_C1 → U1 CH343P**, with **SW1 set to USB**, using the TTL ports H2/H3 for DATA and GND. Type_C2 → U2 is the ESP32 programming port and is not used. The GPIO UART, RS485 and the HAT's ESP32 modes are not used. Check the silkscreen on the received board before applying power.
- **One Feetech TTL bus at 1,000,000 baud.** Arm only: IDs 1 shoulder_lift, 2 elbow_flex, 3 wrist_flex, 4 wrist_roll, 5 gripper in position mode (five 12 V 1:345 [Feetech STS3215](https://www.robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215) or [Waveshare ST3215](https://www.waveshare.com/st3215-servo.htm?sku=22414)).
- **Separate wheel controller:** [DDSM Driver HAT (A)](https://www.waveshare.com/wiki/DDSM_Driver_HAT_(A)) above the servo board, mechanically spaced with the upper GPIO header unmated. Pi → ESP32-USB, switch at ESP32; newline-delimited JSON at 115200 baud. Select DDSM210 after every power-up. Use dedicated DDSM210 UART ports, not DDSM115/RS485 or Feetech TTL.
- **Cameras:** the Gemini 335 on a Pi USB 3 port and the Waveshare IMX335-B wrist camera on a USB 2 port; the remaining two ports go to the servo and DDSM HATs. The combined USB allowance exceeds the Pi's limit; see [POWER.md](../POWER.md).
- **Pi power:** UPS 5 V output → Pi USB-C power input. Neither driver supplies the Pi through GPIO.
- **Baseline driver harness only:** one shared XT60 accepts the pack or [bench adapter](OPERATION.md). The F1 fuse lead plugs directly into the ON/OFF switch lead. A parallel Y feeds both HATs. There is no onboard charging, BMS or automatic voltage cutoff. [Power tree and limitations](../POWER.md).

## Vendor sources

Read on 2026-11-11. These are design inputs, not test results for this robot.

| Source | What it gives |
|---|---|
| [Waveshare HAT wiki](https://www.waveshare.com/wiki/Bus_Servo_Driver_HAT_(A)) | Input 9–25 V on XT60 or a 5.5 × 2.5 mm jack; 65 × 57 mm board, mounting holes Ø3 on 58 × 49 mm centres; direct-USB examples for ST-series servos. The product page lists a 2 × 20 stacking header and a screw pack in the box. No rating for the whole board powering a Pi 5 and cameras. |
| [Waveshare schematic](https://files.waveshare.com/wiki/Bus-Servo-Driver-HAT-(A)/Bus_Servo_Driver_HAT_(A)_Sch.pdf) | The raw input net (labelled `24V`) is shared by the XT60, the DC jack, the servo V+ pins and the MP9447 regulator input. The regulator output passes through inductor L4 and MOSFET M2 to the HAT header, which is left unmated on this build. Both USB-C ports share one VBUS net, so never connect two powered hosts. |
| [MP9447 datasheet](https://www.monolithicpower.cn/media/document/MP9447_r1.0.pdf) | 5 A continuous for the regulator IC. Not a rating for the board. |
| [Pi power documentation](https://github.com/raspberrypi/documentation/blob/21d772e7ee022e36a8f43c3ee75e20ca359fb832/documentation/asciidoc/computers/raspberry-pi/power-supplies.adoc) | 5.1 V, 5 A supply recommended; USB total 600 mA by default, 1.6 A in high-current mode. |
| [Pi boot configuration](https://github.com/raspberrypi/documentation/blob/21d772e7ee022e36a8f43c3ee75e20ca359fb832/documentation/asciidoc/computers/raspberry-pi/bootflow-eeprom.adoc) | `usb_max_current_enable=1` in `/boot/firmware/config.txt` for high-current USB. |
| [Orbbec power guidance](https://www.orbbec.com/docs/g330-reference-solution-best-practice-power-delivery/) | Gemini 335 wants a 5 V, 1.5 A port. Laser level 4 instead of 6 limits its peak to 0.9 A. |
| [Pi 5 drawing](https://pip.raspberrypi.com/documents/RP-008347-DS-1-raspberry-pi-5-mechanical-drawing.pdf), [HAT drawing](https://files.waveshare.com/wiki/Bus-Servo-Driver-HAT-(A)/Bus_Servo_Driver_HAT_(A)_2D.pdf) | Board outlines and hole positions. |

The [power source index](../research/pi5-power/sources.json) records the original URLs and hashes. Manufacturer documents and extracts are not redistributed in the public snapshot.

## Mechanical

The Pi rests on four hollow chassis posts at Z36.5. Fit the underside screws before the large caster. Two [brass standoff tiers](DDSM_STACK.md) provide 20 mm clear gaps. Leave both GPIO headers unmated and verify pin clearance. Mount the inverted upper HAT under four insulating shims and the one-piece camera holder. Verify cable reach, rocker terminals, electrical isolation and temperatures before use.

## Harness

| Interface | Connection and service |
|---|---|
| Pack and coupling | Single XT60 ahead of the pack → inline positive fuse F1 → rocker S1. Use a battery or a regulated 12 V adapter, never both. Leave slack to lift the coupling over the pack before pulling the retrieval ribbon. No wiring through the cover. The model shows an inert gauge. |
| Pi and HAT stack | UPS 5 V output → Pi USB-C. Separate USB links to both HATs, no GPIO connections. Check VBUS and common-ground paths. Do not parallel the regulators. |
| HAT XT60 | Switched XT60-F → 1M/2F parallel Y → one protected branch to each HAT. Check polarity and that the lower side-exit plug projects no more than 17.5 mm. Do not cascade hub current through servo headers. |
| Rear controls | DPST S1 switches both conductors together. Connect the two positive spades to one isolated contact pair and both negatives to the other. Keep boots and strain relief clear of the Pi, hatch and USB plugs. |
| Pi USB plugs | Use three **kenable MCA-013638** USB-A to USB-C cables (20 cm, 5 Gbps): one each to lower Type_C1 (SW1=USB), upper ESP32-USB Type_C2 and Gemini. The upper boot envelope overlaps the rear switch allowance; check insulated terminal clearance and VBUS isolation. |
| Camera leads | Pi USB 3 → kenable cable → one **Cable Matters 201313** 90° USB-C adapter (40 Gbps) → Gemini 335. Pi USB 2 → supplied wrist lead → IMX335-B. Keep slack clear of the hatch and wheels. |
| Servo leads | Use the five included servo leads for lower H2 → 1 → 2 → 3 → 4 → 5; leave H3 unused. Each wheel has its own four-pin power/TX/RX/return lead to the upper HAT. Secure stationary leads clear of tyres. Support the arm before torque-off. |

Harness paths in the guide are illustrative: the pack coupling and fuse are modeled; the switch leads and Y trunk are not routed.

## Acceptance tests

Record the equipment, firmware, cabling and logs for each.

1. Compare the received HAT with the schematic. Check every servo lead's pin order with a meter, then check both Y outputs, fuses and rocker contacts before plugging in the pack.
2. Load-test the UPS 5 V output through the Pi USB-C lead over its operating range, including start-up, voltage drop, both USB driver links, both cameras and temperature. Only then enable the Pi's high-current USB mode.
3. Start, replug and reboot with both cameras, then stream for at least 30 minutes with five arm servos and both hubs moving under guarded conditions and Wi-Fi on. Log USB current, voltage minima, undervoltage, throttling, USB resets, frame rates and CPU load. If the current does not fit, choose and test the fallback and update the BOM.
4. Verify IDs, modes, baud, feedback timing, wheel directions, the shoulder limits (−29° to +46°), the wrist-roll limit, behaviour on losing the host, the software e-stop, and power off and restart with the rear power switch. Torque-off is not mechanical support.
5. Fit the real parts, cables and controls, including the Pi and HAT stack. Then test payload and stability, and a task of at least 20 minutes for energy use.
