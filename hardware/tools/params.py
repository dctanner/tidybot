"""TidyBot (A1-mini revision): single source of dimensions, millimetres.
Robot frame: +X right, +Y forward, +Z up, floor Z=0."""
import math

# ---------- printer ----------
BED = 180.0                    # Bambu A1 mini build volume, X = Y = Z
PRINT_LIMIT_XY = 170.0         # 5 mm per side reserved for brim / purge / bed-edge exclusion
PRINT_LIMIT_Z = 175.0

# Waveshare IMX335 5MP USB Camera (B), 26719. Hole rectangle centred
# on the lens, NOT the PCB. Cable edge extends beyond the free end.
WRIST_PCB = (25., 24., 1.6)
WRIST_PITCH = (21., 13.5)
WRIST_TOP_TO_AXIS = 8.25
WRIST_PLATE = 7.                # flat front to rear face, including the threaded rails
WRIST_POCKET = (17., 4., 9.9)  # opening width, max depth, reach to arm side of lens
WRIST_WINDOW = (23., 9.5)      # full-depth slot behind the rear lens fasteners
WRIST_WIDTH = 26.
WRIST_TILT = math.radians(25)
WRIST_BOARD_ORIGIN = (-44., -32., 17.5)  # rear PCB face at lens axis, in mounting frame
WRIST_ARM_Y = -8.10            # centre of Ø3.2 bores in the unmodified follower
WRIST_ARM_Z = (10., 18.1)

# ---------- one-piece sloping shell (printed roof-down) ----------
SHELL_LU = 168.0               # roof length along the slope = print footprint length
SHELL_W = 168.0                # body width = print footprint width
ROOF_REAR = 132.0
ROOF_DROP = 30.0
THETA = math.asin(ROOF_DROP / SHELL_LU)            # 10.3 deg roof slope
SHELL_Y0 = -84.0                                   # rear face (vertical)
SHELL_Y1 = SHELL_Y0 + SHELL_LU * math.cos(THETA)   # roof/nose edge; nose face is perpendicular to the roof
ROOF_FRONT = ROOF_REAR - ROOF_DROP
SHELL_T = 2.4
PLAN_R = 24.0
EDGE = dict(side=(1.5, 18.0), front=(1.5, 16.0), rear=(1.5, 30.0))  # (45-deg chamfer at bed, blend radius)

def roof_z(y):
    return ROOF_REAR - (y - SHELL_Y0) * math.tan(THETA)

def front_y(z):
    """outer nose-face Y at height z; the nose face leans back toward the floor."""
    return SHELL_Y1 - (ROOF_FRONT - z) * math.tan(THETA)

# ---------- chassis ----------
FLOOR_Z0 = 20.0                # floor underside = nominal ground clearance
FLOOR_T = 3.0
FLOOR_TOP = FLOOR_Z0 + FLOOR_T
FIT = 0.5                      # shell inner wall to chassis floor edge

# ---------- Waveshare DDSM210, February 2025 STEP / July 2025 drawing ----------
WHEEL_R = 37.25
AXLE_Y = 11.0
GROUND = -2.0                 # keep both caster heights and the arm/floor frame unchanged
AXLE_Z = GROUND + WHEEL_R
WHEEL_MOUNT_X = 53.0          # stationary hub mounting plane on the right (+X) side
CASTER_Y = -62.0               # Pololu #2692 1-inch ball caster, 29 mm overall height
CASTER_H = 29.0

# ---------- SO-101 follower arm, mounted at its first real joint ----------
# Base, shoulder_pan servo, Rotation_Pitch and Motor_holder_SO101_Base are omitted. An integral shoulder tower
# grows straight up from the white/chalk PETG chassis floor to the motor case, holding the
# shoulder_lift STS3215 servo directly in an analytic pocket with four M2 screws.
# A continuous radius blends the hollow stem into the floor.
LIFT_Y = 14.0                  # shoulder_lift axis Y
LIFT_RANGE = (-0.50, 0.80)     # rad (URDF +-1.745): forward-only; floor picks need -0.5..0.8 (see DESIGN.md)
HOLDER_SINK = 0.0              # vertical placement datum for the shoulder_lift servo
POST_HW = 22.0                 # spread the corner load paths at the floor
STEM_Y = (-6.5, 34.5)          # rear edge leaves clearance to the two leads
STEM_WALL = 2.0                # lower skins and diagonal bracing
TRUSS_HALF = 9.5               # half-width of lower side openings
TRUSS_RADIUS = 1.6             # soften the re-entrant corners of each opening
TOWER_BELT_Z = 63.0            # closed section above the X-braces
TOWER_BELT_HW = 18.55          # straight Gemini tool access beside the belt
TOWER_BELT_Y = (-5.0, 39.1)
STEM_ROOT_R = 4.0              # continuous radius into floor, not individual feet
STEM_TOP = 31.0                # start of the smooth exterior
TOWER_WAIST_Z = 79.0           # leave both camera screw axes open to the rear
VAULT_PEAK = 88.0              # full servo seat, with a pitched underside
HOUSING_Z = (91.3, 106.5)      # stop below the connector pair, not at the roof
HOUSING_X = (-20.4, 21.3)      # 3 mm beyond the cover and rib reliefs
HOUSING_Y = (-1.7, 29.7)       # 3.15 mm outside the fitted case
HOUSING_R = 3.2
POD_REVEAL = .45               # clearance per side, not a bearing surface
POD_RETURN = 1.8               # shell-only locating lip under the roof
WIRE_EXIT_W = 4.9             # local widening at the -X connector only
# Z, X limits, Y limits and radius of the spline control sections. End
# profiles repeat at different heights for tangency to the vertical faces.
TOWER_SKIN = (
    (STEM_TOP, -POST_HW, POST_HW, *STEM_Y, 6.),
    (STEM_TOP+1., -POST_HW, POST_HW, *STEM_Y, 6.),
    (62., -18.6, 18.6, -5., 39.1, 6.5),
    (72., -18.3, 18.5, -4.5, 40.5, 6.8),
    (TOWER_WAIST_Z, -18.6, 18.85, -3.75, 41.5, 7.),
    (85., -19.65, 20.2, -2.7, 35.45, 5.4),
    (90.3, *HOUSING_X, *HOUSING_Y, HOUSING_R),
    (HOUSING_Z[0], *HOUSING_X, *HOUSING_Y, HOUSING_R),
)
SERVO_FLOOR_Z = 91.45          # direct servo pocket floor (0.10 mm below nominal STS3215 bottom)
SERVO_SIDE_GAP = 0.15          # per side at the STS3215 X flanges and Y case walls
SERVO_LAND_T = 2.2             # M2 screw clamp-land thickness (matches stock SO-101 screw engagement)
CABLE_NOTCH = 6.2              # open guide for nominal 2.2 + 3.2 mm leads
CABLE_NOTCH_DEPTH = 4.0        # open at the top; no internal chase

# ---------- Orbbec Gemini 335 ----------
CAM = dict(w=90.0, h=25.0, d=30.0)
CAM_CZ = 64.0                  # face centre height; optical axis tilted 10.3 deg down (parallel to nose normal)
CAM_GAP = 0.8                  # face glass behind shell inner surface
PANEL_BOTTOM = -46.3           # panel local Y, including the integral tab roots
SHELL_ZB = CAM_CZ + PANEL_BOTTOM*math.cos(THETA) - (CAM_GAP+SHELL_T)*math.sin(THETA)
WINDOW = dict(w=96.0, h=29.0)
GEMINI_GRIP = 3.0              # measured perpendicular to camera back, not along Y
GEMINI_SHELF = 4.0             # short locating lip beneath the camera
GEMINI_LIP_T = 1.6             # vertical thickness at its leading edge
GEMINI_LIP_W = 20.0            # short independent shelf on the tower
GEMINI_END_R = 5.4            # round ends centred over the screw axes

# Fixed Pi/HAT deck; the battery rail, hatch and its separate stands live in cad_hatch.py.
DECK_POST_R, DECK_POST_ROOT_R, DECK_POST_FLARE = 4.5, 5., 8.0
DECK_Z, DECK_T = 64., 3.
PI_BOSS_H = 3.
PI_POST_HEIGHT = 20.  # Pi to Bus Servo HAT clear gap
HAT_FACE_SPACING = 20.  # Bus Servo to inverted DDSM clear gap
PI_STACK_Y = 1.6  # relief for rear clip at the roof blend
PI_STACK_X = -3.  # common lateral trim for rear control clearance

CASTER_HOLE_R = 7.0            # 3x M3 on a 14 mm circle (DATASHEET: Pololu 2692 dimension drawing, 3.2 mm holes; 12.2 mm hole-to-hole)
CASTER_MOUNT_Z = GROUND + CASTER_H   # rear caster mount face: the ball touches the ground with no spacers
CASTER_PLATE_T = 4.8           # 4.4 mm nominal PETG thread; keeper underside Z32.3
CASTER_RECESS_R = 17.6         # 0.3 mm radial clearance to the flange
CASTER_WALL = 2.2              # clipped at the rear to respect the shell
CASTER_ROOT_R = 2.5            # continuous transition into the floor
# front anti-tip: Pololu #955 3/4-inch metal-ball caster under the nose, screwed straight to the floor underside with
# its own #2-56 screws and nuts: no recess, no spacers. Housing 22.9 dia x 20.9 tall, 2x M2 at 15.5 mm (DATASHEET).
ANTITIP_Y = 50.0
ANTITIP_H = 20.9
ANTITIP_MOUNT_Z = FLOOR_Z0     # housing base (mount face) on the floor underside
ANTITIP_LIFT = ANTITIP_MOUNT_Z - ANTITIP_H - GROUND   # 1.1 mm: ball above the ground in normal driving

# ---------- fasteners ----------
M3_PILOT_R = 1.40              # Ø2.8, thread-forming PETG only, not a clearance bore
M3_CLEAR_R = 1.7               # Ø3.4 through bolt
BUTTON_LENGTH = 6.             # M3 × 0.5 machine screw, measured under head
WRIST_SADDLE_T = 4.            # web stays full thickness outside the head relief
WRIST_SCREW_LAND = 3.          # nominal 3 mm reach with measured 6 mm screws
M3_NUT_AF = 5.5
WHEEL_NUT_LAND = 3.0
WHEEL_LOCK_H = 4.0             # DIN 985, nylon collar up
WHEEL_BOLT_L = 12.0
WHEEL_NUT_SLOT = M3_NUT_AF + .3
WHEEL_STOP_LEAD_IN = .15       # per flat at rib tip only; bearing faces seat at zero gap
WHEEL_STOP_DEPTH = 2.0         # toward rotor, from the stationary seat
CLIP_LIP_HEIGHT = 1.6
