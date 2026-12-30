# Bambu Studio settings for TidyBot (A1 mini, 0.4 mm nozzle)

**Prototype settings — not test-printed.** Inspect each layer, especially the shell opening, rear cover hook, hollow Pi posts, shoulder lattice, caster recess and the camera holder screw lands. Remove supports from all four underside access holes.

All profiles target **Bambu Lab A1 mini 0.4 nozzle** with a Textured PEI plate and inherit Bambu Studio's system presets (`0.20mm Standard @BBL A1M`, `Generic PETG @BBL A1M`, `Generic PLA @BBL A1M`). PLA profiles are provided for comparison. Use non-conductive PETG for the clip and latch system; do not assume equivalent spring performance from another material.

## Importing into Bambu Studio

1. Open Bambu Studio and select **Bambu Lab A1 mini 0.4 nozzle**.
2. Choose **File → Import → Import Configs...** and select the JSON files from `cad/bambu/filament/` and `cad/bambu/process/`.
3. The presets appear under your **User presets** (`TidyBot ... @BBL A1M`).

## Filament presets (`cad/bambu/filament/`)

| File | Preset name | Key tuning |
|---|---|---|
| `tidybot_petg_a1m.json` | `TidyBot PETG @BBL A1M` | `245 °C` nozzle, `75 / 70 °C` textured PEI, `25–60%` fan (`90%` overhangs), `10 mm³/s` max volumetric flow for strong layer adhesion and low warp on large footprints |
| `tidybot_pla_a1m.json` | `TidyBot PLA @BBL A1M` | `220 / 215 °C` nozzle, `65 / 60 °C` textured PEI, `60–90%` fan (`100%` overhangs), `15 mm³/s` max volumetric flow for PLA or PLA+ |

## Process presets (`cad/bambu/process/`)

| Profile (PETG / PLA) | Parts | Key settings |
|---|---|---|
| `tidybot_chassis_petg.json`<br>`tidybot_chassis_pla.json` | `chassis` | `0.20 mm` layers, `4` walls (Arachne), `20%` gyroid, `5` top / `4` bottom shells, `4 mm` outer brim, **Normal (auto) supports, build plate only** under the large caster seat, 25° threshold and 0.20 mm top gap. Keep the supplied floor-down orientation and centre position. Check coverage before printing |
| `tidybot_shell_petg.json`<br>`tidybot_shell_pla.json` | `body_shell`, `body_front_panel` | `0.20 mm` layers, `3` walls (Arachne), `15%` gyroid, slow outer walls (`50` PETG / `80 mm/s` PLA) & aggressive overhang slowdown for the `45°` roof-edge blends, `0.15 mm` elephant-foot compensation to keep the `0.41 mm` hook slot open, **no brim** (`body_shell` has only `6 mm` bed margin), **no supports** |
| `tidybot_structural_petg.json`<br>`tidybot_structural_pla.json` | `gemini_holder`, `wheel_mount_{left,right}` | `0.20 mm` layers, `4` walls (Arachne), `25%` gyroid, `5` top / `4` bottom shells, `0.15 mm` elephant-foot compensation, **no supports** |
| `tidybot_wrist_petg.json`<br>`tidybot_wrist_pla.json` | `wrist_camera_mount` | Slim Wrist: back of rails down, pilots up. `0.20 mm`, four walls, 25% gyroid, build-plate trees at 45° and 8 mm outer brim. PETG bench reference only. |
| `tidybot_so101_arm_pla.json` | `Upper_arm_SO101`, `Under_arm_SO101`, `Motor_holder_SO101_Wrist`, `Wrist_Roll_Pitch_SO101` | `0.20 mm` layers, `3` walls, `15%` gyroid, **tree supports (`> 45°`, build-plate-only, `0.22 mm` top/bottom Z gap)**. Check in preview that horizontal screw holes stay support-free |
| `tidybot_elrobot_diagonal_pla.json` | `ElRobot_Base`, `ElRobot_Jaw_A`, `ElRobot_Jaw_B` | Keep the supplied diagonal orientation. `0.20 mm`, four Classic walls, 20% gyroid, automatic trees at 40° from horizontal, 8 mm outer brim. Check adhesion at the narrow flats. |
| `tidybot_elrobot_pla.json` | ElRobot gear, shields and wiring bracket | `0.20 mm`, four Arachne walls, 20% gyroid, automatic trees at 40° from horizontal. Keep teeth and screw holes clear. |

## Using PLA instead of PETG on custom parts

If you trial PLA or PLA+ instead of PETG on the chassis, camera holder or enclosure, consider these trade-offs:
- **Heat deflection:** Standard PLA softens around `55–60 °C`; monitor temperatures around the Raspberry Pi 5, both HATs and DDSM210 hubs under sustained load.
- **Creep under fasteners:** inspect the PETG wheel nut seats, wrist bracket and integrated caster seat for deformation. Check retention after heat and vibration testing.

Machine-readable part-to-profile mapping: [`profiles.json`](profiles.json).
