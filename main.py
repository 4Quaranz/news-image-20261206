#!/usr/bin/env python3
"""News in one image: Sunday 6 December 2026 (latest verified world news).

Draws a 1024x1024 newspaper front page with the Python standard library
only: no network, no wall clock, no randomness, so two runs write
identical bytes.

The news is the world news reported on 5-6 December 2026 (Al Jazeera,
BBC, Reuters, AP, WSJ, CNN, Chess.com, NBC Sports): five tankers afire
in the Strait of Hormuz on 6 December, the F-16 down near Hormuz, fresh
Russian strikes on Ukraine, the Fort Hood execution, Bolton jailed,
Bitcoin's crash, Gambia voting with marbles, and the chess title race.
The edition is dated honestly Sunday 6 December 2026, the competition
day, and its footer says the news was reported 5-6 December.
"""
import binascii
import os
import struct
import sys
import zlib

W = 1024
H = 1024

PAPER = (247, 242, 231)
INK = (26, 26, 26)
NAVY = (20, 49, 92)
RED = (164, 19, 60)
GREY = (96, 90, 80)
RULE = (178, 168, 148)
WHITE = (250, 248, 243)

# ------------------------------------------------------------------ font
# 5x7 bitmap glyphs, hand-typed for this entry. '#' = ink, '.' = empty.
# One blank pixel column follows each glyph; draw_text uppercases input.
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", "..#..", "..#.."),
    ",": (".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."),
    ":": (".....", "..#..", ".....", ".....", "..#..", ".....", "....."),
    ";": (".....", "..#..", ".....", ".....", "..#..", "..#..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "(": ("..#..", ".#...", ".#...", ".#...", ".#...", ".#...", "..#.."),
    ")": ("..#..", "...#.", "...#.", "...#.", "...#.", "...#.", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", ".#..#", "#...#"),
    "&": (".###.", "#...#", "#...#", ".#.#.", "#.#..", "#..#.", ".##.#"),
    "•": (".....", ".....", ".###.", ".###.", ".###.", ".....", "....."),
}


def text_width(text, scale):
    """Pixel width of text at scale (no trailing gap)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def wrap(text, max_width, scale):
    """Greedy word wrap; returns lines that fit max_width."""
    lines = []
    cur = ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Page:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                off = base + (xx - x0) * 3
                self.px[off:off + 3] = bytes(color)

    def rule(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def text(self, x, y, text, scale, color, bold=False):
        """Draw text; the font is all caps, so input is uppercased."""
        text = text.upper()
        cx = x
        for ch in text:
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        px = cx + col * scale
                        py = y + row * scale
                        self.rect(px, py, scale, scale, color)
                        if bold:
                            self.rect(px + 1, py, scale, scale, color)
            cx += 6 * scale
        return cx

    def block(self, x, y, text, max_width, scale, color, bold=False,
              leading=None):
        """Wrapped text block; returns y just below the last line."""
        if leading is None:
            leading = 7 * scale + 4
        for line in wrap(text, max_width, scale):
            self.text(x, y, line, scale, color, bold=bold)
            y += leading
        return y


def save_png(page, path):
    raw = bytearray()
    for yy in range(page.h):
        raw.append(0)  # filter: none
        start = yy * page.w * 3
        raw += page.px[start:start + page.w * 3]
    data = zlib.compress(bytes(raw), 9)

    def chunk(tag, payload):
        out = struct.pack(">I", len(payload)) + tag + payload
        out += struct.pack(">I", binascii.crc32(tag + payload) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", page.w, page.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --------------------------------------------------------------- content
# All stories verified from search results on 6 Dec 2026 (Al Jazeera,
# BBC, Reuters, AP, WSJ, CNN, Chess.com, NBC Sports). Items dated 6 Dec
# are the Hormuz tanker fires, the overnight Ukraine strikes and the
# Gambia result due today; the rest was reported 5 Dec.
LEAD_KICKER = "STRAIT OF HORMUZ  •  LEAD STORY"
LEAD_HEAD = "FIVE TANKERS AFIRE IN STRAIT OF HORMUZ"
LEAD_BRIEF = ("Iran's Guard says five tankers exploded in illicit oil "
              "transfers; AP could not verify the claim.")

SECOND = [
    ("US - HORMUZ",
     "F-16 DOWN, PILOT SAVED BY DRONE BOAT",
     "Jet went down Dec 4; pilot rescued by an unmanned boat off Oman."),
    ("UKRAINE",
     "12 KILLED IN OVERNIGHT RUSSIAN STRIKES",
     "Kyiv and Kaniv hit; 123 drones and 25 cruise missiles launched."),
]

SECTIONS = [
    ("EUROPE", [
        ("MI6 WARNS OF AI CATASTROPHE RISK",
         "Spy chief: AI may speed up weapons."),
        ("GREECE TAX SITE HIT BY CYBER-ATTACK",
         "Site taken offline; probe under way."),
        ("3 DIE IN CHANNEL CROSSINGS",
         "Girl, 11, among dead in two days."),
    ]),
    ("AMERICAS", [
        ("FORT HOOD KILLER EXECUTED",
         "First US military execution since 1961."),
        ("BOLTON JAILED FOR 6 MONTHS",
         "Ex-adviser fined $2.25m over secrets."),
        ("EPSTEIN BILL REACHES TRUMP",
         "House 419-4; Senate unanimous."),
    ]),
    ("ASIA", [
        ("PUTIN VOWS INDIA UNINTERRUPTED OIL",
         "Modi summit defies US tariffs."),
        ("INDIA HIKES RATE TO 6 PERCENT",
         "RBI lifts repo by 50 points."),
        ("CHINA TUNNEL FIRE KILLS 26",
         "Truck driver arrested after blaze."),
    ]),
    ("MIDDLE EAST & AFRICA", [
        ("PAKISTAN MINE ATTACK KILLS 8",
         "Three foreigners among the dead."),
        ("GAZA FLOODS HIT 12 CAMPS",
         "WHO warns of meningitis outbreak."),
        ("GAMBIA VOTES WITH MARBLES",
         "Barrow seeks third term; result due."),
    ]),
    ("MARKETS & TECH", [
        ("BITCOIN CRASHES TO $43,000",
         "Quantum fears fuel 18% plunge."),
        ("NVIDIA SINKS 9% ON FILING DELAY",
         "Nasdaq falls 2.6% in tech rout."),
        ("US LOSES 6,000 JOBS IN NOVEMBER",
         "Payrolls miss; Fed hike priced in."),
    ]),
    ("SPORT & CULTURE", [
        ("GUKESH DRAWS GAME 9, TRAILS 5.5-3.5",
         "Sindarov misses win; Game 10 today."),
        ("UTAH STUNS TEXAS TECH 34-33",
         "Last-gasp TD seals Big 12 title."),
        ("MAN CITY HELD 1-1 AT BRENTFORD",
         "Title race stumbles again."),
    ]),
]

TODAY = ("TODAY - SUNDAY 6 DECEMBER: GAMBIA RESULT DUE, "
         "CHESS GAME 10, CFP BRACKET OUT")
FOOTER = ("SOURCES: AL JAZEERA BBC REUTERS AP WSJ CNN  •  "
          "NEWS REPORTED 5-6 DEC 2026")


# ---------------------------------------------------------------- layout
def build():
    pg = Page(W, H, PAPER)
    mx = 28                      # side margin
    cw = W - 2 * mx              # content width = 968
    y = 0

    # Masthead band.
    pg.rect(0, 0, W, 92, NAVY)
    title = "THE WORLD IN ONE PAGE"
    pg.text((W - text_width(title, 5)) // 2, 24, title, 5, WHITE, bold=True)
    y = 92
    # Date strip.
    pg.rect(0, y, W, 34, INK)
    pg.text(mx, y + 8, "SUNDAY 6 DECEMBER 2026", 2, WHITE, bold=True)
    right = "WORLD NEWS IN ONE IMAGE"
    pg.text(W - mx - text_width(right, 2), y + 8, right, 2, WHITE)
    y += 34
    pg.rule(0, y, W, RULE, 2)
    y += 14

    # Lead story.
    pg.text(mx, y, LEAD_KICKER, 2, RED, bold=True)
    y += 22
    y = pg.block(mx, y, LEAD_HEAD, cw, 4, INK, bold=True, leading=36)
    y += 4
    y = pg.block(mx, y, LEAD_BRIEF, cw, 2, GREY, leading=15)
    y += 12
    pg.rule(mx, y, cw, RULE, 2)
    y += 14

    # Second row: two stories side by side.
    col_w = (cw - 20) // 2
    row_top = y
    row_bottom = row_top
    for i, (kicker, head, brief) in enumerate(SECOND):
        x = mx + i * (col_w + 20)
        yy = row_top
        pg.text(x, yy, kicker, 2, RED, bold=True)
        yy += 20
        yy = pg.block(x, yy, head, col_w, 3, INK, bold=True, leading=26)
        yy += 2
        yy = pg.block(x, yy, brief, col_w, 2, GREY, leading=15)
        row_bottom = max(row_bottom, yy)
    y = row_bottom + 10
    pg.rule(mx, y, cw, RULE, 2)
    y += 12

    # Section grid: 2 columns x 3 rows. Leading 18 gives a 4 px gap
    # between the 14 px glyph rows so heads and briefs never touch.
    cell_w = (cw - 20) // 2
    cell_h = 168
    for row in range(3):
        for col in range(2):
            idx = row * 2 + col
            name, items = SECTIONS[idx]
            x = mx + col * (cell_w + 20)
            top = y + row * cell_h
            pg.rect(x, top, cell_w, 24, NAVY)
            pg.text(x + 8, top + 5, name, 2, WHITE, bold=True)
            yy = top + 32
            for head, brief in items:
                yy = pg.block(x, yy, head, cell_w, 2, INK, bold=True,
                              leading=18)
                yy = pg.block(x, yy, brief, cell_w, 2, GREY, leading=18)
                yy += 8
            pg.rule(x, top + cell_h - 8, cell_w, RULE, 1)
    y += 3 * cell_h + 4

    # Today strip.
    pg.rect(mx, y, cw, 34, RED)
    pg.text(mx + 10, y + 9, TODAY, 2, WHITE, bold=True)
    y += 34 + 10

    # Footer.
    pg.text(mx, y, FOOTER, 2, GREY)
    y += 16
    if y > H:
        raise SystemExit("layout overflow: used %d of %d px" % (y, H))
    return pg


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output/entry.png")
    if out_dir.endswith(".png"):
        path = out_dir
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    else:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
    pg = build()
    size = save_png(pg, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))
    return 0


if __name__ == "__main__":
    sys.exit(main())
