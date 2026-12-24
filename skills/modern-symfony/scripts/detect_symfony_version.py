#!/usr/bin/env python3
"""Detect the Symfony version range a project targets.

Usage: detect_symfony_version.py [PROJECT_ROOT] [--json]

Reads:
  1. composer.json  require / require-dev on core symfony/* packages
  2. composer.json  extra.symfony.require (Symfony Flex pin, e.g. "7.4.*")
  3. composer.lock  installed versions of symfony/* packages
  4. composer.json  require.php (PHP floor, cross-checked with Symfony's own needs)
  5. config/ formats, legacy packages, QA tools (Rector Symfony sets, PHPStan
     Symfony extension, PHPUnit bridge), the container deprecation log

Prints the floor (newest Symfony features allowed) and ceiling (newest Symfony
whose deprecations matter), per-package floors that differ from the global one,
and the scanner flags to pass to scan_candidates.py.

Floor and ceiling:
  application: floor = lowest installed core minor (composer.lock), else the
               lowest constraint bound. Ceiling = highest minor every core
               package (and extra.symfony.require) allows.
  bundle/library: floor = lowest bound across `require` constraints. Ceiling =
               highest bound across them. Per-package floors are reported when a
               package requires more than the global floor.
"""
import json
import os
import re
import shutil
import subprocess
import sys

# Symfony minors we know about. Raise when new releases ship.
KNOWN = [(5, 0), (5, 1), (5, 2), (5, 3), (5, 4),
         (6, 0), (6, 1), (6, 2), (6, 3), (6, 4),
         (7, 0), (7, 1), (7, 2), (7, 3), (7, 4),
         (8, 0), (8, 1), (8, 2)]
LATEST = KNOWN[-1]
OLDEST = KNOWN[0]

# Minimum PHP for each Symfony minor (first minor of a span).
PHP_FOR = [((5, 0), "7.2.5"), ((6, 0), "8.0.2"), ((6, 1), "8.1"), ((7, 0), "8.2"), ((8, 0), "8.4")]

# symfony/* packages that are not versioned with the framework.
NON_CORE = re.compile(
    r"^symfony/(?:flex|maker-bundle|monolog-bundle|webpack-encore-bundle|stimulus-bundle|"
    r"ux-[\w-]+|panther|mercure(?:-bundle)?|polyfill-[\w-]+|[\w-]+-contracts|contracts|[\w-]+-pack|"
    r"apache-pack|requirements-checker|swiftmailer-bundle|security-acl|thanks|"
    r"ai-[\w-]+|mcp-[\w-]+|recipes[\w-]*|demo-bundle|psr-http-message-bridge|"
    r"proxy-manager-bridge|templating|debug)$"
)

LEGACY = {
    "sensio/framework-extra-bundle": "SensioFrameworkExtraBundle: core attributes replace it since 6.2 (#[MapEntity], #[IsGranted], #[Template], #[Cache]); abandoned",
    "doctrine/annotations": "doctrine/annotations: Symfony dropped annotation support in 7.0, use PHP attributes",
    "symfony/swiftmailer-bundle": "SwiftMailer: unmaintained, replaced by symfony/mailer (4.3+)",
    "swiftmailer/swiftmailer": "SwiftMailer: unmaintained, replaced by symfony/mailer (4.3+)",
    "symfony/webpack-encore-bundle": "Webpack Encore: still supported; AssetMapper (6.3+) is the no-build alternative (a decision, not a fix)",
    "symfony/proxy-manager-bridge": "proxy-manager-bridge: removed in 7.0, lazy services use native lazy objects / ghost objects",
    "friendsofphp/proxy-manager-lts": "proxy-manager-lts: not needed for lazy services since 6.2",
    "symfony/templating": "symfony/templating: removed in 7.0, use Twig",
}


def vt(s):
    """'7.4.3' / 'v7.4.3' -> (7, 4). Returns None if unparsable."""
    m = re.match(r"\s*v?(\d+)(?:\.(\d+|\*|x))?", s or "")
    if not m:
        return None
    minor = m.group(2)
    return (int(m.group(1)), 0 if minor in (None, "*", "x") else int(minor))


def fmt(v):
    return f"{v[0]}.{v[1]}" if v else None


OPS = r"\^|~|<>|!=|>=|<=|==|=|>|<"
PART = re.compile(r"^(%s)?v?(\d+|[xX*])((?:\.(?:\d+|[xX*]))*)" % OPS)
HYPHEN = re.compile(r"(?<![\w.^~<>=!])(v?\d[\w.*]*)\s+-\s+(v?\d[\w.*]*)")


def segments(major, rest):
    """('7', '.4.x') -> [7, 4, None]. None marks a wildcard."""
    return [int(s) if s.isdigit() else None for s in [major] + rest.split(".")[1:]]


def bounds(op, segs):
    """(lo, hi) minors one comparator allows. None = no bound on that side."""
    major = segs[0]
    if major is None:  # *
        return None, None
    minor = segs[1] if len(segs) > 1 else None
    lo = (major, minor or 0)
    whole_major = (major, 99)
    if op == "^":
        return lo, whole_major
    if op == "~":
        # ~6.4 -> >=6.4 <7.0 ; ~6.4.2 -> >=6.4.2 <6.5
        return lo, (lo if len(segs) > 2 and segs[2] is not None else whole_major)
    if op in (">=", ">"):
        return lo, None  # >6.4 still allows 6.4.x patches
    if op == "<":
        if any(segs[2:]):  # <7.4.5 still allows 7.4.4
            return None, lo
        if minor:  # <7.4 and <7.4.0 stop at 7.3
            return None, (major, minor - 1)
        return None, (major - 1, 99)  # <8 and <8.0 stop at 7.99
    if op == "<=":
        return None, lo
    if op in ("!=", "<>"):
        return None, None
    if minor is None and len(segs) > 1:  # 7.* / 7.x
        return lo, whole_major
    return lo, lo  # 7.4.*, 7.4, 7.4.1. A bare "7" is 7.0.0 to Composer


def parse_branch(branch):
    """Lower and upper bound (inclusive minor) for one AND-ed constraint branch."""
    found = []

    def hyphen(m):
        # 6.4 - 7.4 -> >=6.4 <7.5 ; 6.4 - 7 -> >=6.4 <8
        a, b = PART.match(m.group(1)), PART.match(m.group(2))
        if a and b:
            to = segments(b.group(2), b.group(3))
            found.append((bounds(">=", segments(a.group(2), a.group(3)))[0],
                          bounds("", to if len(to) > 1 else to + [None])[1]))
        return " "

    branch = re.sub(r"\s+as\s+\S+", "", branch.strip())  # inline alias
    branch = re.sub(r"(%s)\s+" % OPS, r"\1", branch)  # ">= 6.4" is one comparator, not two
    branch = HYPHEN.sub(hyphen, branch)
    for part in re.split(r"[\s,]+", branch):
        m = PART.match(part.split("@", 1)[0])  # drop @dev stability flags
        if m:
            found.append(bounds(m.group(1) or "", segments(m.group(2), m.group(3))))
    lo = hi = None
    for cand_lo, cand_hi in found:
        if cand_lo and (lo is None or cand_lo > lo):
            lo = cand_lo
        if cand_hi and (hi is None or cand_hi < hi):
            hi = cand_hi
    return lo, hi


def parse_constraint(c):
    """Composer constraint -> (min, max) across OR branches. min (0, 0) = no lower bound, max None = open."""
    los, his, open_top = [], [], False
    for b in re.split(r"\s*\|\|?\s*", str(c or "").strip()):
        lo, hi = parse_branch(b)
        lo = lo or (0, 0)
        if hi is not None and hi < lo:
            continue  # branch nothing can satisfy, e.g. ">=7.4 <7.2"
        los.append(lo)
        if hi is None or lo > LATEST:
            open_top = True  # no upper bound, or only releases newer than we know
        else:
            # Clamp x.99, and anything newer than we know, to the newest known minor in range
            known = [k for k in KNOWN if lo <= k <= hi]
            his.append(known[-1] if known else hi)
    if not los:
        return (0, 0), None
    return min(los), (None if open_top else max(his))


def php_needed(sf):
    need = None
    for start, php in PHP_FOR:
        if sf >= start:
            need = php
    return need


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def is_core(name, lo=None):
    if not name.startswith("symfony/") or NON_CORE.match(name):
        return False
    # psr-http-message-bridge joined the framework versioning at 6.4; ignore 2.x
    return lo is None or lo == (0, 0) or 4 <= lo[0] <= 9


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    root = os.path.abspath(args[0] if args else ".")
    sources, warnings = [], []

    composer = read_json(os.path.join(root, "composer.json")) or {}
    lock = read_json(os.path.join(root, "composer.lock")) or {}
    req = {**(composer.get("flex-require") or {}), **(composer.get("require") or {})}
    req_dev = {**(composer.get("flex-require-dev") or {}), **(composer.get("require-dev") or {})}
    if composer.get("flex-require") or composer.get("flex-require-dev"):
        sources.append({"source": "composer.json flex-require", "value": "skeleton: packages installed by Flex on create-project"})

    has_app_shape = any(os.path.exists(os.path.join(root, p)) for p in
                        ("bin/console", "config/bundles.php", "public/index.php", "src/Kernel.php"))
    ctype = composer.get("type")
    if ctype in ("symfony-bundle", "library"):
        kind = "bundle" if ctype == "symfony-bundle" else "library"
        pkg_type = ctype
    elif ctype == "project" or (not ctype and has_app_shape):
        kind = "application"
        pkg_type = ctype or "project (guessed: has app entry point)"
    else:
        kind = "library"
        pkg_type = ctype or "library (composer default; confirm)"

    # --- constraints -------------------------------------------------------
    constraints = {}
    for name, c in req.items():
        lo, hi = parse_constraint(c)
        if is_core(name, lo):
            constraints[name] = {"constraint": c, "min": lo, "max": hi, "dev": False}
    for name, c in req_dev.items():
        lo, hi = parse_constraint(c)
        if is_core(name, lo) and name not in constraints:
            constraints[name] = {"constraint": c, "min": lo, "max": hi, "dev": True}

    flex_req = ((composer.get("extra") or {}).get("symfony") or {}).get("require")
    flex = parse_constraint(flex_req) if flex_req else None
    if flex_req:
        sources.append({"source": "composer.json extra.symfony.require", "value": flex_req,
                        "min": fmt(flex[0]), "max": fmt(flex[1])})

    # --- lock ----------------------------------------------------------------
    installed = {}
    for p in (lock.get("packages") or []) + (lock.get("packages-dev") or []):
        name, v = p.get("name") or "", vt(p.get("version"))
        if v and is_core(name, v):
            installed[name] = v
    if installed and not constraints and not flex_req:
        warnings.append("symfony/* packages appear only as transitive dependencies (" +
                        ", ".join(sorted(n.split("/")[1] for n in installed)[:6]) +
                        "). This does not look like a Symfony project or bundle: the skill has little to say. "
                        "For PHP language modernisation use modern-php.")
        installed = {}
    if installed:
        vs = sorted(set(installed.values()))
        sources.append({"source": "composer.lock installed core symfony/*",
                        "value": f"{len(installed)} packages, " + ", ".join(fmt(v) for v in vs)})
        if len({v for v in vs}) > 1:
            byv = {}
            for n, v in installed.items():
                byv.setdefault(fmt(v), []).append(n.split("/")[1])
            warnings.append("Mixed Symfony minors installed: " + "; ".join(
                f"{k}: {', '.join(sorted(n)[:6])}{' ...' if len(n) > 6 else ''}" for k, n in sorted(byv.items())) +
                ". Usually a missing extra.symfony.require or a package held back by a constraint.")

    runtime_constraints = {n: c for n, c in constraints.items() if not c["dev"]}
    basis = runtime_constraints or constraints

    floor = ceiling = None
    pkg_floors = {}
    if kind == "application":
        if installed:
            runtime_installed = {n: v for n, v in installed.items() if n in runtime_constraints} or installed
            floor = min(runtime_installed.values())
        elif basis:
            floor = min(c["min"] for c in basis.values())
        his = [c["max"] or LATEST for c in basis.values()]
        if flex:
            if flex[0] and (floor is None or (not installed and flex[0] > floor)):
                floor = flex[0]
            his.append(flex[1] or LATEST)
        ceiling = min(his) if his else None
        if installed and ceiling and floor and ceiling < floor:
            ceiling = floor
    else:
        if basis:
            floor = min(c["min"] for c in basis.values())
            ceiling = max(c["max"] or LATEST for c in basis.values())
            for n, c in basis.items():
                if c["min"] > floor:
                    pkg_floors[n] = c["min"]
        elif installed:
            floor = min(installed.values())
            ceiling = max(installed.values())
            warnings.append("No symfony/* constraints in require; range taken from composer.lock.")

    groups = {}
    for n, c in sorted(constraints.items()):
        key = (c["dev"], c["constraint"].strip())
        groups.setdefault(key, []).append(n)
    for (dev, cons), names in sorted(groups.items()):
        c = constraints[names[0]]
        short = ", ".join(n.split("/")[1] for n in names)
        inst = sorted({fmt(installed[n]) for n in names if n in installed})
        label = f"symfony/{{{short}}}" if len(names) > 1 else names[0]
        sources.append({"source": f"composer.json {'require-dev' if dev else 'require'} {label}",
                        "value": cons, "min": fmt(c["min"]) if c["min"] != (0, 0) else "any",
                        "max": fmt(c["max"]) or "open", "installed": ", ".join(inst) or None})

    if floor and floor < OLDEST:
        warnings.append(f"Floor {fmt(floor)} is below Symfony 5.0. The references start at 5.x: treat this as an "
                        "upgrade project (4.4 -> 5.4 first) and use Symfony's UPGRADE-5.0.md.")
    # --- PHP -----------------------------------------------------------------
    php_req = req.get("php")
    php_floor = parse_constraint(php_req)[0] if php_req else None
    platform = ((composer.get("config") or {}).get("platform") or {}).get("php")
    if php_req:
        sources.append({"source": "composer.json require.php", "value": php_req})
    if platform:
        sources.append({"source": "composer.json config.platform.php", "value": platform})
    if floor and kind == "application":
        need = php_needed(floor)
        if need and php_floor and php_floor < vt(need):
            warnings.append(f"Symfony {fmt(floor)} needs PHP >= {need} but require.php allows {php_req}. "
                            f"The real PHP floor is {need}; suggest raising require.php (ask first).")
    # --- legacy packages, formats, tools ------------------------------------
    all_names = set(req) | set(req_dev) | {p.get("name") for p in (lock.get("packages") or []) + (lock.get("packages-dev") or [])}
    legacy = [{"package": n, "note": LEGACY[n], "direct": n in req or n in req_dev}
              for n in LEGACY if n in all_names]

    formats = {}
    xml_config = []
    cfg_dirs = ["config"] + ([] if kind == "application" else ["src/Resources/config", "Resources/config"])
    for rel in cfg_dirs:
        d = os.path.join(root, rel)
        if not os.path.isdir(d):
            continue
        for dp, dn, fns in os.walk(d):
            for fn in fns:
                ext = fn.rsplit(".", 1)[-1].lower()
                if ext not in ("yaml", "yml", "xml", "php"):
                    continue
                key = "yaml" if ext in ("yaml", "yml") else ext
                formats[key] = formats.get(key, 0) + 1
                if ext == "xml":
                    head = read_text(os.path.join(dp, fn))[:2000]
                    if re.search(r"symfony\.com/schema/(?:dic/services|routing)", head):
                        xml_config.append(os.path.relpath(os.path.join(dp, fn), root))
    if xml_config and (ceiling or LATEST) >= (7, 4):
        warnings.append(f"XML service/routing config ({', '.join(xml_config[:5])}): deprecated in 7.4, removed in 8.0. "
                        "Other XML (Doctrine, validator or serializer mapping) is not affected. See references/symfony-7.4.md.")

    tools = {}
    allreq = {**req, **req_dev}
    for tname, pkgs in {
        "rector": ["rector/rector"],
        "phpstan": ["phpstan/phpstan"],
        "phpstan-symfony": ["phpstan/phpstan-symfony"],
        "psalm": ["vimeo/psalm"],
        "psalm-symfony": ["psalm/plugin-symfony"],
        "php-cs-fixer": ["friendsofphp/php-cs-fixer", "php-cs-fixer/shim"],
        "phpunit": ["phpunit/phpunit"],
        "phpunit-bridge": ["symfony/phpunit-bridge"],
        "pest": ["pestphp/pest"],
    }.items():
        declared = next((p for p in pkgs if p in allreq), None)
        binpath = os.path.join(root, "vendor", "bin", tname)
        if declared or os.path.exists(binpath):
            tools[tname] = {"declared": declared, "installed": os.path.exists(binpath) or
                            os.path.isdir(os.path.join(root, "vendor", *(declared or "x/x").split("/")))}
    rector_cfg = os.path.join(root, "rector.php")
    if os.path.exists(rector_cfg):
        txt = read_text(rector_cfg)
        hints = []
        if re.search(r"withSymfonySets|SymfonySetList|SymfonyLevelSetList|withComposerBased\([^)]*symfony\s*:\s*true", txt):
            hints.append("Symfony sets configured")
        m = re.findall(r"SymfonySetList::SYMFONY_(\d)(\d)", txt)
        if m:
            hints.append("targets " + ", ".join(f"{a}.{b}" for a, b in m))
        sources.append({"source": "rector.php", "value": "; ".join(hints) or "present, no Symfony sets"})
    if os.path.exists(os.path.join(root, "bin", "console")):
        tools["bin/console"] = {"declared": None, "installed": True}
    dep_logs = []
    cache_dir = os.path.join(root, "var", "cache")
    if os.path.isdir(cache_dir):
        for dp, dn, fns in os.walk(cache_dir):
            if dp.count(os.sep) - cache_dir.count(os.sep) > 1:
                dn[:] = []
            dep_logs += [os.path.relpath(os.path.join(dp, f), root) for f in fns if f.endswith("Deprecations.log")]

    php_runtime = None
    if shutil.which("php"):
        try:
            php_runtime = subprocess.run(["php", "-r", "echo PHP_VERSION;"], capture_output=True,
                                         text=True, timeout=10).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            pass

    confidence = "high" if (installed or basis) else "low"
    if floor is None and not any("transitive dependencies" in w for w in warnings):
        warnings.append("No core symfony/* package found in composer.json or composer.lock. Is this a Symfony "
                        "project? Ask which version the code must support.")
    eff_ceiling = ceiling or LATEST
    next_major = None
    if eff_ceiling and eff_ceiling[1] == 4 and eff_ceiling[0] < LATEST[0]:
        next_major = f"{eff_ceiling[0] + 1}.0"
    elif eff_ceiling and eff_ceiling[0] == LATEST[0]:
        next_major = None

    flags = []
    if floor:
        flags += ["--min", fmt(floor)]
    flags += ["--max", fmt(eff_ceiling)]
    if pkg_floors:
        flags += ["--pkg", ",".join(f"{n.split('/')[1]}={fmt(v)}" for n, v in sorted(pkg_floors.items()))]

    result = {
        "root": root,
        "package_type": pkg_type,
        "kind": kind,
        "floor": fmt(floor),
        "ceiling": fmt(ceiling) if ceiling else f"open (treat as {fmt(LATEST)})",
        "features_up_to": fmt(floor),
        "deprecations_up_to": fmt(eff_ceiling),
        "next_major": next_major,
        "package_floors": {n: fmt(v) for n, v in sorted(pkg_floors.items())},
        "php": {"require": php_req, "platform": platform, "floor": fmt(php_floor), "runtime": php_runtime,
                "needed_by_symfony_floor": php_needed(floor) if floor else None},
        "confidence": confidence,
        "sources": sources,
        "legacy_packages": legacy,
        "config_formats": formats,
        "xml_service_or_routing_config": xml_config,
        "tools": tools,
        "deprecation_logs": dep_logs,
        "scanner_flags": " ".join(flags),
        "warnings": warnings,
    }
    if as_json:
        print(json.dumps(result, indent=2))
        return

    print(f"Project: {root}  (type: {pkg_type}, treated as {kind})")
    print(f"Floor (newest Symfony features allowed): {result['floor'] or '?'}  [confidence: {confidence}]")
    print(f"Ceiling (deprecations to fix up to):     {result['deprecations_up_to']}"
          + (f"  (declared: {result['ceiling']})" if not ceiling else ""))
    if next_major:
        print(f"Next major: {next_major}. Every deprecation up to {fmt(eff_ceiling)} must be fixed before moving to it.")
    if pkg_floors:
        print("Package floors above the global floor:")
        for n, v in sorted(pkg_floors.items()):
            print(f"  - {n}: {fmt(v)}")
    php_line = f"PHP: require.php {php_req or '-'}"
    if floor:
        php_line += f"; Symfony {fmt(floor)} itself needs PHP >= {php_needed(floor)}"
    if php_runtime:
        php_line += f"; local php {php_runtime} (not a target)"
    print(php_line)
    print("Sources:")
    for s in sources:
        extra = ""
        if s.get("min"):
            extra = f" -> {s['min']} .. {s.get('max') or 'open'}"
        if s.get("installed"):
            extra += f" (installed {s['installed']})"
        print(f"  - {s['source']}: {s['value']}{extra}")
    if formats:
        print("Config files:", ", ".join(f"{k} {v}" for k, v in sorted(formats.items())))
    if legacy:
        print("Legacy packages:")
        for l in legacy:
            print(f"  - {l['package']}{'' if l['direct'] else ' (transitive)'}: {l['note']}")
    print("Tools:", ", ".join(f"{k}{'' if v['installed'] else ' (declared, not installed)'}"
                              for k, v in tools.items()) or "none")
    if dep_logs:
        print("Container deprecation logs:", ", ".join(dep_logs))
    print(f"Scanner flags: {' '.join(flags)}")
    for w in warnings:
        print("WARNING:", w)


if __name__ == "__main__":
    main()
