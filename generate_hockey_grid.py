#!/usr/bin/env python3
"""Generate a French-style NHL hockey crossword grid with Wizium."""

import os
import sys
import re
import time
import random
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "Wizium", "Wrappers", "Python"))
from libWizium import Wizium  # noqa: E402

DEFAULT_LIB = "/tmp/opencode/wizium-build/libWizium.so"
DEFAULT_DICO = os.path.join(HERE, "hockey_fr.txt")

# 11x11, 180-degree symmetric, every across/down run has >= 3 letters
PATTERN = [
    "...#####...",
    "....#......",
    "....#......",
    "#.......###",
    "#.........#",
    "#.........#",
    "#.........#",
    "###.......#",
    "......#....",
    "......#....",
    "...#####...",
]


def load_words(path):
    seen = set()
    words = []
    for line in open(path, encoding="utf-8"):
        w = line.strip().upper()
        w = re.sub(r"[^A-Z]", "", w)
        if w and w not in seen:
            seen.add(w)
            words.append(w)
    return words


def grid_runs(pattern):
    """Return list of (x, y, dir, length) slots."""
    h, w = len(pattern), len(pattern[0])
    slots = []
    for y in range(h):
        x = 0
        while x < w:
            if pattern[y][x] == ".":
                x0 = x
                while x < w and pattern[y][x] == ".":
                    x += 1
                slots.append((x0, y, "H", x - x0))
            else:
                x += 1
    for x in range(w):
        y = 0
        while y < h:
            if pattern[y][x] == ".":
                y0 = y
                while y < h and pattern[y][x] == ".":
                    y += 1
                slots.append((x, y0, "V", y - y0))
            else:
                y += 1
    return slots


def make_wiz(lib_path, words):
    wiz = Wizium(lib_path)
    wiz.dic_clear()
    n = wiz.dic_add_entries(words)
    return wiz, n


def setup_pattern(wiz, pattern):
    h, w = len(pattern), len(pattern[0])
    wiz.grid_erase()
    wiz.grid_set_size(w, h)
    for y, row in enumerate(pattern):
        for x, c in enumerate(row):
            if c == "#":
                wiz.grid_set_box(x, y, "BLACK")


def solve(wiz, seed, max_time_ms=5000):
    wiz.solver_start(seed=seed, black_mode="ANY", max_black=0, heuristic_level=2)
    t0 = time.time()
    while True:
        st = wiz.solver_step(max_time_ms=max_time_ms)
        if st.fillRate == 100:
            wiz.solver_stop()
            return True, st, time.time() - t0
        if st.fillRate == 0:
            wiz.solver_stop()
            return False, st, time.time() - t0


def read_grid(wiz, pattern):
    lines = wiz.grid_read()
    return [list(line.rstrip("\n")) for line in lines]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", default=DEFAULT_LIB)
    ap.add_argument("--dico", default=DEFAULT_DICO)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--time", type=int, default=5000)
    ap.add_argument("--pattern", default=None)
    args = ap.parse_args()

    global PATTERN
    if args.pattern:
        PATTERN = [l.strip() for l in open(args.pattern) if l.strip()]

    words = load_words(args.dico)
    print("Dictionary:", len(words), "words")
    wiz, n = make_wiz(args.lib, words)
    print("Added:", n, "| in dictionary:", wiz.dic_gen_num_words())
    setup_pattern(wiz, PATTERN)
    ok, st, dt = solve(wiz, args.seed, args.time)
    print("ok:", ok, "fill:", st.fillRate, "steps:", st.counter, "time: %.2fs" % dt)
    if ok:
        g = read_grid(wiz, PATTERN)
        for row in g:
            print("".join(row))
        print("\nSlots:")
        for x, y, d, l in grid_runs(PATTERN):
            if d == "H":
                word = "".join(g[y][x + i] for i in range(l))
            else:
                word = "".join(g[y + i][x] for i in range(l))
            print(f"{d} {x+1},{y+1} ({l}): {word}")


if __name__ == "__main__":
    main()
