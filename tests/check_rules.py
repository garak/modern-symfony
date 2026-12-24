#!/usr/bin/env python3
"""Validate skills/modern-symfony/scripts/rules.jsonl.

Checks every rule has the required fields and sane versions, ids are unique,
the reference file exists (and names each deprecation rule's id), regexes compile, and no
regex backtracks badly on long, deeply indented or repetitive input.

Usage: python3 tests/check_rules.py
"""
import json
import os
import re
import signal
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "modern-symfony")
RULES = os.path.join(SKILL, "scripts", "rules.jsonl")
VERSION = re.compile(r"^\d+\.\d+$")
FILE_TYPES = {"php", "yaml", "xml", "twig", "neon"}
REQUIRED = ("id", "kind", "since", "package", "files", "regex", "message", "ref")

# Inputs that trip nested or overlapping quantifiers.
STRESS = [
    "framework:\n" + "".join("    " * (i % 6 + 1) + f"key_{i}: value {i}\n" for i in range(400)),
    "<?php\n$x" + "->method()\n    " * 400 + ";\n",
    "<?php\nfunction f(" + ", ".join(f"array $a{i} = []" for i in range(300)) + ") {}\n",
    " " * 5000 + "\n",
    "/**\n" + " * @Route(\"/x\", name=\"y\")\n" * 300 + " */\n",
    "<container>" + "<service id=\"a\" class=\"B\" />\n" * 400 + "</container>\n",
]


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout()


def main():
    errors = []
    seen = set()
    refs = {}
    signal.signal(signal.SIGALRM, _alarm)
    with open(RULES, encoding="utf-8") as f:
        lines = [l for l in f if l.strip()]
    for n, line in enumerate(lines, 1):
        try:
            r = json.loads(line)
        except ValueError as e:
            errors.append(f"line {n}: invalid JSON: {e}")
            continue
        rid = r.get("id", f"line {n}")
        for k in REQUIRED:
            if k not in r:
                errors.append(f"{rid}: missing {k}")
        if r.get("kind") not in ("feature", "deprecation"):
            errors.append(f"{rid}: kind must be feature or deprecation")
        for k in ("since", "removed", "fix_since"):
            if r.get(k) is not None and not VERSION.match(str(r[k])):
                errors.append(f"{rid}: {k} '{r[k]}' is not X.Y")
        if r.get("kind") == "deprecation" and not r.get("fix_since"):
            errors.append(f"{rid}: deprecation without fix_since")
        for t in str(r.get("files", "")).split(","):
            if t.strip() not in FILE_TYPES:
                errors.append(f"{rid}: unknown file type '{t}'")
        if rid in seen:
            errors.append(f"{rid}: duplicate id")
        seen.add(rid)
        ref = os.path.join(SKILL, "references", r.get("ref", ""))
        if not os.path.isfile(ref):
            errors.append(f"{rid}: reference {r.get('ref')} not found")
        else:
            refs.setdefault(ref, open(ref, encoding="utf-8").read())
            if r.get("kind") == "deprecation" and rid not in refs[ref]:
                errors.append(f"{rid}: not mentioned in {r['ref']}")
        try:
            rx = re.compile(r.get("regex", ""), re.M)
        except re.error as e:
            errors.append(f"{rid}: regex does not compile: {e}")
            continue
        for i, text in enumerate(STRESS):
            signal.alarm(2)
            try:
                rx.findall(text)
                signal.alarm(0)
            except Timeout:
                errors.append(f"{rid}: regex takes over 2s on stress input {i} (catastrophic backtracking)")
                break
    print(f"{len(lines)} rules checked")
    for e in errors:
        print("ERROR:", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
