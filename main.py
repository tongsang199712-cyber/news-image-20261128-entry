#!/usr/bin/env python3
"""Draw one image summing up the world news of Saturday 28 November 2026.

Pure Python standard library. A small built-in 5x7 bitmap font, a tiny
raster canvas and a hand-written PNG encoder. Deterministic: the same code
always writes byte-identical output. No network, no files read, no fonts.

Writes entry.png to $MAKEFUN_OUTPUT_DIR (default /output).
"""
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (246, 241, 231)
INK = (20, 20, 20)
RED = (166, 30, 30)
NAVY = (31, 58, 95)
GREY = (90, 86, 78)
LIGHT = (232, 226, 214)
GOLD = (176, 132, 52)

# ------------------------------------------------------------------ font
# Glyphs are 7 rows of 5 cells; '1' is ink, '0' is blank. My own set.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is None:
                glyph = FONT.get(ch.upper())
            if glyph is None:
                glyph = FONT["?"]
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx - x

    def text_w(self, s, scale):
        return len(s) * 6 * scale


def wrap(text, scale, max_w):
    """Greedy word wrap; returns lines that all fit within max_w."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if len(trial) * 6 * scale <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(canvas, x, y, text, scale, max_w, color, leading=None):
    """Draw wrapped paragraph; returns y just below the last line."""
    if leading is None:
        leading = 7 * scale + 4
    for line in wrap(text, scale, max_w):
        canvas.text(x, y, line, scale, color)
        y += leading
    return y


def centered(canvas, y, s, scale, color):
    w = canvas.text_w(s, scale)
    canvas.text((W - w) // 2, y, s, scale, color)
    return y + 7 * scale


# ------------------------------------------------------------------ stories
# Verified 28 November 2026 headlines (AP / Reuters / CENTCOM reporting).
LEAD = {
    "kicker": "AFGHANISTAN - KUNAR PROVINCE",
    "head": "BLAST BESIDE SCHOOL KILLS 7 IN AFGHANISTAN",
    "body": ("An explosion at a depot storing mining explosives beside a middle "
             "school in Asadabad killed seven students and wounded about 99, "
             "officials said. The blast, blamed on negligence at the depot, "
             "shattered classrooms as pupils sat in morning lessons."),
}

GRID = [
    {
        "kicker": "GULF OF OMAN",
        "head": "US DISABLES SHIP IN GULF OF OMAN",
        "body": ("US forces disabled the Palau-flagged Pacific Archer after it "
                 "tried to run the naval blockade of Iran. Precision munitions "
                 "hit the stern; the crew was unharmed."),
    },
    {
        "kicker": "UKRAINE - RUSSIA",
        "head": "RECORD DRONE NIGHT OVER UKRAINE",
        "body": ("Russia said it shot down 1,246 Ukrainian drones overnight, "
                 "a record claim. Nine people were killed in Ukraine, and Kyiv "
                 "proposed a Black Sea ceasefire for food exports."),
    },
    {
        "kicker": "TAIWAN",
        "head": "TAIWAN VOTES AS CHINA WATCHES",
        "body": ("Taiwan held local elections in 22 cities and counties, with "
                 "a vote on nuclear power. The opposition KMT held Taipei as "
                 "China sent 33 warplanes around the island."),
    },
    {
        "kicker": "SAUDI ARABIA",
        "head": "MISSILE AIMED AT RIYADH SHOT DOWN",
        "body": ("Saudi defences intercepted a Houthi cruise missile aimed at "
                 "Riyadh, the third weapon type fired at the kingdom in 72 "
                 "hours. Pakistan and Turkey pledged support to Riyadh."),
    },
]

BOTTOM = [
    {
        "kicker": "AUSTRALIA",
        "head": "COALITION SWEEPS VICTORIA",
        "body": ("Australia's conservative Coalition won Victoria in a "
                 "landslide, ending 12 years of Labor rule in the state."),
    },
    {
        "kicker": "MYANMAR",
        "head": "STRIKE HITS MYANMAR WEDDING",
        "body": ("An airstrike on a wedding venue in Myanmar killed about 20 "
                 "people, witnesses said, in the latest attack on civilians."),
    },
]


# ------------------------------------------------------------------ layout
def draw():
    c = Canvas(W, H, PAPER)
    c.rect(0, 0, W, 10, NAVY)
    c.rect(0, H - 10, W, 10, NAVY)
    c.rect(0, 0, 10, H, NAVY)
    c.rect(W - 10, 0, 10, H, NAVY)

    # Masthead.
    y = 34
    centered(c, y, "THE WORLD TODAY", 7, INK)
    y = 34 + 7 * 7 + 10
    centered(c, y, "SATURDAY 28 NOVEMBER 2026", 3, RED)
    y += 7 * 3 + 12
    c.hline(28, y, W - 56, INK, 3)
    y += 10
    centered(c, y, "ONE DAY IN WORLD NEWS - SEVEN STORIES", 2, GREY)
    y += 7 * 2 + 12
    c.hline(28, y, W - 56, GOLD, 2)

    # Lead story.
    y += 16
    lead_top = y
    c.text(28, y, LEAD["kicker"], 2, RED)
    y += 7 * 2 + 8
    y = para(c, 28, y, LEAD["head"], 4, W - 56, INK, leading=7 * 4 + 6)
    y += 4
    y = para(c, 28, y, LEAD["body"], 2, W - 56, INK)
    y += 12
    c.hline(28, y, W - 56, INK, 2)
    lead_bottom = y

    # Grid of four stories, two columns by two rows.
    gy = lead_bottom + 18
    col_w = (W - 56 - 24) // 2
    row_h = 182
    for i, s in enumerate(GRID):
        gx = 28 + (i % 2) * (col_w + 24)
        gyi = gy + (i // 2) * row_h
        c.rect(gx, gyi, 5, 14, RED)
        c.text(gx + 12, gyi, s["kicker"], 2, RED)
        yy = gyi + 7 * 2 + 8
        yy = para(c, gx, yy, s["head"], 3, col_w, NAVY,
                  leading=7 * 3 + 5)
        yy += 2
        para(c, gx, yy, s["body"], 2, col_w, INK)
        if i % 2 == 0:
            c.rect(gx + col_w + 12, gyi, 1, row_h - 18, LIGHT)
    gy += 2 * row_h
    c.hline(28, gy, W - 56, INK, 2)

    # Bottom band: two stories side by side.
    by = gy + 16
    for i, s in enumerate(BOTTOM):
        bx = 28 + i * (col_w + 24)
        c.text(bx, by, s["kicker"], 2, RED)
        yy = by + 7 * 2 + 7
        yy = para(c, bx, yy, s["head"], 3, col_w, NAVY,
                  leading=7 * 3 + 5)
        yy += 2
        para(c, bx, yy, s["body"], 2, col_w, INK)
        if i == 0:
            c.rect(bx + col_w + 12, by, 1, 96, LIGHT)

    # Footer.
    fy = H - 52
    c.hline(28, fy, W - 56, GOLD, 2)
    centered(c, fy + 10, "28 NOVEMBER 2026 - FROM KUNAR TO TAIPEI", 2, GREY)
    return c


# ------------------------------------------------------------------ PNG
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(c):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += c.px[yy * W * 3:(yy + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = encode_png(draw())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
