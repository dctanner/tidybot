"""Robot-from-vendor datums (mm); nominal hardware targets, not kit measurements."""
import numpy as np

from params import DECK_Z, DECK_T, PI_BOSS_H, PI_POST_HEIGHT, HAT_FACE_SPACING, PI_STACK_X, PI_STACK_Y

PI_X0 = -51.5 + PI_STACK_X
PI_XY = ((PI_X0, PI_X0+85.), (-78.+PI_STACK_Y, -22.+PI_STACK_Y))
PI_HOLES = tuple((x, y+PI_STACK_Y) for x in (PI_X0+3.5, PI_X0+61.5) for y in (-74.5, -25.5))
# OBJ8569 (bare PCB) in Raspberry Pi Ltd's rpi-5b_no_graphics.step.
PI_STEP_BOTTOM, PI_STEP_TOP = .030, 1.306
PI_SEAT = DECK_Z + DECK_T + PI_BOSS_H
KIT_GAP = PI_POST_HEIGHT  # user fit check; verify socket engagement separately
SERVO_TOP = PI_SEAT + PI_STEP_TOP - PI_STEP_BOTTOM + KIT_GAP + 1.6
DDSM_FACE = SERVO_TOP + HAT_FACE_SPACING


def normal_stack_transforms(*, pi_seating_z=None, kit_gap=None):
    """Place Pi underside on its spacers, lower HAT backside kit_gap above Pi top."""
    if pi_seating_z is None or kit_gap is None:
        raise ValueError('Specify the Pi bearing plane and Pi-to-HAT gap')
    if not np.isfinite([pi_seating_z, kit_gap]).all() or kit_gap <= 0:
        raise ValueError('Finite seating datum and positive kit gap required')
    pi = np.eye(4)
    pi[:3, 3] = (PI_X0, -78., pi_seating_z - PI_STEP_BOTTOM)
    hat = np.array([[0,-1,0,PI_X0+65.], [1,0,0,-78.],
                    [0,0,1,pi_seating_z + PI_STEP_TOP - PI_STEP_BOTTOM + kit_gap + 1.6], [0,0,0,1.]])
    return pi, hat


def stack_transforms():
    """Robot-from-STEP matrices for assembly, display and clearance checks."""
    pi, servo = normal_stack_transforms(pi_seating_z=PI_SEAT, kit_gap=KIT_GAP)
    ddsm = np.array([[0,-1,0,PI_X0+65.], [-1,0,0,-22.],
                     [0,0,-1,DDSM_FACE], [0,0,0,1.]])
    for board in (pi, servo, ddsm):
        board[1,3] += PI_STACK_Y
    return {'pi5': pi, 'servo_hat': servo, 'ddsm_hat': ddsm}
