"""Planning budget for mass, power and runtime. No measurements.

    python3 tools/budget.py

Every figure is an engineering allowance, not a measured value or a
statistical bound. Weigh and measure the real parts before relying on any of
it. No centre of mass or tipping margin is derived here.
"""
import json
from pathlib import Path

PETG_G_PER_CM3 = 1.27
CUSTOM_PRINT_VOLUME_CM3 = sum(p["volume_mm3"] for p in json.loads((Path(__file__).resolve().parents[1]/"cad/generated/step-manifest.json").read_text())["parts"] if p["source_frame"]=="robot")/1000

# grams: low, planning, high. Whole robot, excluding payload and charger.
MASS_G = {
    # High = solid PETG at the CAD volume; planning = 80 % of solid; low = 60 %.
    "custom_prints": tuple(round(CUSTOM_PRINT_VOLUME_CM3*PETG_G_PER_CM3*k) for k in (.6,.8,1.)),
    "arm_links_and_five_servos": (430, 485, 540),  # provisional SO-101 + ElRobot allowance, including ID 5; reweigh
    "two_ddsm210_hubs_with_tyres": (520, 520, 520),  # listed 260 g each
    "gemini_335": (97, 97, 97),                    # datasheet
    "sample_pack": (180, 180, 180),  # planning allowance only; pack and harness unweighed
    "two_casters": (45, 50, 60),
    "pi5_and_sd": (45, 50, 60),
    "cooling": (15, 25, 40),
    "servo_hat": (30, 45, 65),
    "ddsm_hat": (30, 45, 65),  # same board allowance pending weighing
    "wrist_camera_and_mount": (15, 20, 35),        # IMX335-B and holder (outside robot-frame volume), unweighed
    "usb_cables": (30, 45, 70),
    "fuse_and_wiring": (30, 45, 70),
    "fasteners": (37, 55, 77),                      # conservative allowance including kit hardware; weigh the actual set
    "rear_controls_and_leads": (15, 20, 30),
}

# Watts at each load. HAT logic allowances exclude motors; the DDSM HAT
# uses its own buck, not the Pi 5 V supply. Duty cycles are illustrative.
# IMX335-B current not specified: illustrative 1 W running, 2.5 W stress allowance.
SCENARIOS = {
    "planning": dict(pi=8.0, cooling=0.75, hat=1.0, gemini=3.0, wrist=1.0,
                     arm=9.0, wheels=4.0, ddsm_hat=1.0, efficiency=0.90, distribution=0.5,
                     usable_fraction=0.85),
    "stress_allowance": dict(pi=12.0, cooling=1.5, hat=1.5, gemini=6.5, wrist=2.5,
                            arm=16.2, wheels=2*0.5*14.4, ddsm_hat=1.5, efficiency=0.85, distribution=0.8,
                            usable_fraction=0.70),
}
PACK_WH = 3 * 3.7 * 2.2          # 3S LiPo, 11.1 V nominal, 2200 mAh (listed)
# Pi USB ports: Gemini host-port requirement and allowances for the other three devices.
USB_A = dict(gemini=1.5, wrist_allowance=0.5, servo_interface=0.1, ddsm_interface=0.1)


def power_budget(scenario, hub_w=0.0):
    """A hub, if selected, adds only its own load; cameras are not counted twice."""
    five_v_w = sum(scenario[k] for k in ("pi", "cooling", "hat", "gemini", "wrist")) + hub_w
    battery_w = five_v_w / scenario["efficiency"] + sum(scenario[k] for k in ("arm", "wheels", "ddsm_hat", "distribution"))
    return dict(five_v_W=five_v_w, five_v_A=five_v_w / 5,
                battery_W=battery_w,
                runtime_min=60 * PACK_WH * scenario["usable_fraction"] / battery_w)


def report():
    return dict(
        status="Illustrative only. Usable pack fraction above 11 V at both hubs unknown; no runtime or fuse rating implied.",
        pack_Wh=PACK_WH,
        mass_g=dict(zip(("low", "planning", "high"),
                        (sum(v[i] for v in MASS_G.values()) for i in range(3)))),
        scenarios={k: power_budget(v) for k, v in SCENARIOS.items()},
        fallback_hub_own_power_W=1.0,
        fallback_hub_extra_mass_g=[30, 50, 90],
        direct_USB_required_A=sum(USB_A.values()),
        pi5_USB_limit_A=1.6,
        # Different reference voltages. Do not use 14.4 V on the arm bus.
        arm_stall_allowance_A=5 * 2.7,
        ddsm210_pair_locked_limit_at_14V4_A=2 * 3.0,
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
