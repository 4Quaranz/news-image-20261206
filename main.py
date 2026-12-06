#!/usr/bin/env python3
"""The World in One Page -- Sunday 6 December 2026.

A one-page newspaper front page that sums up 21 verified world-news
stories from 5-6 December 2026 in a single 1024x1024 PNG. Only the
Python standard library is used: a hand-built 5x7 bitmap font draws
every letter, and the PNG file itself is encoded by hand with zlib
and CRC checks, so the program needs no third-party package, no
network, no clock and no randomness. Running it twice writes
byte-identical files, which is what the competition requires.

Layout, top to bottom: navy masthead, black date strip, the lead
story, two second-row stories, six sections with three stories each,
a red "today" strip and a sources footer. All story text is embedded
below as data; nothing is fetched at run time.
"""

import os
import struct
import zlib
from binascii import crc32

WIDTH = 1024
HEIGHT = 1024
OUT_PATH = "/output/entry.png"

CREAM = (247, 241, 222)
INK = (18, 18, 18)
GREY = (96, 94, 88)
NAVY = (16, 42, 90)
CRIMSON = (164, 18, 52)
WHITE = (255, 255, 255)
RULE = (178, 168, 148)
BLACK = (10, 10, 10)

MARGIN = 20
COL_W = 480
GUTTER = 24
RIGHT = WIDTH - MARGIN
CONTENT_W = RIGHT - MARGIN


# ---------------------------------------------------------------- font
# A 5x7 bitmap font, drawn by hand. Each glyph is seven rows; each row
# is a five-bit integer, most significant bit on the left. Only the
# characters the newspaper needs are defined; anything else renders
# as a blank, so text is normalised before drawing.
GLYPHS = {
    "A": (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    "D": (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    "E": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    "H": (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "J": (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    "K": (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    "X": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "0": (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    "3": (0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110),
    "4": (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    "8": (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    " ": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
    ".": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100),
    ",": (0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b00100, 0b01000),
    ":": (0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b01100, 0b00000),
    ";": (0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b00100, 0b01000),
    "!": (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100),
    "?": (0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0b00000, 0b00100),
    "'": (0b00100, 0b00100, 0b01000, 0b00000, 0b00000, 0b00000, 0b00000),
    '"': (0b01010, 0b01010, 0b01010, 0b00000, 0b00000, 0b00000, 0b00000),
    "-": (0b00000, 0b00000, 0b00000, 0b01110, 0b00000, 0b00000, 0b00000),
    "/": (0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    "(": (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ")": (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    "+": (0b00000, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0b00000),
    "=": (0b00000, 0b00000, 0b11111, 0b00000, 0b11111, 0b00000, 0b00000),
    "%": (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    "&": (0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    "$": (0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    "\u2022": (0b00000, 0b00000, 0b01100, 0b01100, 0b01100, 0b00000, 0b00000),
}

BLANK = (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000)


def normalise(text):
    """Upper-case the text and fold lookalike punctuation onto glyphs."""
    return (
        text.upper()
        .replace("\u2019", "'")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )


def glyph_for(char):
    return GLYPHS.get(char, BLANK)


# ---------------------------------------------------------------- canvas
class Page:
    """A plain RGB canvas with rectangle and bitmap-text drawing."""

    def __init__(self, width, height, paper):
        self.width = width
        self.height = height
        self.pixels = bytearray([paper[0], paper[1], paper[2]] * (width * height))

    def _offset(self, x, y):
        return (y * self.width + x) * 3

    def rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            start = self._offset(x0, yy)
            self.pixels[start:start + len(row)] = row

    def hline(self, y, colour):
        self.rect(MARGIN, y, CONTENT_W, 2, colour)

    def text_width(self, text, scale):
        return len(normalise(text)) * 6 * scale - scale

    def text(self, x, y, text, colour, scale):
        """Draw text at (x, y); every glyph is scaled up by `scale`."""
        cx = x
        for char in normalise(text):
            rows = glyph_for(char)
            for row_i, bits in enumerate(rows):
                for col_i in range(5):
                    if bits >> (4 - col_i) & 1:
                        self.rect(
                            cx + col_i * scale,
                            y + row_i * scale,
                            scale,
                            scale,
                            colour,
                        )
            cx += 6 * scale

    def centred_text(self, y, text, colour, scale):
        w = self.text_width(text, scale)
        self.text((self.width - w) // 2, y, text, colour, scale)

    def wrap(self, text, max_width, scale):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        words = normalise(text).split(" ")
        lines = []
        current = ""
        for word in words:
            trial = word if not current else current + " " + word
            if self.text_width(trial, scale) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines


# ------------------------------------------------------------------ png
def _chunk(kind, data):
    body = kind + data
    return (
        struct.pack(">I", len(data))
        + body
        + struct.pack(">I", crc32(body) & 0xFFFFFFFF)
    )


def write_png(path, page):
    raw = bytearray()
    stride = page.width * 3
    for y in range(page.height):
        raw.append(0)
        raw += page.pixels[y * stride:(y + 1) * stride]
    header = struct.pack(">IIBBBBB", page.width, page.height, 8, 2, 0, 0, 0)
    blob = b"\x89PNG\r\n\x1a\n"
    blob += _chunk(b"IHDR", header)
    blob += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    blob += _chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(blob)
    return len(blob)


# ------------------------------------------------------------------ news
# (kicker, headline, brief) for the lead story.
LEAD = (
    "STRAIT OF HORMUZ \u2022 LEAD STORY",
    "FIVE TANKERS AFIRE IN STRAIT OF HORMUZ",
    "IRAN'S GUARD SAYS FIVE TANKERS EXPLODED IN ILLICIT OIL TRANSFERS; "
    "AP COULD NOT VERIFY THE CLAIM.",
)

# Two stories in the row under the lead: (kicker, headline, brief).
SECOND_ROW = [
    (
        "US - HORMUZ",
        "F-16 DOWN, PILOT SAVED BY DRONE BOAT",
        "JET WENT DOWN DEC 4; PILOT RESCUED BY AN UNMANNED BOAT OFF OMAN.",
    ),
    (
        "UKRAINE",
        "12 KILLED IN OVERNIGHT RUSSIAN STRIKES",
        "KYIV AND KANIV HIT; 123 DRONES AND 25 CRUISE MISSILES LAUNCHED.",
    ),
]

# Six sections, three stories each: (section name, [(headline, brief)]).
SECTIONS = [
    (
        "EUROPE",
        [
            ("MI6 WARNS OF AI CATASTROPHE RISK", "SPY CHIEF: AI MAY SPEED UP WEAPONS."),
            ("GREECE TAX SITE HIT BY CYBER-ATTACK", "SITE TAKEN OFFLINE; PROBE UNDER WAY."),
            ("3 DIE IN CHANNEL CROSSINGS", "GIRL, 11, AMONG DEAD IN TWO DAYS."),
        ],
    ),
    (
        "AMERICAS",
        [
            ("FORT HOOD KILLER EXECUTED", "FIRST US MILITARY EXECUTION SINCE 1961."),
            ("BOLTON JAILED FOR 6 MONTHS", "EX-ADVISER FINED $2.25M OVER SECRETS."),
            ("EPSTEIN BILL REACHES TRUMP", "HOUSE 419-4; SENATE UNANIMOUS."),
        ],
    ),
    (
        "ASIA",
        [
            ("PUTIN VOWS INDIA UNINTERRUPTED OIL", "MODI SUMMIT DEFIES US TARIFFS."),
            ("INDIA HIKES RATE TO 6 PERCENT", "RBI LIFTS REPO BY 50 POINTS."),
            ("CHINA TUNNEL FIRE KILLS 26", "TRUCK DRIVER ARRESTED AFTER BLAZE."),
        ],
    ),
    (
        "MIDDLE EAST & AFRICA",
        [
            ("PAKISTAN MINE ATTACK KILLS 8", "THREE FOREIGNERS AMONG THE DEAD."),
            ("GAZA FLOODS HIT 12 CAMPS", "WHO WARNS OF MENINGITIS OUTBREAK."),
            ("GAMBIA VOTES WITH MARBLES", "BARROW SEEKS THIRD TERM; RESULT DUE."),
        ],
    ),
    (
        "MARKETS & TECH",
        [
            ("BITCOIN CRASHES TO $43,000", "QUANTUM FEARS FUEL 18% PLUNGE."),
            ("NVIDIA SINKS 9% ON FILING DELAY", "NASDAQ FALLS 2.6% IN TECH ROUT."),
            ("US LOSES 6,000 JOBS IN NOVEMBER", "PAYROLLS MISS; FED HIKE PRICED IN."),
        ],
    ),
    (
        "SPORT & CULTURE",
        [
            ("GUKESH DRAWS GAME 9, TRAILS 5.5-3.5", "SINDAROV MISSES WIN; GAME 10 TODAY."),
            ("UTAH STUNS TEXAS TECH 34-33", "LAST-GASP TD SEALS BIG 12 TITLE."),
            ("MAN CITY HELD 1-1 AT BRENTFORD", "TITLE RACE STUMBLES AGAIN."),
        ],
    ),
]

TODAY_LINE = (
    "TODAY - SUNDAY 6 DECEMBER: GAMBIA RESULT DUE, CHESS GAME 10, "
    "CFP BRACKET OUT"
)

FOOTER_LINE = (
    "SOURCES: AL JAZEERA BBC REUTERS AP WSJ CNN \u2022 "
    "NEWS REPORTED 5-6 DEC 2026"
)

STORY_COUNT = 1 + len(SECOND_ROW) + sum(len(items) for _, items in SECTIONS)


# --------------------------------------------------------------- drawing
def draw_masthead(page):
    page.rect(0, 0, WIDTH, 96, NAVY)
    page.centred_text(30, "THE WORLD IN ONE PAGE", WHITE, 5)
    page.rect(0, 96, WIDTH, 32, BLACK)
    page.text(MARGIN, 107, "SUNDAY 6 DECEMBER 2026", WHITE, 2)
    right = "WORLD NEWS IN ONE IMAGE"
    page.text(RIGHT - page.text_width(right, 2), 107, right, WHITE, 2)


def draw_lead(page):
    kicker, headline, brief = LEAD
    page.text(MARGIN, 142, kicker, CRIMSON, 2)
    head_lines = page.wrap(headline, CONTENT_W, 4)
    hy = 164
    for line in head_lines:
        page.text(MARGIN, hy, line, INK, 4)
        hy += 30
    lines = page.wrap(brief, CONTENT_W, 2)
    y = hy + 6
    for line in lines:
        page.text(MARGIN, y, line, GREY, 2)
        y += 18
    page.hline(240, RULE)


def draw_second_row(page):
    for index, (kicker, headline, brief) in enumerate(SECOND_ROW):
        x = MARGIN + index * (COL_W + GUTTER)
        page.text(x, 254, kicker, CRIMSON, 2)
        lines = page.wrap(headline, COL_W, 3)
        y = 276
        for line in lines:
            page.text(x, y, line, INK, 3)
            y += 25
        brief_lines = page.wrap(brief, COL_W, 2)
        y += 6
        for line in brief_lines:
            page.text(x, y, line, GREY, 2)
            y += 18
    page.hline(364, RULE)


def draw_sections(page):
    left_x = MARGIN
    right_x = MARGIN + COL_W + GUTTER
    row_y = 376
    row_h = 186
    for row in range(3):
        for col in range(2):
            name, items = SECTIONS[row * 2 + col]
            x = left_x if col == 0 else right_x
            y = row_y + row * row_h
            page.rect(x, y, COL_W, 24, NAVY)
            page.text(x + 8, y + 5, name, WHITE, 2)
            item_y = y + 32
            for headline, brief in items:
                head_lines = page.wrap(headline, COL_W, 2)
                hy = item_y
                for line in head_lines:
                    page.text(x, hy, line, INK, 2)
                    hy += 17
                page.text(x, hy + 1, brief, GREY, 2)
                item_y += 52


def draw_today_and_footer(page):
    page.rect(0, 942, WIDTH, 30, CRIMSON)
    page.text(MARGIN, 950, TODAY_LINE, WHITE, 2)
    page.text(MARGIN, 984, FOOTER_LINE, GREY, 2)


def build_page():
    page = Page(WIDTH, HEIGHT, CREAM)
    draw_masthead(page)
    draw_lead(page)
    draw_second_row(page)
    draw_sections(page)
    draw_today_and_footer(page)
    return page


def main():
    assert STORY_COUNT == 21, "expected 21 stories, got %d" % STORY_COUNT
    page = build_page()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    size = write_png(OUT_PATH, page)
    print("wrote %s (%d bytes, %dx%d)" % (OUT_PATH, size, WIDTH, HEIGHT))


if __name__ == "__main__":
    main()
