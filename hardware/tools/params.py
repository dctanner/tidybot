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
WRIST_ARM_Y = -8.15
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
SHELL_ZB = 22.0                # shell lower edge; floor plate Z20-23 sits recessed inside it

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
# grows straight up from the white/chalk PETG chassis floor to a flush roof collar (0.6 mm reveal), holding the
# shoulder_lift STS3215 servo directly in an analytic pocket with four M2 screws. Transverse root webs and four 45-deg
# longitudinal ribs stiffen the floor fore and aft.
LIFT_Y = 14.0                  # shoulder_lift axis Y
LIFT_RANGE = (-0.50, 0.80)     # rad (URDF +-1.745): forward-only; floor picks need -0.5..0.8 (see DESIGN.md)
HOLDER_SINK = 0.0              # vertical placement datum for the shoulder_lift servo
INSERT_X = (-33.0, 35.5)       # roof-flush insert X span, centred on the upper-arm cheeks
INSERT_Y = (-4.0, 32.0)        # roof-flush insert Y span, centred on LIFT_Y
HOUSING_X = (-29.0, 23.5)      # lean servo housing X span below the 45-deg roof cornice
POD_R = 8.0                    # insert plan corner radius
POD_EDGE = 0.8                 # 45-degree edge break on the insert top
POD_REVEAL = 0.6               # shadow gap between insert and roof opening
RELIEF_GAP = 2.5               # clearance between the swept upper-arm cheeks and the relief
POST_HW = 16.5                 # lower stem half-width (robot X)
STEM_Y = (-2.5, 30.5)          # lower stem Y span
STEM_WALL = 3.2                # lower hollow stem wall thickness
FLARE_Z = (54.0, 84.0)         # shoulder stem flare up to the servo housing
CORNICE_Z = 97.8               # start of upper 45-deg roof cornice (above -X screw teardrop peaks)
COLLAR_Z = 110.0               # vertical roof collar base (below lowest roof edge break)
SERVO_FLOOR_Z = 91.45          # direct servo pocket floor (0.10 mm below nominal STS3215 bottom)
SERVO_SIDE_GAP = 0.15          # per side at the STS3215 X flanges and Y case walls
SERVO_LAND_T = 2.2             # M2 screw clamp-land thickness (matches stock SO-101 screw engagement)
CABLE_BAY_X = (-26.0, -17.6)   # vertical cable chase beside the servo's -X 3-pin connectors
CABLE_BAY_Y = (7.6, 20.4)      # clear of the -X screw counterbores by 1.55 mm; widens above Z=98.8

# ---------- Orbbec Gemini 335 ----------
CAM = dict(w=90.0, h=25.0, d=30.0)
CAM_CZ = 64.0                  # face centre height; optical axis tilted 10.3 deg down (parallel to nose normal)
CAM_GAP = 0.8                  # face glass behind shell inner surface
WINDOW = dict(w=96.0, h=29.0)

# Fixed Pi/HAT deck; the battery rail, hatch and its separate stands live in cad_hatch.py.
DECK_POST_R, DECK_POST_ROOT_R, DECK_POST_FLARE = 4.5, 6.2, 8.0
DECK_Z, DECK_T = 64., 3.
PI_BOSS_H = 3.
PI_POST_HEIGHT = 20.  # M2.5 female–female, Pi to Bus Servo HAT
HAT_FACE_SPACING = 20.  # M2.5 male–female, Bus Servo to DDSM, excluding stud
PI_STACK_X = -3.  # common lateral trim for rear control clearance

CASTER_HOLE_R = 7.0            # 3x M3 on a 14 mm circle (DATASHEET: Pololu 2692 dimension drawing, 3.2 mm holes; 12.2 mm hole-to-hole)
CASTER_MOUNT_Z = GROUND + CASTER_H   # rear caster mount face: the ball touches the ground with no spacers
CASTER_PLATE_T = 1.6           # eight 0.2 mm layers; M3x6 through flange and disc into nut
# front anti-tip: Pololu #955 3/4-inch metal-ball caster under the nose, screwed straight to the floor underside with
# its own #2-56 screws and nuts: no recess, no spacers. Housing 22.9 dia x 20.9 tall, 2x M2 at 15.5 mm (DATASHEET).
ANTITIP_Y = 50.0
ANTITIP_H = 20.9
ANTITIP_MOUNT_Z = FLOOR_Z0     # housing base (mount face) on the floor underside
ANTITIP_LIFT = ANTITIP_MOUNT_Z - ANTITIP_H - GROUND   # 1.1 mm: ball above the ground in normal driving

# ---------- fasteners ----------
M3_PILOT_R = 1.25              # Ø2.5, form M3 × 0.5 directly in PETG; gauge on a test print
M3_CLEAR_R = 1.7               # Ø3.4 through bolt
M3_NUT_AF, M3_NUT_H = 5.5, 2.4
WHEEL_NUT_LAND = 3.0
WHEEL_LOCK_H = 4.0             # DIN 985, nylon collar up
WHEEL_BOLT_L = 12.0
WHEEL_STOP_LEAD_IN = .15       # per flat at rib tip only; bearing faces seat at zero gap
WHEEL_STOP_DEPTH = 2.0         # toward rotor, from the stationary seat
WHEEL_NUT_SLOT = M3_NUT_AF + .3
PI_SCREW_LENGTH, PI_HEAD_H = 10., 2.5
