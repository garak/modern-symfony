#!/usr/bin/env python3
"""Find candidate Symfony modernisation and deprecation sites.

Usage:
  scan_candidates.py PATH [PATH...] --min 6.4 [--max 8.2] [--pkg console=7.3,...]
                     [--unlock 7.4] [--only feature|deprecation] [--rules id,id]
                     [--limit 15] [--json]

--min     Symfony floor. Feature rules are reported only if the feature exists at
          the floor of the package that provides it.
--max     newest Symfony the project allows. Deprecation rules are reported if the
          deprecation lands at or below it. Default: newest known.
--pkg     per-package floors above --min, as detect_symfony_version.py prints them
          (short names: console=7.3,http-kernel=7.1).
--unlock  also report feature rules above the floor, up to this version, tagged
          "[needs X.Y]", for the "if you raise the floor" part of the report.

Deprecation hits whose replacement is newer than the package floor are tagged
"[replacement since X.Y]": the fix needs conditional code (bundles) or a higher
floor. Hits for APIs already removed at the floor are tagged "[removed in X.0]".

Rules live in rules.jsonl next to this script. Hits are CANDIDATES found by
regex. Every hit needs a read against the keep/drop notes in references/ before
it becomes a suggestion.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_FILE = os.path.join(HERE, "rules.jsonl")
LATEST = "8.2"

SKIP_DIRS = {"vendor", "node_modules", ".git", "var", "cache", "build", "tmp", ".phpunit.cache",
             "public", "assets", "translations", "migrations", "Migrations", "DoctrineMigrations"}
EXT = {
    "php": (".php",),
    "yaml": (".yaml", ".yml"),
    "xml": (".xml", ".xml.dist"),
    "twig": (".twig",),
    "neon": (".neon", ".neon.dist"),
}


def ver(s):
    a, b = str(s).split(".")[:2]
    return (int(a), int(b))


def load_rules():
    rules = []
    with open(RULES_FILE, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("//"):
                continue
            r = json.loads(line)
            r["_rx"] = re.compile(r["regex"], re.M)
            r["_files"] = [t.strip() for t in r.get("files", "php").split(",")]
            rules.append(r)
    return rules


def file_type(fn):
    for t, exts in EXT.items():
        if fn.endswith(exts):
            return t
    return None


def is_comment_line(line, ftype):
    s = line.lstrip()
    if ftype == "php":
        return s.startswith(("//", "/*")) or (s.startswith("*") and "@" not in s) or (s.startswith("#") and not s.startswith("#["))
    if ftype in ("yaml", "neon"):
        return s.startswith("#")
    return False


def lineno(text, idx):
    return text.count("\n", 0, idx) + 1


def short(pkg):
    return pkg.split("/", 1)[1] if "/" in pkg else pkg


def main(argv):
    paths, opts, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a in ("--min", "--max", "--limit", "--only", "--rules", "--pkg", "--unlock"):
            opts[a[2:]] = argv[i + 1]
            i += 2
            continue
        if a == "--json":
            opts["json"] = True
        else:
            paths.append(a)
        i += 1
    if "min" not in opts or not paths:
        print(__doc__)
        sys.exit(2)

    floor = ver(opts["min"])
    ceiling = ver(opts.get("max", LATEST))
    unlock = ver(opts["unlock"]) if opts.get("unlock") else None
    limit = int(opts.get("limit", 15))
    only = opts.get("only")
    rule_filter = set(opts["rules"].split(",")) if opts.get("rules") else None
    pkg_floor = {}
    for part in (opts.get("pkg") or "").split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            pkg_floor[short(k.strip())] = ver(v.strip())

    def floor_of(pkg):
        return pkg_floor.get(short(pkg or ""), floor)

    active = []
    for r in load_rules():
        if only and r["kind"] != only:
            continue
        if rule_filter and r["id"] not in rule_filter:
            continue
        since = ver(r["since"])
        pf = floor_of(r.get("package"))
        tags = []
        if r["kind"] == "feature":
            if since <= pf:
                pass
            elif unlock and since <= unlock:
                tags.append(f"needs {r['since']}")
            else:
                continue
        else:
            if since > ceiling:
                continue
            fix = r.get("fix_since")
            if fix and ver(fix) > pf:
                tags.append(f"replacement since {fix}")
            removed = r.get("removed")
            if removed and ver(removed) <= pf:
                tags.append(f"removed in {removed}: broken at the floor")
        r["_tags"] = tags
        active.append(r)

    by_type = {}
    for r in active:
        for t in r["_files"]:
            by_type.setdefault(t, []).append(r)

    results, files = {}, 0
    for p in paths:
        walk = [(os.path.dirname(p), [], [os.path.basename(p)])] if os.path.isfile(p) else os.walk(p)
        for dirpath, dirnames, filenames in walk:
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
            for fn in filenames:
                ftype = file_type(fn)
                if not ftype or ftype not in by_type:
                    continue
                fp = os.path.join(dirpath, fn)
                try:
                    with open(fp, encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                except OSError:
                    continue
                files += 1
                lines = text.split("\n")
                for r in by_type[ftype]:
                    seen = set()
                    for m in r["_rx"].finditer(text):
                        ln = lineno(text, m.start())
                        if ln in seen:
                            continue
                        line = lines[ln - 1]
                        if is_comment_line(line, ftype) and not r.get("comments"):
                            continue
                        seen.add(ln)
                        results.setdefault(r["id"], []).append({"file": fp, "line": ln, "code": line.strip()[:160]})

    meta = {r["id"]: r for r in active}

    def sort_key(rid):
        r = meta[rid]
        return (r["kind"] != "deprecation", bool(r["_tags"]) and r["kind"] == "feature", ver(r["since"]), rid)

    order = sorted(results, key=sort_key)
    if opts.get("json"):
        out = []
        for rid in order:
            r = meta[rid]
            out.append({"id": rid, "kind": r["kind"], "since": r["since"], "removed": r.get("removed"),
                        "fix_since": r.get("fix_since"), "package": r.get("package"), "message": r["message"],
                        "reference": r["ref"], "tags": r["_tags"], "count": len(results[rid]),
                        "hits": results[rid][:limit]})
        print(json.dumps({"floor": opts["min"], "ceiling": f"{ceiling[0]}.{ceiling[1]}",
                          "package_floors": {k: f"{v[0]}.{v[1]}" for k, v in pkg_floor.items()},
                          "files_scanned": files, "rules": out}, indent=2))
        return

    pf_txt = (", package floors " + ", ".join(f"{k} {v[0]}.{v[1]}" for k, v in sorted(pkg_floor.items()))) if pkg_floor else ""
    print(f"Scanned {files} files. Floor {opts['min']} (features){pf_txt}, ceiling {ceiling[0]}.{ceiling[1]} (deprecations)."
          + (f" Showing features up to {unlock[0]}.{unlock[1]} too." if unlock else ""))
    print("Candidates only: verify each against references/ before suggesting.\n")
    for rid in order:
        r = meta[rid]
        hits = results[rid]
        tag = "".join(f" [{t}]" for t in r["_tags"])
        span = r["since"] + (f", removed {r['removed']}" if r.get("removed") else "")
        print(f"[{r['kind']} {span}]{tag} {rid}: {len(hits)} hit(s)  ({short(r.get('package', '?'))}, {r['ref']})")
        print(f"    {r['message']}")
        for h in hits[:limit]:
            print(f"    {h['file']}:{h['line']}  {h['code']}")
        if len(hits) > limit:
            print(f"    ... {len(hits) - limit} more")
        print()
    if not results:
        print("No candidates found.")


if __name__ == "__main__":
    main(sys.argv[1:])
