"""TidyBot (A1-mini revision): single source of dimensions, millimetres.
CAD +X left, -Y working forward, +Z up, ground Z=-2. Mold names and
wheel part IDs retain their original sides; use coordinates for assembly."""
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
WRIST_TILT = math.radians(39)
WRIST_BOARD_ORIGIN = (-51., -14., 0.)  # rear PCB face at lens axis, in mounting frame
WRIST_ARM_Y = 0.
WRIST_ARM_Z = (-7., 7.)  # ElRobot idler horn
# NormaCore idler face at X=0. Preserve the entire camera end past the
# shoulder cut, including the run-in to the two continuous threaded rails.
WRIST_ROOT_X = -4.5
WRIST_SEAT_X = -40.
WRIST_NECK_STATIONS = ((-14., -8.35), (-29., -16.25))  # X, mid-depth Y
WRIST_NECK_WIDTH = 10.
WRIST_NECK_DEPTH = 5.

# NormaCore assembly: centre of the four wrist bores, on the horn seating plane.
EL_HORN = (24.780656573, -2.539420714, 62.776906711)
EL_REFERENCE_MM = 25.  # each inner jaw rim is 25 mm off-axis in Gripper.stp
EL_MM_PER_RAD = 18 * 4.15 / math.tau  # pinion teeth × rack pitch / turn
EL_STROKE_MM = 27.
EL_PINION_Z = -48.45
EL_TIP_Z = -103.45
# Retain the standalone pinion hub. Provide radial clearance to the rack
# tips (11.50 from axis) and valleys (13.75); half-widths at root and tip.
EL_ROOT_R, EL_TOOTH_R = 11.25, 13.45
EL_ROOT_HALF, EL_TIP_HALF = 1.30, .65
EL_PHASE_MM = .475  # rack tooth spans -0.05..1.00 at the reference opening
# Permanent diagonal print lands. Link coordinates, not the arbitrary
# assembly origin. Legs are measured in +Y (rail) and +X (jaw A).
EL_RAIL_CORNER = (0., -23.45, -54.45)
EL_RAIL_LAND_LEG = 1.9
EL_RAIL_TILT = math.radians(43)
EL_HEEL_CORNER = (-13., 0., -45.45)
EL_HEEL_LAND_LEG = 3.45
EL_HEEL_TILT = math.radians(47)

# ---------- one-piece level shell (printed roof-down) ----------
SHELL_LU = 168.0
SHELL_W = 168.0                # body width = print footprint width
ROOF_Z = 122.5                 # 0.55 above the fixed shoulder rim
SHELL_Y0 = -84.0               # camera end
SHELL_Y1 = SHELL_Y0 + SHELL_LU # service end
SHELL_T = 2.4
PLAN_R = 22.0
# Start the roll above the rear rocker bezel (Z117.75). The matching
# inner radius is 2.1 mm with the 2.4 mm wall.
EDGE_BEVEL, EDGE_R, EDGE_ANGLE = 1.5, 4.5, math.radians(38)

def roof_z(y):
    return ROOF_Z

# ---------- chassis ----------
FLOOR_Z0 = 20.0                # floor underside = nominal ground clearance
FLOOR_T = 3.0
FLOOR_TOP = FLOOR_Z0 + FLOOR_T
FIT = 0.5                      # shell inner wall to chassis floor edge

# ---------- Waveshare DDSM210, February 2025 STEP / July 2025 drawing ----------
WHEEL_R = 37.25
AXLE_Y = 34.0                 # tread lies alongside the transverse battery bay
GROUND = -2.0                 # keep both caster heights and the arm/floor frame unchanged
AXLE_Z = GROUND + WHEEL_R
WHEEL_MOUNT_X = 53.0          # stationary hub mounting plane on the right (+X) side
MOUNT_WEB_T = 4.0             # each chassis brace, normal to its centreline
MOUNT_PAD_W = 6.0             # widen only away from the motor cable at each landing
MOUNT_WEB_CHANNEL = 12.0     # open lane between the two mount landings
MOUNT_WEB_FLARE = 1.2        # extra width per side at the floor
MOUNT_WEB_Z = (34.5, 47.75)  # compression lands above both lower head recesses
CASTER_Y = -62.0               # Pololu #2692 1-inch ball caster, 29 mm overall height
CASTER_H = 29.0

# ---------- SO-101 follower arm, mounted at its first real joint ----------
# Base, shoulder_pan servo, Rotation_Pitch and Motor_holder_SO101_Base are omitted. An integral shoulder tower
# grows straight up from the white/chalk PETG chassis floor to the motor case, holding the
# shoulder_lift STS3215 servo directly in an analytic pocket with four M2 screws.
# A continuous radius blends the hollow stem into the floor.
TOWER_LOCAL_Y = 14.0           # pocket/servo construction coordinates
LIFT_Y = 4.0                   # installed shoulder_lift axis Y; forward is -Y
LIFT_RANGE = (-0.50, 0.80)     # rad (URDF +-1.745): forward-only; floor picks need -0.5..0.8 (see DESIGN.md)
SEAT_DROP = 3.0                # deeper pocket, not a shorter tower
TOWER_RIM_Z = 121.95           # keep the arm origin independent of the enclosure
RIM_RAISE = TOWER_RIM_Z - 106.5
LIFT_RAISE = RIM_RAISE - SEAT_DROP
# Plan coordinates below are in the tower construction frame (see datums.ROBOT_FROM_TOWER).
POST_HW = 22.0                 # spread the corner load paths at the floor
STEM_Y = (-6.5, 32.5)
STEM_WALL = 2.0                # lower skins and diagonal bracing
TRUSS_HALF = 9.5               # half-width of lower side openings
TRUSS_RADIUS = 1.6             # soften the re-entrant corners of each opening
TOWER_BELT_Z = 63.0            # closed section above the X-braces
TOWER_BELT_HW = 18.55
TOWER_BELT_Y = (-5.0, 30.5)
STEM_ROOT_R = 4.0              # continuous radius into floor, not individual feet
STEM_TOP = 31.0                # start of the smooth exterior
TOWER_WAIST_Z = 79.0
VAULT_PEAK = 88.0 + LIFT_RAISE  # full servo seat, with a pitched underside
HOUSING_Z = (91.3 + LIFT_RAISE, 106.5 + RIM_RAISE)
HOUSING_X = (-20.4, 21.3)      # 3 mm beyond the cover and rib reliefs
HOUSING_Y = (-1.7, 29.7)       # 3.15 mm outside the fitted case
HOUSING_R = 3.2
POD_REVEAL = .45               # clearance per side, not a bearing surface
WIRE_EXIT_W = 4.9              # local -X connector (robot +X)
# Z, X limits, Y limits and radius of the spline control sections. End
# profiles repeat at different heights for tangency to the vertical faces.
TOWER_SKIN = (
    (STEM_TOP, -POST_HW, POST_HW, *STEM_Y, 6.),
    (STEM_TOP+1., -POST_HW, POST_HW, *STEM_Y, 6.),
    (62., -18.6, 18.6, -5., 30.5, 6.5),
    (72., -18.3, 18.5, -4.5, 29.4, 6.8),
    (TOWER_WAIST_Z, -18.6, 18.85, -3.75, 28.8, 7.),
    (85., -19.65, 20.2, -2.7, 28.9, 5.4),
    (HOUSING_Z[0]-1., *HOUSING_X, *HOUSING_Y, HOUSING_R),
    (HOUSING_Z[0], *HOUSING_X, *HOUSING_Y, HOUSING_R),
)
SERVO_FLOOR_Z = 91.45 + LIFT_RAISE  # 0.10 mm below nominal STS3215 bottom
# Fit adjustment: reduce BOTH pocket dimensions 0.5 mm, centred on the
# existing case. Negative clearance is intentional; check the printed fit.
SERVO_SIDE_GAP = .15 - .5/2
SERVO_LAND_T = 2.2             # M2 screw clamp-land thickness (matches stock SO-101 screw engagement)
CABLE_NOTCH = 6.2              # open guide for nominal 2.2 + 3.2 mm leads
CABLE_NOTCH_DEPTH = 4.0 + SEAT_DROP  # preserve the cable path to the lower plugs

# ---------- Orbbec Gemini 335 ----------
CAM = dict(w=90.0, h=25.0, d=30.0)
PANEL_CZ = 64.0
SHELL_ZB = 17.8727536          # retain lower rim and floor snap height
PANEL_BOTTOM = SHELL_ZB - PANEL_CZ
GEMINI_BOTTOM = 87.2           # 1.024 above the inverted DDSM P2 pins
GEMINI_FACE = (0., -79.5, GEMINI_BOTTOM + CAM['h']/2)
GEMINI_TILT = 0.               # radians; optical direction parallel to the floor
WINDOW = dict(w=99.0, h=32.0)
GEMINI_GRIP = 3.0              # normal to the camera back
GEMINI_SHELF = 19.0            # stop at Y−68.5, 1.153 mm behind the P2 header
GEMINI_PAD_START = GEMINI_SHELF - 8.  # keep the full 12 × 8 bearing patches
GEMINI_LIP_T = 3.0             # front pad thickness
GEMINI_LIP_W = 12.0            # each of the two independent L seats
GEMINI_END_R = 5.4            # radius of the screw lands
GEMINI_LINK_Y = -55.5         # transverse link over clear strip of the inverted HAT
GEMINI_LINK_W = 4.0           # fore-aft width, coplanar with the mounting feet
GEMINI_LINK_R = 1.5           # inside radius at each end of the link

# No platform under the Pi. Allow for the caster boss and solder tails.
PI_BOSS_H = 13.5
PI_POST_HEIGHT = 20.  # Pi to Bus Servo HAT clear gap
HAT_FACE_SPACING = 20.  # Bus Servo to inverted DDSM clear gap
PI_STACK_Y = 1.6  # keep the clips off the camera wall
PI_STACK_X = -3.  # keep the USB-A banks inboard of the wheel

CASTER_HOLE_R = 7.0            # 3x M3 on a 14 mm circle (DATASHEET: Pololu 2692 dimension drawing, 3.2 mm holes; 12.2 mm hole-to-hole)
CASTER_MOUNT_Z = GROUND + CASTER_H   # rear caster mount face: the ball touches the ground with no spacers
CASTER_PLATE_T = 4.8           # 4.4 mm nominal PETG thread
CASTER_RECESS_R = 17.6         # 0.3 mm radial clearance to the flange
CASTER_WALL = 2.2              # clipped at the rear to respect the shell
CASTER_ROOT_R = 2.5            # continuous transition into the floor
# Pololu #955: keep its original fit; choose hardware at physical fit check.
ANTITIP_Y = 48.0               # keep the 10 mm nut access clear of the pull ribbon
ANTITIP_H = 20.9
ANTITIP_MOUNT_Z = FLOOR_Z0     # housing base (mount face) on the floor underside
ANTITIP_LIFT = ANTITIP_MOUNT_Z - ANTITIP_H - GROUND   # 1.1 mm: ball above the ground in normal driving

# ---------- fasteners ----------
TAP_D, TAP_L = 3., 8.         # K30 plastic thread-former, length INCLUDING countersunk head
TAP_HEAD_R = 2.75             # Ø5.5, 90° cone; trial envelope, confirm actual underside
TAP_HEAD_H = TAP_HEAD_R-TAP_D/2
TAP_PILOT_R = 1.25            # Ø2.5 trial for the coarse 3 mm plastic screw; coupon-test first
CASTER_GRIP = 1.6             # nominal #2692 flange; measure actual grip and head pocket
CASTER_SEAT_T = 2.0           # compact metal cone seat against flat OEM mounting land
CASTER_SEAT_R = 3.0           # Ø6 OD; check pocket, bearing and ball clearance on receipt
TOWER_EYE_R = 3.8             # leave a 1.05 mm radial rim around the 90° seat
M3_PILOT_R = 1.40              # Ø2.8, thread-forming PETG only, not a clearance bore
M3_CLEAR_R = 1.7               # Ø3.4 through bolt
BUTTON_LENGTH = 6.             # M3 × 0.5 machine screw, measured under head
WRIST_SCREW_LAND = 2.5         # flange under M3 heads
M3_NUT_AF = 5.5
WHEEL_NUT_LAND = 3.0
WHEEL_LOCK_H = 4.0             # DIN 985, nylon collar up
WHEEL_BOLT_L = 12.0
WHEEL_NUT_SLOT = M3_NUT_AF + .3
WHEEL_STOP_LEAD_IN = .15       # per flat at rib tip only; bearing faces seat at zero gap
WHEEL_STOP_DEPTH = 2.0         # toward rotor, from the stationary seat
CLIP_LIP_HEIGHT = 1.6
