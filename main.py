"""Draw the Cutest Puppy — make.fun bounty
u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8

A program that draws ONE cute puppy image with code (stdlib only) and
writes it to /output/entry.png (MAKEFUN_OUTPUT_DIR first, then OUT_DIR,
then /output). No network, no randomness, no clock: two runs produce a
byte-identical PNG.

The picture: a golden puppy peeking over a soft mint blanket, paws
gripping the edge, tongue out, a butterfly on one ear and a pink bow
on the other. One visual idea, readable in one second: the puppy's
huge glossy eyes are the first thing you see.
"""
import math
import os
import struct
import zlib

W = 1024
SS = 2
H = 1024 * SS

# ---------------------------------------------------------------- palette
FUR = (233, 178, 105)
FUR_DARK = (198, 138, 66)
EAR = (168, 108, 54)
EAR_IN = (140, 86, 40)
CREAM = (255, 241, 214)
BROWN = (94, 58, 28)
DARK = (43, 26, 18)
PINK = (244, 143, 168)
PINK_DEEP = (232, 96, 128)
NOSE = (58, 32, 26)
WHITE = (255, 255, 255)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)),
            int(lerp(c1[2], c2[2], t)))


# ------------------------------------------------------------- rasterizer
class Canvas:
    """1024 wide, 2048 internal rows (2x vertical supersampling),
    downsampled to 1024x1024. Shapes fill analytically per row with
    fractional edge coverage for anti-aliasing."""

    def __init__(self):
        self.buf = [bytearray(W * 3) for _ in range(H)]

    def _blend_px(self, row, x, color, alpha):
        if x < 0 or x >= W or row < 0 or row >= H:
            return
        b = self.buf[row]
        i = x * 3
        if alpha >= 1.0:
            b[i] = color[0]
            b[i + 1] = color[1]
            b[i + 2] = color[2]
        else:
            a = alpha
            b[i] = int(color[0] * a + b[i] * (1 - a))
            b[i + 1] = int(color[1] * a + b[i + 1] * (1 - a))
            b[i + 2] = int(color[2] * a + b[i + 2] * (1 - a))

    def _fill_span(self, row, x0, x1, color, alpha):
        if row < 0 or row >= H:
            return
        lo = int(math.floor(x0))
        hi = int(math.ceil(x1))
        if hi <= 0 or lo >= W:
            return
        lo_c = max(lo, 0)
        hi_c = min(hi, W)
        if alpha >= 1.0:
            b = self.buf[row]
            pat = bytes(color)
            ilo = max(int(math.ceil(x0)), 0)
            ihi = min(int(math.floor(x1)), W)
            if ihi > ilo:
                b[ilo * 3:ihi * 3] = pat * (ihi - ilo)
            if lo_c < ilo:
                self._blend_px(row, lo_c, color, clamp(ilo - x0, 0, 1))
            if hi_c > ihi:
                self._blend_px(row, ihi, color, clamp(x1 - ihi, 0, 1))
        else:
            for x in range(lo_c, hi_c):
                cov = 1.0
                if x == lo_c:
                    cov = min(cov, clamp((x + 1) - x0, 0, 1))
                if x == hi_c - 1:
                    cov = min(cov, clamp(x1 - x, 0, 1))
                self._blend_px(row, x, color, alpha * cov)

    def vgrad(self, top, bottom):
        for r in range(H):
            c = mix(top, bottom, r / (H - 1))
            self.buf[r][:] = bytes(c) * W

    def radial_glow(self, cx, cy, r, color, alpha):
        steps = 14
        for i in range(steps, 0, -1):
            t = i / steps
            a = alpha * (1 - t) * (1 - t) * 0.35
            self.ellipse(cx, cy, r * t, r * t * 0.92, color, alpha=a)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, outline=None,
                outline_w=0):
        if outline is not None and outline_w > 0:
            self.ellipse(cx, cy, rx + outline_w, ry + outline_w, outline,
                         alpha=alpha)
        cy2 = cy * SS
        ry2 = ry * SS
        r0 = int(max(0, math.floor(cy2 - ry2)))
        r1 = int(min(H - 1, math.ceil(cy2 + ry2)))
        for r in range(r0, r1 + 1):
            dy = (r + 0.5 - cy2) / ry2
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._fill_span(r, cx - dx, cx + dx, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0, outline=None, outline_w=0):
        self.ellipse(cx, cy, r, r, color, alpha=alpha, outline=outline,
                     outline_w=outline_w)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        r0 = int(max(0, math.floor(y0 * SS)))
        r1 = int(min(H - 1, math.ceil(y1 * SS)))
        for r in range(r0, r1 + 1):
            self._fill_span(r, x0, x1, color, alpha)

    def rrect(self, x0, y0, x1, y1, rad, color, alpha=1.0, outline=None,
              outline_w=0):
        if outline is not None and outline_w > 0:
            self.rrect(x0 - outline_w, y0 - outline_w, x1 + outline_w,
                       y1 + outline_w, rad + outline_w, outline, alpha=alpha)
        cx0, cy0 = x0 + rad, y0 + rad
        cx1, cy1 = x1 - rad, y1 - rad
        self.rect(x0 + rad, y0, x1 - rad, y1, color, alpha)
        self.rect(x0, y0 + rad, x1, y1 - rad, color, alpha)
        for (cx, cy) in ((cx0, cy0), (cx1, cy0), (cx0, cy1), (cx1, cy1)):
            self.ellipse(cx, cy, rad, rad, color, alpha=alpha)

    def poly(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        r0 = int(max(0, math.floor(min(ys) * SS)))
        r1 = int(min(H - 1, math.ceil(max(ys) * SS)))
        n = len(pts)
        for r in range(r0, r1 + 1):
            y = (r + 0.5) / SS
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._fill_span(r, xs[i], xs[i + 1], color, alpha)

    def bezier(self, p0, p1, p2, color, width, alpha=1.0, steps=48):
        rad = width / 2.0
        prev = None
        for i in range(steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            if prev is not None:
                d = math.hypot(x - prev[0], y - prev[1])
                n = max(1, int(d / (rad * 0.7)))
                for k in range(n + 1):
                    xx = prev[0] + (x - prev[0]) * k / n
                    yy = prev[1] + (y - prev[1]) * k / n
                    self.circle(xx, yy, rad, color, alpha=alpha)
            prev = (x, y)

    def line(self, x0, y0, x1, y1, color, width, alpha=1.0):
        d = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(d / (width * 0.6)))
        for k in range(n + 1):
            t = k / n
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2.0, color, alpha=alpha)

    def to_png_bytes(self):
        out = bytearray()
        out += b"\x89PNG\r\n\x1a\n"
        raw = bytearray()
        for y in range(1024):
            r0 = self.buf[y * 2]
            r1 = self.buf[y * 2 + 1]
            row = bytearray(W * 3)
            for i in range(W * 3):
                row[i] = (r0[i] + r1[i] + 1) // 2
            raw.append(0)
            raw += row
        comp = zlib.compress(bytes(raw), 9)

        def chunk(typ, data):
            c = struct.pack(">I", len(data)) + typ + data
            c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return c

        out += chunk(b"IHDR", struct.pack(">IIBBBBB", W, 1024, 8, 2, 0, 0, 0))
        out += chunk(b"IDAT", comp)
        out += chunk(b"IEND", b"")
        return bytes(out)


# ------------------------------------------------------------ puppy parts
def ellipse_rot(cv, cx, cy, rx, ry, deg, color, alpha=1.0, outline=None,
                outline_w=0):
    th = math.radians(deg)
    co, si = math.cos(th), math.sin(th)

    def ring(rx_, ry_):
        pts = []
        for i in range(60):
            a = 2 * math.pi * i / 60
            x = rx_ * math.cos(a)
            y = ry_ * math.sin(a)
            pts.append((cx + x * co - y * si, cy + x * si + y * co))
        return pts

    if outline is not None and outline_w > 0:
        cv.poly(ring(rx + outline_w, ry + outline_w), outline, alpha=alpha)
    cv.poly(ring(rx, ry), color, alpha=alpha)


def ear(cv, cx, cy, rx, ry, deg, flip=False):
    ellipse_rot(cv, cx, cy, rx, ry, deg, EAR, outline=BROWN, outline_w=5)
    ellipse_rot(cv, cx + (14 if not flip else -14), cy + 26, rx * 0.55,
                ry * 0.62, deg, EAR_IN, alpha=0.85)
    ellipse_rot(cv, cx - (16 if not flip else -16), cy - 30, rx * 0.28,
                ry * 0.30, deg, FUR_DARK, alpha=0.55)


def eye(cv, cx, cy, r):
    """Huge glossy eye: dark disc, big + small catchlight."""
    cv.circle(cx, cy, r, DARK, outline=BROWN, outline_w=4)
    cv.circle(cx - r * 0.34, cy - r * 0.36, r * 0.34, WHITE)
    cv.circle(cx + r * 0.30, cy + r * 0.34, r * 0.15, WHITE, alpha=0.95)


def lashes(cv, cx, cy, r, flip=False):
    s = -1 if flip else 1
    for ang, ln in ((-38, 26), (-12, 30), (14, 26)):
        a = math.radians(ang)
        x0 = cx + s * math.sin(a) * r * 0.92
        y0 = cy - math.cos(a) * r * 0.92
        x1 = cx + s * math.sin(a) * (r + ln)
        y1 = cy - math.cos(a) * (r + ln) - 6
        cv.line(x0, y0, x1, y1, DARK, 7)


def blush(cv, cx, cy, rx=52, ry=30):
    cv.ellipse(cx, cy, rx, ry, (244, 150, 150), alpha=0.55)


def nose_mouth(cv, cx, cy, nw=58):
    cv.ellipse(cx, cy - 6, nw, nw * 0.62, NOSE, outline=BROWN, outline_w=4)
    cv.circle(cx - nw * 0.32, cy - 18, 9, WHITE, alpha=0.9)
    cv.line(cx, cy + nw * 0.55, cx, cy + nw * 0.95, BROWN, 6)
    cv.bezier((cx, cy + nw * 0.95), (cx - 34, cy + nw * 1.35),
              (cx - 78, cy + nw * 1.05), BROWN, 7)
    cv.bezier((cx, cy + nw * 0.95), (cx + 34, cy + nw * 1.35),
              (cx + 78, cy + nw * 1.05), BROWN, 7)
    # tongue hanging below the smile
    cv.ellipse(cx, cy + 108, 44, 62, PINK, outline=BROWN, outline_w=4)
    cv.line(cx, cy + 62, cx, cy + 150, (214, 110, 138), 5)


def bow(cv, cx, cy, s=1.0):
    cv.poly([(cx - 8 * s, cy), (cx - 78 * s, cy - 42 * s),
             (cx - 78 * s, cy + 42 * s)], PINK_DEEP)
    cv.poly([(cx + 8 * s, cy), (cx + 78 * s, cy - 42 * s),
             (cx + 78 * s, cy + 42 * s)], PINK_DEEP)
    cv.circle(cx, cy, 22 * s, PINK_DEEP, outline=BROWN, outline_w=4)
    cv.circle(cx - 6 * s, cy - 6 * s, 7 * s, WHITE, alpha=0.9)


def heart(cv, cx, cy, s, color=PINK_DEEP):
    cv.circle(cx - s * 0.32, cy - s * 0.18, s * 0.42, color)
    cv.circle(cx + s * 0.32, cy - s * 0.18, s * 0.42, color)
    cv.poly([(cx - s * 0.68, cy - s * 0.05), (cx + s * 0.68, cy - s * 0.05),
             (cx, cy + s * 0.75)], color)


def paw(cv, cx, cy, rx, ry, toe_color=BROWN):
    cv.ellipse(cx, cy, rx, ry, CREAM, outline=BROWN, outline_w=5)
    for dx in (-rx * 0.45, 0, rx * 0.45):
        cv.line(cx + dx, cy - ry * 0.28, cx + dx, cy + ry * 0.42,
                toe_color, 6)


def daisy(cv, cx, cy, s=1.0, petal=WHITE, centre=(250, 200, 60)):
    for i in range(6):
        a = math.radians(i * 60)
        cv.ellipse(cx + math.cos(a) * 13 * s, cy + math.sin(a) * 13 * s,
                   11 * s, 11 * s, petal)
    cv.circle(cx, cy, 10 * s, centre, outline=BROWN, outline_w=3)


def butterfly(cv, cx, cy, s=1.0, wing=(250, 190, 60)):
    cv.ellipse(cx - 16 * s, cy, 18 * s, 26 * s, wing, outline=BROWN,
               outline_w=3)
    cv.ellipse(cx + 16 * s, cy, 18 * s, 26 * s, wing, outline=BROWN,
               outline_w=3)
    cv.circle(cx - 16 * s, cy - 4 * s, 6 * s, WHITE, alpha=0.9)
    cv.circle(cx + 16 * s, cy - 4 * s, 6 * s, WHITE, alpha=0.9)
    cv.line(cx, cy - 22 * s, cx, cy + 22 * s, DARK, 5)
    cv.line(cx, cy - 20 * s, cx - 10 * s, cy - 32 * s, DARK, 4)
    cv.line(cx, cy - 20 * s, cx + 10 * s, cy - 32 * s, DARK, 4)


def sparkle(cv, cx, cy, s=1.0, color=WHITE):
    cv.poly([(cx, cy - 16 * s), (cx + 5 * s, cy - 5 * s),
             (cx + 16 * s, cy), (cx + 5 * s, cy + 5 * s),
             (cx, cy + 16 * s), (cx - 5 * s, cy + 5 * s),
             (cx - 16 * s, cy), (cx - 5 * s, cy - 5 * s)], color)


def cloud(cv, cx, cy, s=1.0):
    cv.circle(cx, cy, 34 * s, WHITE, alpha=0.95)
    cv.circle(cx - 34 * s, cy + 8 * s, 26 * s, WHITE, alpha=0.95)
    cv.circle(cx + 34 * s, cy + 8 * s, 28 * s, WHITE, alpha=0.95)
    cv.ellipse(cx, cy + 14 * s, 62 * s, 22 * s, WHITE, alpha=0.95)


# ------------------------------------------------------------------- draw
def draw():
    cv = Canvas()
    # sky: soft blue to warm peach, sun glow top-left
    cv.vgrad((178, 222, 240), (255, 232, 196))
    cv.radial_glow(200, 170, 260, (255, 244, 200), 0.9)
    cloud(cv, 180, 190, 1.1)
    cloud(cv, 850, 150, 0.9)
    cloud(cv, 920, 330, 0.6)
    heart(cv, 880, 260, 34)
    heart(cv, 100, 290, 22)
    heart(cv, 950, 480, 20)
    sparkle(cv, 250, 300, 0.9)
    sparkle(cv, 800, 420, 0.7)
    sparkle(cv, 120, 520, 0.8)

    # floppy ears behind the head
    ear(cv, 235, 470, 105, 185, -24, flip=True)
    ear(cv, 789, 470, 105, 185, 24)
    # giant head — the focal point
    cv.ellipse(512, 430, 305, 272, FUR, outline=BROWN, outline_w=6)
    cv.ellipse(512, 330, 130, 78, CREAM, alpha=0.9)
    # top tuft
    cv.line(500, 168, 486, 128, BROWN, 8)
    cv.line(514, 162, 514, 118, BROWN, 8)
    cv.line(530, 168, 546, 130, BROWN, 8)
    # huge glossy eyes + lashes
    eye(cv, 398, 408, 66)
    eye(cv, 626, 408, 66)
    lashes(cv, 398, 408, 66, flip=True)
    lashes(cv, 626, 408, 66)
    # cream muzzle, nose, smile, tongue out
    cv.ellipse(512, 545, 195, 128, CREAM)
    nose_mouth(cv, 512, 505, nw=58)
    blush(cv, 330, 520)
    blush(cv, 694, 520)
    # pink bow on the right ear, butterfly resting on the left ear
    bow(cv, 706, 296, 0.85)
    butterfly(cv, 208, 296, 1.1, wing=(250, 190, 60))

    # soft mint blanket across the bottom, folded top edge
    cv.rrect(60, 660, 964, 1024, 46, (126, 199, 186), outline=BROWN,
             outline_w=6)
    cv.rrect(60, 660, 964, 730, 40, (168, 222, 208))
    for (x, y, r) in ((200, 800, 26), (420, 880, 30), (640, 800, 26),
                      (830, 880, 30), (310, 960, 24), (720, 960, 24),
                      (512, 760, 22), (120, 880, 20), (900, 780, 20)):
        cv.circle(x, y, r, (255, 241, 214), alpha=0.75)
    # daisies tucked on the blanket
    daisy(cv, 150, 910, 0.9)
    daisy(cv, 880, 920, 0.9)
    # paws gripping the blanket edge
    paw(cv, 330, 668, 74, 52)
    paw(cv, 694, 668, 74, 52)
    return cv


def validate(path):
    """Self-check the bounty gate on the written file: whole PNG,
    <= 1 MiB, <= 1024x1024, fully decodable. Raises on any failure."""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) > 1048576:
        raise SystemExit("validate: file too big: %d bytes" % len(data))
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("validate: not a PNG signature")
    if data[-12:] != b"\x00\x00\x00\x00IEND\xaeB`\x82":
        raise SystemExit("validate: PNG missing IEND (truncated)")
    pos = 8
    width = height = None
    idat = bytearray()
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        typ = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            width, height = struct.unpack(">II", body[:8])
            if body[8] != 8 or body[9] != 2:
                raise SystemExit("validate: expected 8-bit RGB PNG")
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
        pos += 12 + ln
    if width is None or width > 1024 or height > 1024:
        raise SystemExit("validate: bad dimensions %sx%s" % (width, height))
    raw = zlib.decompress(bytes(idat))
    expected = height * (1 + width * 3)
    if len(raw) != expected:
        raise SystemExit("validate: decoded %d bytes, expected %d"
                         % (len(raw), expected))
    print("validate: OK %dx%d, %d bytes, fully decodable"
          % (width, height, len(data)))
    return True


def output_dir():
    """MAKEFUN_OUTPUT_DIR first, then OUT_DIR, then /output."""
    for var in ("MAKEFUN_OUTPUT_DIR", "OUT_DIR"):
        d = os.environ.get(var)
        if d:
            return d
    return "/output"


def main():
    data = draw().to_png_bytes()
    out_dir = output_dir()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))
    validate(path)
    return path


if __name__ == "__main__":
    main()
