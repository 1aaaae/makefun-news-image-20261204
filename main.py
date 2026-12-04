#!/usr/bin/env python3
"""Deterministic standard-library generator for the Dec 4, 2026 news image.

The program uses only Python's standard library. It renders a fixed
1024x1024 RGB image with a small stroke font, downsamples it for smoother
edges, and encodes PNG bytes directly with zlib/struct. No network, random
values, system fonts, or current-time values are used.
"""

from __future__ import annotations

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
SUPERSAMPLE = 2
DEFAULT_OUTPUT = "/output/entry.png"

BG = (7, 17, 31)
PANEL = (13, 32, 54)
PANEL_LINE = (48, 92, 132)
TEXT = (245, 249, 255)
MUTED = (178, 198, 219)
ACCENT = (255, 201, 71)
CYAN = (80, 205, 255)
GREEN = (94, 234, 176)
RED = (255, 107, 107)
VIOLET = (184, 151, 255)
DOT = (24, 55, 84)


def _ellipse(cx: float, cy: float, rx: float, ry: float, start: float = 0.0, end: float = 360.0, steps: int = 28):
    return [
        (cx + rx * math.cos(math.radians(start + (end - start) * i / steps)), cy + ry * math.sin(math.radians(start + (end - start) * i / steps)))
        for i in range(steps + 1)
    ]


# Stroke glyphs use a 6-unit-wide grid. Cap height is y=0..9, x-height is
# y=3..9, and descenders may reach y=11. Each glyph is a list of polylines.
GLYPHS = {
    " ": [],
    "A": [[(0, 9), (3, 0), (6, 9)], [(1.2, 6), (4.8, 6)]],
    "B": [[(0, 0), (0, 9)], [(0, 0), (4, 0), (6, 1.5), (6, 3), (4, 4.5), (0, 4.5)], [(0, 4.5), (4.5, 4.5), (6, 6), (6, 7.5), (4.5, 9), (0, 9)]],
    "C": [[(6, 2), (4, 0.4), (2, 0), (0.5, 2), (0, 4.5), (0.5, 7), (2, 9), (4, 9), (6, 7)]],
    "D": [[(0, 0), (0, 9)], [(0, 0), (3.5, 0), (6, 2.5), (6, 6.5), (3.5, 9), (0, 9)]],
    "E": [[(6, 0), (0, 0), (0, 9), (6, 9)], [(0, 4.5), (4.5, 4.5)]],
    "F": [[(6, 0), (0, 0), (0, 9)], [(0, 4.5), (4.5, 4.5)]],
    "G": [[(6, 2), (4, 0.4), (2, 0), (0.5, 2), (0, 4.5), (0.5, 7), (2, 9), (4, 9), (6, 7), (6, 5.5), (3.2, 5.5)]],
    "H": [[(0, 0), (0, 9)], [(6, 0), (6, 9)], [(0, 4.5), (6, 4.5)]],
    "I": [[(1, 0), (5, 0)], [(3, 0), (3, 9)], [(1, 9), (5, 9)]],
    "J": [[(6, 0), (6, 7), (4, 9), (1, 9), (0, 7)]],
    "K": [[(0, 0), (0, 9)], [(6, 0), (0, 5)], [(1.5, 4), (6, 9)]],
    "L": [[(0, 0), (0, 9), (6, 9)]],
    "M": [[(0, 9), (0, 0), (3, 5), (6, 0), (6, 9)]],
    "N": [[(0, 9), (0, 0), (6, 9), (6, 0)]],
    "O": [_ellipse(3, 4.5, 3, 4.5)],
    "P": [[(0, 9), (0, 0), (4, 0), (6, 1.5), (6, 3.2), (4, 4.8), (0, 4.8)]],
    "Q": [_ellipse(3, 4.5, 3, 4.5), [(4, 7), (6.4, 10)]],
    "R": [[(0, 9), (0, 0), (4, 0), (6, 1.5), (6, 3.2), (4, 4.8), (0, 4.8)], [(3, 4.8), (6, 9)]],
    "S": [[(6, 2), (4, 0.2), (1.2, 0), (0, 2), (1, 4), (5, 5), (6, 7), (4, 9), (1, 9), (0, 7)]],
    "T": [[(0, 0), (6, 0)], [(3, 0), (3, 9)]],
    "U": [[(0, 0), (0, 7), (2, 9), (4, 9), (6, 7), (6, 0)]],
    "V": [[(0, 0), (3, 9), (6, 0)]],
    "W": [[(0, 0), (1.5, 9), (3, 3), (4.5, 9), (6, 0)]],
    "X": [[(0, 0), (6, 9)], [(6, 0), (0, 9)]],
    "Y": [[(0, 0), (3, 4), (6, 0)], [(3, 4), (3, 9)]],
    "Z": [[(0, 0), (6, 0), (0, 9), (6, 9)]],
    "a": [[(5, 4), (3, 3), (1, 4), (1, 7), (3, 9), (5, 8)], [(5, 3), (5, 9)]],
    "b": [[(0, 0), (0, 9)], [(0, 5), (3, 3), (5, 5), (5, 7), (3, 9), (0, 8)]],
    "c": [[(5, 4), (3, 3), (1, 5), (1, 7), (3, 9), (5, 8)]],
    "d": [[(5, 0), (5, 9)], [(5, 5), (3, 3), (1, 5), (1, 7), (3, 9), (5, 8)]],
    "e": [[(1, 6), (5, 6), (5, 4), (3, 3), (1, 5), (1, 7), (3, 9), (5, 8)]],
    "f": [[(4.5, 0.5), (3, 0), (2, 1.5), (2, 9)], [(0, 4), (4, 4)]],
    "g": [[(5, 5), (3, 3), (1, 5), (1, 7), (3, 9), (5, 8)], [(5, 3), (5, 10), (3, 11), (1, 10)]],
    "h": [[(0, 0), (0, 9)], [(0, 5), (2, 3), (5, 4), (5, 9)]],
    "i": [[(1.5, 3), (1.5, 9)], [(1.5, 1)]],
    "j": [[(2.5, 3), (2.5, 10), (1, 11), (0, 10)], [(2.5, 1)]],
    "k": [[(0, 0), (0, 9)], [(5, 3), (0, 6)], [(1.2, 5.4), (5, 9)]],
    "l": [[(1.5, 0), (1.5, 9), (3.5, 9)]],
    "m": [[(0, 3), (0, 9)], [(0, 5), (1.5, 3), (3, 5), (3, 9)], [(3, 5), (4.5, 3), (6, 5), (6, 9)]],
    "n": [[(0, 3), (0, 9)], [(0, 5), (2, 3), (5, 4), (5, 9)]],
    "o": [_ellipse(3, 6, 2.7, 3)],
    "p": [[(0, 3), (0, 11)], [(0, 5), (3, 3), (5, 5), (5, 7), (3, 9), (0, 8)]],
    "q": [[(5, 3), (5, 11)], [(5, 5), (3, 3), (1, 5), (1, 7), (3, 9), (5, 8)]],
    "r": [[(0, 3), (0, 9)], [(0, 5), (2, 3), (4, 3), (5, 5)]],
    "s": [[(5, 4), (3.5, 3), (1.2, 3.2), (1, 5), (3, 6), (5, 7), (4, 9), (1.5, 9), (0.5, 8)]],
    "t": [[(3, 1), (3, 8), (5, 9)], [(1, 4), (5, 4)]],
    "u": [[(0, 3), (0, 7), (2, 9), (5, 8)], [(5, 3), (5, 9)]],
    "v": [[(0, 3), (3, 9), (6, 3)]],
    "w": [[(0, 3), (1.5, 9), (3, 5), (4.5, 9), (6, 3)]],
    "x": [[(0, 3), (6, 9)], [(6, 3), (0, 9)]],
    "y": [[(0, 3), (3, 7), (6, 3)], [(3, 7), (2, 11)]],
    "z": [[(0, 3), (6, 3), (0, 9), (6, 9)]],
    "0": [_ellipse(3, 4.5, 2.8, 4.5)],
    "1": [[(1.5, 2), (3.5, 0), (3.5, 9)], [(1, 9), (5.5, 9)]],
    "2": [[(0.5, 2), (2, 0.2), (4.5, 0.5), (5.5, 2.5), (0, 9), (6, 9)]],
    "3": [[(0.5, 1.5), (3, 0), (5.5, 1.5), (4, 4), (1.5, 4.5)], [(4, 4), (5.5, 6), (4.5, 9), (1.5, 9), (0.5, 7.5)]],
    "4": [[(4, 9), (4, 0), (0, 6), (6, 6)]],
    "5": [[(6, 0), (1, 0), (1, 4), (4, 4), (6, 6), (4.5, 9), (1, 9), (0, 7)]],
    "6": [[(5, 1.5), (2, 0.5), (0.5, 3), (0, 7), (2, 9), (4.5, 9), (6, 7), (4.5, 4.8), (1.5, 5)]],
    "7": [[(0, 0), (6, 0), (2.5, 9)]],
    "8": [_ellipse(3, 2.4, 2.4, 2.4), _ellipse(3, 6.8, 2.8, 2.4)],
    "9": [[(1, 7.5), (4, 8.5), (5.5, 6), (6, 2), (4, 0), (1.5, 0), (0, 2), (1.5, 4.2), (4.5, 4)]],
    ".": [[(1.5, 9)]],
    ",": [[(1.5, 9), (1, 11)]],
    ";": [[(1.5, 5)], [(1.5, 9), (1, 11)]],
    ":": [[(1.5, 4)], [(1.5, 9)]],
    "'": [[(1.5, 0), (1.2, 2.5)]],
    "-": [[(0.5, 5), (5.5, 5)]],
    "/": [[(5.5, 0), (0.5, 9)]],
    "%": [_ellipse(1.8, 2.2, 1.6, 2.2), _ellipse(4.4, 6.8, 1.6, 2.2), [(5.5, 0), (0.5, 9)]],
    "$": [[(3, 0), (3, 9)], [(5.5, 2), (3.5, 0.2), (1, 1), (0.5, 3), (3, 4.8), (5.5, 6), (4.5, 9), (1, 8.8), (0.5, 7)]],
}

ADVANCES = {" ": 4.0, "i": 4.4, "j": 4.4, "l": 4.4, ".": 4.4, ",": 4.4, ":": 4.4, ";": 4.4, "'": 4.4, "-": 5.2, "m": 8.4, "w": 8.4, "M": 8.4, "W": 8.4, "%": 9.0}
DEFAULT_ADVANCE = 7.6


class Canvas:
    def __init__(self) -> None:
        self.width = WIDTH * SUPERSAMPLE
        self.height = HEIGHT * SUPERSAMPLE
        self.pixels = bytearray(bytes(BG) * (self.width * self.height))

    def _set(self, x: int, y: int, color) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i : i + 3] = bytes(color)

    def fill_rect(self, x: float, y: float, w: float, h: float, color) -> None:
        x0 = max(0, int(round(x * SUPERSAMPLE)))
        y0 = max(0, int(round(y * SUPERSAMPLE)))
        x1 = min(self.width, int(round((x + w) * SUPERSAMPLE)))
        y1 = min(self.height, int(round((y + h) * SUPERSAMPLE)))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.pixels[i : i + len(row)] = row

    def fill_rounded_rect(self, x: float, y: float, w: float, h: float, radius: float, color) -> None:
        x0 = int(round(x * SUPERSAMPLE))
        y0 = int(round(y * SUPERSAMPLE))
        x1 = int(round((x + w) * SUPERSAMPLE))
        y1 = int(round((y + h) * SUPERSAMPLE))
        r = int(round(radius * SUPERSAMPLE))
        row_color = bytes(color)
        for yy in range(max(0, y0), min(self.height, y1)):
            inset = 0
            if yy < y0 + r:
                dy = (y0 + r) - yy
                inset = int(round(r - math.sqrt(max(0, r * r - dy * dy))))
            elif yy >= y1 - r:
                dy = yy - (y1 - r - 1)
                inset = int(round(r - math.sqrt(max(0, r * r - dy * dy))))
            xs = max(0, x0 + inset)
            xe = min(self.width, x1 - inset)
            if xe > xs:
                i = (yy * self.width + xs) * 3
                self.pixels[i : i + (xe - xs) * 3] = row_color * (xe - xs)

    def fill_circle(self, cx: float, cy: float, radius: float, color) -> None:
        cx *= SUPERSAMPLE
        cy *= SUPERSAMPLE
        r = radius * SUPERSAMPLE
        x0 = int(math.floor(cx - r))
        x1 = int(math.ceil(cx + r))
        y0 = int(math.floor(cy - r))
        y1 = int(math.ceil(cy + r))
        r2 = r * r
        for yy in range(y0, y1 + 1):
            dy = yy + 0.5 - cy
            for xx in range(x0, x1 + 1):
                dx = xx + 0.5 - cx
                if dx * dx + dy * dy <= r2:
                    self._set(xx, yy, color)

    def circle_outline(self, cx: float, cy: float, radius: float, width: float, color) -> None:
        cx *= SUPERSAMPLE
        cy *= SUPERSAMPLE
        r = radius * SUPERSAMPLE
        half = width * SUPERSAMPLE / 2
        x0 = int(math.floor(cx - r - half))
        x1 = int(math.ceil(cx + r + half))
        y0 = int(math.floor(cy - r - half))
        y1 = int(math.ceil(cy + r + half))
        for yy in range(y0, y1 + 1):
            dy = yy + 0.5 - cy
            for xx in range(x0, x1 + 1):
                dx = xx + 0.5 - cx
                if abs(math.sqrt(dx * dx + dy * dy) - r) <= half:
                    self._set(xx, yy, color)

    def draw_line(self, x1: float, y1: float, x2: float, y2: float, width: float, color) -> None:
        ax = x1 * SUPERSAMPLE
        ay = y1 * SUPERSAMPLE
        bx = x2 * SUPERSAMPLE
        by = y2 * SUPERSAMPLE
        r = max(0.5, width * SUPERSAMPLE / 2)
        min_x = int(math.floor(min(ax, bx) - r))
        max_x = int(math.ceil(max(ax, bx) + r))
        min_y = int(math.floor(min(ay, by) - r))
        max_y = int(math.ceil(max(ay, by) + r))
        dx = bx - ax
        dy = by - ay
        length2 = dx * dx + dy * dy
        r2 = r * r
        for yy in range(min_y, max_y + 1):
            py = yy + 0.5
            for xx in range(min_x, max_x + 1):
                px = xx + 0.5
                if length2 == 0:
                    dist2 = (px - ax) ** 2 + (py - ay) ** 2
                else:
                    t = ((px - ax) * dx + (py - ay) * dy) / length2
                    t = max(0.0, min(1.0, t))
                    dist2 = (px - (ax + t * dx)) ** 2 + (py - (ay + t * dy)) ** 2
                if dist2 <= r2:
                    self._set(xx, yy, color)

    def draw_polyline(self, points, width: float, color) -> None:
        if not points:
            return
        if len(points) == 1:
            self.fill_circle(points[0][0], points[0][1], width / 2, color)
            return
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            self.draw_line(x1, y1, x2, y2, width, color)

    def fill_polygon(self, points, color) -> None:
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        x0 = int(math.floor(min(xs) * SUPERSAMPLE))
        x1 = int(math.ceil(max(xs) * SUPERSAMPLE))
        y0 = int(math.floor(min(ys) * SUPERSAMPLE))
        y1 = int(math.ceil(max(ys) * SUPERSAMPLE))
        scaled = [(x * SUPERSAMPLE, y * SUPERSAMPLE) for x, y in points]
        for yy in range(y0, y1 + 1):
            py = yy + 0.5
            for xx in range(x0, x1 + 1):
                px = xx + 0.5
                inside = False
                j = len(scaled) - 1
                for i, (xi, yi) in enumerate(scaled):
                    xj, yj = scaled[j]
                    if (yi > py) != (yj > py):
                        x_cross = (xj - xi) * (py - yi) / (yj - yi) + xi
                        if px < x_cross:
                            inside = not inside
                    j = i
                if inside:
                    self._set(xx, yy, color)


def measure_text(text: str, size: float) -> float:
    scale = size / 9.0
    return sum(ADVANCES.get(ch, DEFAULT_ADVANCE) for ch in text) * scale


def draw_text(canvas: Canvas, x: float, y: float, text: str, size: float, color, bold: bool = False) -> float:
    scale = size / 9.0
    width = size * (0.14 if bold else 0.10)
    cursor = x
    for ch in text:
        glyph = GLYPHS.get(ch, [])
        for polyline in glyph:
            points = [(cursor + gx * scale, y + gy * scale) for gx, gy in polyline]
            canvas.draw_polyline(points, width, color)
        cursor += ADVANCES.get(ch, DEFAULT_ADVANCE) * scale
    return cursor


def draw_text_centered(canvas: Canvas, cx: float, cy: float, text: str, size: float, color, bold: bool = False) -> None:
    draw_text(canvas, cx - measure_text(text, size) / 2, cy - size / 2, text, size, color, bold)


def wrap_text(text: str, size: float, max_width: float) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = word if not current else f"{current} {word}"
        if measure_text(trial, size) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_wrapped(canvas: Canvas, x: float, y: float, text: str, size: float, color, max_width: float, line_height: float, bold: bool = False) -> float:
    for line in wrap_text(text, size, max_width):
        draw_text(canvas, x, y, line, size, color, bold)
        y += line_height
    return y


def draw_pin_icon(canvas: Canvas, cx: float, cy: float, color) -> None:
    canvas.circle_outline(cx, cy - 8, 34, 7, color)
    canvas.fill_polygon([(cx - 18, cy + 18), (cx + 18, cy + 18), (cx, cy + 52)], color)
    canvas.fill_circle(cx, cy - 8, 10, color)


def draw_jobs_icon(canvas: Canvas, cx: float, cy: float, color) -> None:
    base = cy + 42
    for dx, h in [(-44, 34), (-15, 52), (14, 24), (43, 10)]:
        canvas.fill_rounded_rect(cx + dx - 10, base - h, 20, h, 5, color)
    canvas.draw_polyline([(cx - 58, cy - 38), (cx - 18, cy - 14), (cx + 12, cy - 4), (cx + 58, cy + 24)], 6, TEXT)


def draw_percent_icon(canvas: Canvas, cx: float, cy: float, color) -> None:
    canvas.circle_outline(cx, cy, 46, 8, color)
    arc = [(cx + 46 * math.cos(math.radians(a)), cy + 46 * math.sin(math.radians(a))) for a in range(-90, 148, 8)]
    canvas.draw_polyline(arc, 8, TEXT)
    canvas.fill_circle(cx - 15, cy - 15, 9, color)
    canvas.fill_circle(cx + 15, cy + 15, 9, color)
    canvas.draw_line(cx + 24, cy - 26, cx - 24, cy + 26, 7, color)


def draw_card(canvas: Canvas, y: int, number: str, kicker: str, headline: str, body: str, accent, icon: str) -> None:
    x0, x1 = 54, 970
    canvas.fill_rounded_rect(x0, y, x1 - x0, 222, 28, PANEL_LINE)
    canvas.fill_rounded_rect(x0 + 2, y + 2, x1 - x0 - 4, 218, 26, PANEL)
    canvas.fill_rect(x0 + 2, y + 18, 12, 186, accent)
    canvas.fill_circle(x0 + 8, y + 18, 6, accent)
    canvas.fill_circle(x0 + 8, y + 204, 6, accent)

    canvas.fill_circle(x0 + 65, y + 59, 31, accent)
    draw_text_centered(canvas, x0 + 65, y + 59, number, 32, BG, True)

    icon_cx, icon_cy = x1 - 92, y + 150
    if icon == "pin":
        draw_pin_icon(canvas, icon_cx, icon_cy, accent)
    elif icon == "jobs":
        draw_jobs_icon(canvas, icon_cx, icon_cy, accent)
    else:
        draw_percent_icon(canvas, icon_cx, icon_cy, accent)

    tx = x0 + 122
    draw_text(canvas, tx, y + 24, kicker, 20, accent, True)
    headline_bottom = draw_wrapped(canvas, tx, y + 56, headline, 24, TEXT, 690, 31, True)
    draw_wrapped(canvas, tx, headline_bottom + 10, body, 21, MUTED, 640, 29)


def build_canvas() -> Canvas:
    canvas = Canvas()
    for gx in range(70, 970, 46):
        for gy in range(38, 170, 34):
            canvas.fill_circle(gx, gy, 2, DOT)

    draw_text(canvas, 54, 40, "WORLD NEWS", 70, TEXT, True)
    draw_text(canvas, 57, 122, "4 DECEMBER 2026", 38, ACCENT, True)
    draw_text(canvas, 700, 54, "3 VERIFIED", 26, CYAN, True)
    draw_text(canvas, 700, 88, "HEADLINES", 26, CYAN, True)
    canvas.fill_rect(54, 190, 916, 3, PANEL_LINE)

    draw_card(
        canvas,
        214,
        "1",
        "MIDDLE EAST - SOUTHERN SYRIA",
        "Israel strikes six armed suspects",
        "Israel said they fired at a drone near the Security Zone; hits were identified, casualties not detailed.",
        RED,
        "pin",
    )
    draw_card(
        canvas,
        448,
        "2",
        "UNITED STATES - JOBS REPORT",
        "November payrolls fall 6,000",
        "BLS said Friday: unemployment eased to 4.0% even as payrolls fell.",
        GREEN,
        "jobs",
    )
    draw_card(
        canvas,
        682,
        "3",
        "INDIA - MARKETS",
        "Swara IPO bids reach 66%",
        "Swara Baby Products' $86 million IPO drew bids for 66% of shares on the final bidding day.",
        VIOLET,
        "percent",
    )

    draw_text(canvas, 54, 934, "Reuters reports dated 4 Dec 2026", 22, TEXT, True)
    draw_text(canvas, 54, 966, "One image - facts only - no forecasts", 20, MUTED)
    right = "1024 x 1024"
    draw_text(canvas, 970 - measure_text(right, 20), 966, right, 20, MUTED)
    return canvas


def downsample(canvas: Canvas) -> bytes:
    out = bytearray(WIDTH * HEIGHT * 3)
    src = canvas.pixels
    src_width = canvas.width
    ss = SUPERSAMPLE
    area = ss * ss
    for y in range(HEIGHT):
        src_y = y * ss
        out_row = y * WIDTH * 3
        for x in range(WIDTH):
            src_x = x * ss
            r = g = b = 0
            for dy in range(ss):
                row = ((src_y + dy) * src_width + src_x) * 3
                for dx in range(ss):
                    i = row + dx * 3
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
            o = out_row + x * 3
            out[o] = (r + area // 2) // area
            out[o + 1] = (g + area // 2) // area
            out[o + 2] = (b + area // 2) // area
    return bytes(out)


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(rgb: bytes) -> bytes:
    if len(rgb) != WIDTH * HEIGHT * 3:
        raise ValueError("RGB buffer has the wrong size")
    raw = bytearray()
    row_len = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)
        raw.extend(rgb[y * row_len : (y + 1) * row_len])
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + _chunk(b"IEND", b"")


def render_entry(output_path: str | None = None) -> str:
    if output_path is None:
        output_path = DEFAULT_OUTPUT
    directory = os.path.dirname(output_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    png = encode_png(downsample(build_canvas()))
    with open(output_path, "wb") as fh:
        fh.write(png)
    return output_path


def main() -> None:
    render_entry()


if __name__ == "__main__":
    main()
