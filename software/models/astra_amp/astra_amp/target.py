"""Single source for the printed metric corner, detector and simulated target."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

ROWS, COLS = 6, 8
PITCH, SIZE = 0.022, 0.016
WIDTH, HEIGHT = 0.190, 0.144
SEAM = 0.285
DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_250)
FACES = ("floor", "upright")


def marker_ids(face):
    start = 100 * FACES.index(face)
    return range(start, start + ROWS * COLS)


def layout(marker):
    face = FACES[marker // 100]
    if marker not in marker_ids(face):
        raise ValueError("unknown marker")
    row, col = divmod(marker % 100, COLS)
    # (right, down) on the printed panel in metres, measured from trim.
    return face, np.array([WIDTH / 2 + (col - 3.5) * PITCH, HEIGHT / 2 + (row - 2.5) * PITCH])


def world(face, xy, seam=SEAM):
    u, v = np.asarray(xy).T
    if face == "floor":
        return np.stack((seam - v, WIDTH / 2 - u, 0 * v), axis=-1)
    return np.stack((seam + 0 * v, WIDTH / 2 - u, HEIGHT - v), axis=-1)


def corners(marker, seam=SEAM):
    face, center = layout(marker)
    return world(face, center + SIZE / 2 * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]), seam)


def ink(face):
    for marker in marker_ids(face):
        _, center = layout(marker)
        grid = cv2.aruco.generateImageMarker(DICT, marker, 6)
        for row in range(6):
            start = None
            for col, black in enumerate([*(grid[row] == 0), False]):
                if black and start is None:
                    start = col
                if not black and start is not None:
                    a = center + SIZE * (np.array([start, row]) / 6 - 0.5)
                    yield a, SIZE * (col - start) / 6, SIZE / 6
                    start = None


def print_pdf(path):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas

    c = Canvas(str(path), pagesize=A4, invariant=1)
    c.setTitle("TidyBot | Metric calibration corner v1")
    for n, face in enumerate(FACES):
        c.setFillColorRGB(0.05, 0.15, 0.22)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(10 * mm, 273 * mm, f"TidyBot  /  {face.upper()}")
        c.setFont("Helvetica", 11)
        c.drawRightString(200 * mm, 274 * mm, f"CAL 01    /    {n + 1} of 2")
        c.drawString(
            10 * mm,
            262 * mm,
            "A4 portrait   |   Actual size 100%   |   No scaling or fit   |   Matte white paper",
        )
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(
            105 * mm,
            247 * mm,
            "SEAM  /  far edge, meet the upright sheet here"
            if not n
            else "TOP  /  outward from the seam",
        )
        c.setStrokeColorRGB(0.5, 0.5, 0.5)
        c.setDash(2, 2)
        c.rect(10 * mm, 95 * mm, 190 * mm, 144 * mm)
        c.setDash()
        c.setFillColorRGB(0, 0, 0)
        for (x, y), w, h in ink(face):
            c.rect(
                (10 + x * 1000) * mm,
                (239 - (y + h) * 1000) * mm,
                w * 1000 * mm,
                h * 1000 * mm,
                stroke=0,
                fill=1,
            )
        c.drawCentredString(
            105 * mm,
            85 * mm,
            "NEAR  /  toward the robot"
            if not n
            else "SEAM  /  bottom edge, meet the floor sheet here",
        )
        c.setFont("Helvetica", 10)
        lines = [
            "Trim on the dotted rectangle: 190 x 144 mm. Mark the midpoint of the seam on the back.",
            "Align both midpoints on the gripper centreline. Face the upright grid toward the robot.",
            "Measure from the floor below the shoulder axis to the seam: 285 mm nominal. Check 90 degrees.",
            "Use rigid, flat backing. No overlap, gloss or tape on the markers. Check the scale before use.",
        ]
        for i, line in enumerate(lines):
            c.drawString(10 * mm, (71 - 6 * i) * mm, line)
        c.setLineWidth(0.3 * mm)
        c.setStrokeColorRGB(0, 0, 0)
        c.line(55 * mm, 32 * mm, 155 * mm, 32 * mm)
        for j in range(11):
            x = (55 + j * 10) * mm
            c.line(x, 32 * mm, x, (37 if j % 5 == 0 else 35) * mm)
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(105 * mm, 23 * mm, "100 mm  /  measure between end ticks")
        c.showPage()
    c.save()
    return Path(path)


@dataclass(frozen=True)
class Detections:
    ids: tuple
    uv: np.ndarray
    shape: tuple

    def xyz(self, seam):
        return np.concatenate([corners(i, seam) for i in self.ids])

    def normals(self):
        return np.repeat([[0, 0, 1] if i < 100 else [1, 0, 0] for i in self.ids], 4, axis=0)

    @property
    def counts(self):
        return {face: sum(i in marker_ids(face) for i in self.ids) for face in FACES}


def detect(image):
    if image is None or image.ndim not in (2, 3):
        raise ValueError("missing image")
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    params.cornerRefinementWinSize = 3
    params.minMarkerPerimeterRate = 0.02
    params.errorCorrectionRate = 0.3
    quads, ids, _ = cv2.aruco.ArucoDetector(DICT, params).detectMarkers(image)
    found = {}
    for quad, i in zip(quads, ids.ravel() if ids is not None else []):
        if not any(i in marker_ids(face) for face in FACES):
            continue
        if i in found:
            raise ValueError("duplicate marker")
        found[int(i)] = quad.reshape(4, 2)
    uv = np.concatenate(list(found.values())).astype(float) if found else np.empty((0, 2))
    return Detections(tuple(found), uv, image.shape[:2])


def fit_lens(detections, face="floor"):
    # Each image must contain the SAME flat panel, freely moved between shots.
    if len(detections) < 12 or len({a.shape for a in detections}) != 1:
        raise ValueError("need 12+ same-resolution lens views")
    obj = []
    img = []
    for a in detections:
        keep = np.repeat([i in marker_ids(face) for i in a.ids], 4)
        if keep.sum() < 32:
            raise ValueError("show at least eight markers on the selected flat panel")
        xyz = a.xyz(SEAM)[keep]
        obj.append(
            np.column_stack(
                (xyz[:, 1], xyz[:, 0 if face == "floor" else 2], np.zeros(len(xyz)))
            ).astype(np.float32)
        )
        img.append(a.uv[keep].astype(np.float32))
    size = detections[0].shape[::-1]
    rms, K, D, rots, _ = cv2.calibrateCamera(obj, img, size, None, None, flags=cv2.CALIB_FIX_K3)
    normals = np.array([cv2.Rodrigues(v)[0][:, 2] for v in rots])
    if not rms < 1.2 or np.min(np.ptp(normals[:, :2], axis=0)) < 0.35:
        raise ValueError("poor intrinsic fit: vary tilt in both directions and focus")
    return size, K, D.ravel(), float(rms)


def simulation_grid(seam=SEAM):
    # Thin visual-only ink cells. No collision or calibration truth in camera input.
    parts = []

    def box(face, coords, w, h, color, offset):
        xyz = world(face, coords + np.array([w / 2, h / 2]), seam)
        if face == "floor":
            xyz[2] += offset
            size = (h / 2, w / 2, 0.00001)
        else:
            xyz[0] -= offset
            size = (0.00001, w / 2, h / 2)
        parts.append(
            f'<geom type="box" pos="{" ".join(map(str, xyz))}" size="{" ".join(map(str, size))}" rgba="{color} {color} {color} 1" contype="0" conaffinity="0"/>'
        )

    for face in FACES:
        box(face, np.zeros(2), WIDTH, HEIGHT, 1, 0.00005)
        for a, w, h in ink(face):
            box(face, a, w, h, 0, 0.00009)
    return "".join(parts)


BOOK_HEIGHT = 0.210  # Uncut A4 landscape, metres. Marker grids are centred vertically.


BOOK_DISTANCE = 0.600


def book_corners(marker):
    """XYZ from the foot of the uncut A4 fold, +x forward and +y robot left."""
    face, center = layout(marker)
    u, v = (center + SIZE / 2 * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])).T
    left = face == "floor"
    depth = (v if left else HEIGHT - v) / np.sqrt(2)
    return np.column_stack((-depth, depth if left else -depth, (BOOK_HEIGHT + WIDTH) / 2 - u))


class BookDetections(Detections):
    def xyz(self, seam):
        return np.concatenate([book_corners(i) for i in self.ids]) + [seam, 0, 0]

    def normals(self):
        return np.repeat([[1, 1 if i < 100 else -1, 0] for i in self.ids], 4, axis=0) / np.sqrt(2)


def print_book(path):
    """Fold-once A4 preview target. Use the full sheet at actual size."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas

    canvas = Canvas(str(path), pagesize=landscape(A4), invariant=1)
    canvas.setTitle("TidyBot | Fold-only A4 preview v2")
    canvas.translate(148.5 * mm, 105 * mm)
    canvas.scale(mm, mm)
    for face in FACES:
        seam = 0 if face == "floor" else HEIGHT * 1000
        for (u, v), w, h in ink(face):
            canvas.rect(
                seam - (v + h) * 1000, 95 - (u + w) * 1000, h * 1000, w * 1000, stroke=0, fill=1
            )
    canvas.setLineWidth(0.2)
    canvas.setStrokeGray(0.55)
    canvas.setDash(1, 2)
    canvas.line(0, -99, 0, 87)
    canvas.line(0, 95, 0, 99)
    canvas.setDash()
    canvas.setFont("Helvetica-Bold", 3.1)
    canvas.drawString(-134, 90, "1   /   LEFT")
    canvas.drawRightString(134, 90, "RIGHT   /   2")
    canvas.drawCentredString(0, 90, "FOLD INWARD 90 DEGREES")
    canvas.setStrokeGray(0)
    canvas.line(-132, -90, -32, -90)
    for n in range(11):
        x = -132 + 10 * n
        canvas.line(x, -91, x, -88 if n % 5 == 0 else -89)
    canvas.drawString(-27, -91, "100 mm")
    canvas.drawString(10, -91, "A4   /   100% ACTUAL SIZE   /   ONE FOLD ONLY   /   NO CUTTING")
    canvas.showPage()
    canvas.save()
    return Path(path)
