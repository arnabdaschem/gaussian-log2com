#!/usr/bin/env python3
"""log2com.py - write a new Gaussian command file from the last geometry in a predecessor .log file

Version 1.0.0
https://github.com/arnabdaschem/gaussian-log2com
Copyright (c) 2026 Arnab Das
SPDX-License-Identifier: MIT

Usage:
    python3 log2com.py old.log template.com new.com

template.com can be any normal Gaussian input, for example your
previous geom=check job. The script:
  - removes geom=check / geom=(check,newredundant) from the route,
  - inserts the coordinates right after the charge/multiplicity line
    ("0 1" or "0,1"), replacing any coordinates already there,
  - leaves everything else (Link 0 lines, title, ModRedundant lines,
    basis set lines) unchanged.
Alternatively, put a line containing only GEOMETRY in the template where
the coordinates should go.

The geometry is taken from the last "Input orientation:" block in the log
(or the last "Standard orientation:" block if there is none, e.g. with
Z-matrix input). For a finished optimization this is the optimized
geometry; for a job that stopped early it is the last geometry reached.

Needs only Python 3.6 or newer (no extra packages).
"""
import os
import re
import sys

USAGE = "Usage: python3 log2com.py old.log template.com new.com"

# Element symbols for atomic numbers 1-118 (index 0 is unused)
ELEMENTS = """
    X
    H                                                                   He
    Li Be                                              B  C  N  O  F  Ne
    Na Mg                                              Al Si P  S  Cl Ar
    K  Ca Sc Ti V  Cr Mn Fe Co Ni Cu Zn                Ga Ge As Se Br Kr
    Rb Sr Y  Zr Nb Mo Tc Ru Rh Pd Ag Cd                In Sn Sb Te I  Xe
    Cs Ba
          La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu
             Hf Ta W  Re Os Ir Pt Au Hg                Tl Pb Bi Po At Rn
    Fr Ra
          Ac Th Pa U  Np Pu Am Cm Bk Cf Es Fm Md No Lr
             Rf Db Sg Bh Hs Mt Ds Rg Cn                Nh Fl Mc Lv Ts Og
""".split()
assert len(ELEMENTS) == 119, "Internal error: element table has wrong length"
SYMBOLS = {z: ELEMENTS[z] for z in range(1, 119)}

BLANK = re.compile(r"^\s*$")
GEOM_CHECK = re.compile(
    r"\bgeom(?:etry)?\s*=\s*(?:\(\s*check\s*(?:,\s*newredundant\s*)?\)|check)\s*",
    re.IGNORECASE)
GEOM_CHECK_LEFT = re.compile(r"\bgeom(?:etry)?\s*=\s*\S*(allcheck|check)",
                             re.IGNORECASE)


def read_lines(path):
    """Read a text file as a list of lines without line endings."""
    try:
        # latin-1 never fails to decode and writes back the same bytes
        with open(path, encoding="latin-1") as fh:
            text = fh.read()
    except OSError as e:
        sys.exit(f"Cannot open {path}: {e.strerror}")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [l.rstrip("\r") for l in lines]


def last_geometry(log):
    """Return the last geometry in the log as formatted coordinate lines."""
    lines = read_lines(log)
    last_input = last_std = None
    for i, line in enumerate(lines):
        if "Input orientation:" in line:
            last_input = i
        if "Standard orientation:" in line:
            last_std = i
    start = last_input if last_input is not None else last_std
    if start is None:
        sys.exit(f"No geometry block found in {log}")

    geom = []
    i = start + 5          # skip the 4 header lines and the dashed line
    while i < len(lines) and not re.match(r"^\s*-{5,}", lines[i]):
        f = lines[i].split()
        if len(f) < 6:
            sys.exit(f"Unexpected line in the geometry block of {log}:\n{lines[i]}")
        if not re.fullmatch(r"[0-9]+", f[1]) or int(f[1]) not in SYMBOLS:
            sys.exit(f"Atom {f[0]} in {log} has atomic number {f[1]}, which is not "
                     "an element (0 = ghost/Bq atom). Please write this input by hand.")
        sym = SYMBOLS[int(f[1])]
        geom.append(f"{sym:<3} {float(f[3]):14.8f} {float(f[4]):14.8f} {float(f[5]):14.8f}")
        i += 1
    if i >= len(lines):
        sys.exit(f"The last geometry block in {log} is incomplete (did the job stop "
                 "while writing it?). Please check the end of the log.")
    if not geom:
        sys.exit(f"Geometry block in {log} is empty")
    return geom


def build_input(template, geom):
    """Put the coordinates into the template and return the new lines."""
    t = read_lines(template)

    if any(re.match(r"^\s*GEOMETRY\s*$", l) for l in t):
        # Placeholder mode
        new = []
        for l in t:
            if re.match(r"^\s*GEOMETRY\s*$", l):
                new.extend(geom)
            else:
                new.append(l)
        return new

    # Structure mode: Link 0 -> route -> blank -> title -> blank ->
    #                 charge/mult -> [coordinates] -> blank -> rest
    n = len(t)
    k = 0
    while k < n and not re.match(r"^\s*#", t[k]):           # find route
        k += 1
    if k >= n:
        sys.exit(f"No route line (starting with #) in {template}")
    while k < n and not BLANK.match(t[k]):                  # end of route
        k += 1
    route_end = k                                           # blank line
    k += 1
    while k < n and not BLANK.match(t[k]):                  # title section
        k += 1
    k += 1                                                  # blank after title
    if not (k < n and re.match(r"^\s*-?\d+(?:\s*,\s*|\s+)\d+", t[k])):
        sys.exit(f"No charge/multiplicity line found in {template}")
    cm = k
    j = cm + 1
    while j < n and not BLANK.match(t[j]):                  # old coordinates
        j += 1
    nold = j - cm - 1

    new = t[:cm + 1] + geom + t[j:]
    if nold:
        print(f"Replaced {nold} old coordinate lines")

    # Remove geom=check (with or without options) from the route lines
    removed = 0
    for r in range(route_end):
        new[r], count = GEOM_CHECK.subn("", new[r], count=1)
        new[r] = new[r].rstrip()
        removed += count
        if GEOM_CHECK_LEFT.search(new[r]):
            print("WARNING: route still contains a geom=...check option; "
                  "please edit it by hand", file=sys.stderr)
    if removed:
        print("Removed geom=check from the route")
    return new


def main(argv):
    if argv and argv[0] in ("-h", "--help"):
        print(USAGE)
        return
    if len(argv) != 3:
        sys.exit(USAGE)
    log, template, out = argv

    # Refuse to overwrite the log or the template by accident
    for src in (log, template):
        if os.path.exists(src) and os.path.exists(out) and os.path.samefile(src, out):
            sys.exit(f"new.com ({out}) is the same file as {src}; choose a different name")

    geom = last_geometry(log)
    new = build_input(template, geom)

    # Friendly reminder about the checkpoint file
    for line in new:
        m = re.match(r"^\s*%chk\s*=\s*(\S+)", line, re.IGNORECASE)
        if m:
            print(f"Note: {out} uses %chk={m.group(1)} (same as the template). Change it "
                  "if you want to keep the old checkpoint file unchanged.")
            break

    text = "\n".join(new)
    if not text.endswith("\n"):
        text += "\n"
    text += "\n"           # Gaussian wants a blank line at the very end

    try:
        with open(out, "w", encoding="latin-1") as fh:
            fh.write(text)
    except OSError as e:
        sys.exit(f"Cannot write {out}: {e.strerror}")

    print(f"Wrote {out} with {len(geom)} atoms from the last geometry in {log}")


if __name__ == "__main__":
    main(sys.argv[1:])
