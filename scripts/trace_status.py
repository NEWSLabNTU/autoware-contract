"""Check status for the trace report: docs/trace/status.md (see docs/trace/README.md).

Runs every check recipe of the justfile with --format json, maps each
diagnostic to the requirement IDs it judges and writes docs/trace/status.md.
Called by `just trace-status` (scripts/trace.py --status). Slow: it runs the
checks. Needs the environment of docs/toolchain.md (ROS 2, Autoware 2.1.0,
PLAY_LAUNCH).

  --keep DIR   also save each recipe's raw output in DIR
  --from DIR   read the raw outputs saved by --keep instead of running the checks
"""
import collections
import datetime
import json
import os
import pathlib
import re
import subprocess

from provenance import ID, ROOT, contract_files, read_register, scan_yaml

OUT = ROOT / "docs" / "trace" / "status.md"
RECIPES = [
    ("check", "autoware.launch.xml (primary)"),
    ("check-psim", "planning_simulator.launch.xml"),
    ("check-e2e", "e2e_simulator.launch.xml (AWSIM)"),
    ("check-logsim", "logging_simulator.launch.xml"),
    ("check-tl-whole-image", "autoware.launch.xml, whole-image traffic lights"),
    ("check-carla", "e2e_simulator.launch.xml simulator_type:=carla"),
    ("check-island", "autoware.launch.xml against the safety island (target zephyr)"),
]
SEV_ORDER = {"error": 0, "warning": 1, "deviation": 2, "info": 3}
EXPLICIT = re.compile(r"\[requirement (" + ID + r")\]")
DEV_ID = re.compile(r"^\s*[\"']?(" + ID + r")\b")
MSG_LOC = re.compile(r"^([\w.-]+\.yaml):(\d+):")
TEXT_DIAG = re.compile(r"^\s*(error|warning|info)\[([\w:-]+)\]")


def run_recipes(keep=None, src=None):
    runs = []
    for recipe, tree in RECIPES:
        if src:
            d = pathlib.Path(src)
            out = (d / f"{recipe}.json").read_text()
            err = (d / f"{recipe}.err").read_text()
            code = int((d / f"{recipe}.exit").read_text())
        else:
            print(f"running just {recipe} ...", flush=True)
            p = subprocess.run(["just", "--no-deps", recipe, "--format", "json"], cwd=ROOT,
                               capture_output=True, text=True)
            out, err, code = p.stdout, p.stderr, p.returncode
            if keep:
                d = pathlib.Path(keep)
                d.mkdir(parents=True, exist_ok=True)
                (d / f"{recipe}.json").write_text(out)
                (d / f"{recipe}.err").write_text(err)
                (d / f"{recipe}.exit").write_text(str(code))
        diags, dec, i = [], json.JSONDecoder(), 0
        while True:
            j = out.find("\n[", i - 1) if i else (0 if out.startswith("[") else out.find("\n["))
            if j < 0:
                break
            try:
                v, i = dec.raw_decode(out, j + (out[j] == "\n"))
            except json.JSONDecodeError:
                i = j + 2
                continue
            diags += v
        summary = [l.strip() for l in err.splitlines() if "manifest(s) checked" in l or "contract(s):" in l] \
            or [l.strip() for l in err.splitlines() if l.startswith("Error:")][-1:]
        text = collections.Counter(m.group(1) + "[" + m.group(2) + "]" for l in err.splitlines()
                                   for m in [TEXT_DIAG.match(l)] if m)
        runs.append({"recipe": recipe, "tree": tree, "exit": code, "diags": diags,
                     "summary": "; ".join(summary), "text": text})
    return runs


class Index:
    """Key path -> (file, line, covering IDs) over every contract and platform file."""

    def __init__(self):
        self.paths = collections.defaultdict(list)  # path -> [(rel, line, cover)]
        self.own = collections.defaultdict(list)  # rel -> [(path, own tags)]
        self.devs = {}
        for p in contract_files():
            rel = str(p.relative_to(ROOT))
            lines, _ = scan_yaml(p)
            devs = collections.defaultdict(dict)
            for l in lines:
                self.paths[l.path].append((rel, l.n, tuple(l.cover)))
                if l.own:
                    self.own[rel].append((l.path, l.own))
                for sub in l.flow:
                    self.paths[l.path + "." + sub].append((rel, l.n, tuple(l.cover)))
                m = re.match(r"^deviations\[(\d+)\]\.reason$", l.path)
                if m:
                    dm = DEV_ID.match(l.value or "")
                    devs[int(m.group(1))] = (l.n, dm.group(1) if dm else None)
            self.devs[rel] = devs

    def cover_at(self, rel, n):
        for p, hits in self.paths.items():
            for h in hits:
                if h[0] == rel and h[1] == n:
                    return h[2]
        return ()

    def inside(self, rel, path):
        """The tags inside the item at path (its descendants' own tags)."""
        ids = []
        for p, own in self.own[rel]:
            if p.startswith(path + ".") or p.startswith(path + "["):
                ids += [i for i in own if i not in ids]
        return ids

    @staticmethod
    def rewrites(path):
        """A cross-scope path names a node by its FQN; contracts key it by name."""
        out = [path]
        m = re.match(r"^nodes\.(/[^.]*)\.(.*)$", path)
        if m:
            out.append(f"nodes.{m.group(1).rsplit('/', 1)[1]}.{m.group(2)}")
        m = re.match(r"^(sub|pub)_endpoints\.(/[^.]*)\.(.*)$", path)
        if m:
            node, ep = m.group(2).rsplit("/", 2)[-2:]
            out.append(f"nodes.{node}.{m.group(1)}.{ep}.{m.group(3)}")
        return out

    def at(self, path, rel=None):
        """The (file, line, cover) for a diagnostic's at-path, or None."""
        for p in self.rewrites(path) if rel is None else [path]:
            hit = self._at(p, rel)
            if hit:
                return hit
        return None

    def _at(self, path, rel):
        cur, depth = path, 0
        while cur:
            hits = [h for h in self.paths.get(cur, []) if rel is None or h[0] == rel]
            if hits and (rel is not None or len({h[0] for h in hits}) == 1 or len({h[2] for h in hits}) == 1):
                if rel is None and depth and cur.count(".") < 1:
                    return None
                return hits[0]
            if rel is None and hits:
                return None  # ambiguous across files
            if "." not in cur:
                break
            cur = cur.rsplit(".", 1)[0]
            depth += 1
        return None


def map_diag(d, index):
    msg = d.get("message", "")
    rel = (d.get("contract_path") or "").removeprefix("./") or None
    loc, did, mcover = None, None, ()
    m = MSG_LOC.match(msg)
    if m:  # "<file>.yaml:<line>: ..." names the line that states the value
        cands = [r for r in index.devs if r.rsplit("/", 1)[-1] == m.group(1)]
        f = rel if rel in cands else (cands[0] if len(cands) == 1 else None)
        if f:
            loc, mcover = (f, int(m.group(2))), index.cover_at(f, int(m.group(2)))
    by = d.get("deviated_by") or {}
    brel = (by.get("contract_path") or "").removeprefix("./")
    if d.get("deviated") and brel in index.devs and by.get("entry") in index.devs[brel]:
        n, did = index.devs[brel][by["entry"]]
        loc = (brel, n)
    ids = EXPLICIT.findall(msg)
    if ids:
        return sorted(set(ids)), "requirement in the message", loc
    if d.get("deviated"):
        m = DEV_ID.match(d.get("reason") or "")
        if m:
            return [m.group(1)], "deviation reason", loc
        if did:
            return [did], "deviation reason", loc
    if mcover:
        return list(mcover), "tag covering the line the message names", loc
    path = d.get("path")
    if path:
        hit = index.at(path, rel if rel in index.devs else None)
        if hit and hit[2]:
            return list(hit[2]), "tag covering the location", (hit[0], hit[1])
        if hit:
            p = next((q for q in index.rewrites(path) if any(h[1] == hit[1] for h in index.paths.get(q, []))), path)
            ids = index.inside(hit[0], p)
            if ids:
                return ids, "tags inside the item", (hit[0], hit[1])
            return [], "location has no tag", (hit[0], hit[1])
    return [], "", None


def esc(s):
    return " ".join(s.split()).replace("|", "\\|").replace("<", "&lt;")


def head(msg, n=180):
    first = msg.strip().splitlines()[0] if msg.strip() else ""
    return esc(first if len(first) <= n else first[:n - 1] + "…")


def main(argv):
    keep = argv[argv.index("--keep") + 1] if "--keep" in argv else None
    src = argv[argv.index("--from") + 1] if "--from" in argv else None
    runs = run_recipes(keep, src)
    entries = read_register()
    page_of = {e.id: e.subsystem for e in entries}
    index = Index()
    groups = collections.OrderedDict()  # dedupe one diagnostic seen in several trees
    for r in runs:
        for d in r["diags"]:
            sev = "deviation" if d.get("deviated") else d.get("severity", "?")
            # the scope number differs between trees; the finding does not
            msg = re.sub(r"\(scope \d+\)", "(scope)", d.get("message", ""))
            key = (sev, d.get("rule", ""), d.get("contract_path") or "", d.get("path") or "", msg)
            g = groups.setdefault(key, {"d": d, "sev": sev, "trees": []})
            if r["recipe"] not in g["trees"]:
                g["trees"].append(r["recipe"])
    by_id = collections.defaultdict(list)
    unmapped = []
    for key, g in groups.items():
        ids, how, loc = map_diag(g["d"], index)
        g["how"], g["loc"] = how, loc
        if ids:
            for i in ids:
                by_id[i].append(g)
        else:
            unmapped.append(g)

    def where(g):
        d = g["d"]
        at = f"`{esc(d.get('path') or '')}`" if d.get("path") else ""
        if g["loc"]:
            rel, n = g["loc"]
            return f"[{rel}:L{n}](../../{rel}#L{n}) {at}"
        return (esc(d.get("contract_path") or d.get("file") or "") + " " + at).strip()

    def trees(g):
        return ", ".join(g["trees"]) if len(g["trees"]) < len(runs) else "all"

    def order(g):
        return (SEV_ORDER.get(g["sev"], 9), g["d"].get("rule", ""), g["d"].get("path") or "", g["d"].get("message", ""))

    pl = os.environ.get("PLAY_LAUNCH", "play_launch")
    try:
        ver = subprocess.run([pl, "--version"], capture_output=True, text=True).stdout.strip() if not src else "(from saved runs)"
    except OSError:
        ver = "?"
    out = ["# Check status", "",
           f"Generated by `just trace-status` (scripts/trace_status.py) on {datetime.date.today()} with "
           f"{ver or pl}; not covered by `just trace --check`, so it may be older than the contracts. "
           "How to read it: [README](README.md).", "",
           "Each diagnostic of the latest runs is mapped to the requirement IDs it judges: an explicit "
           "`[requirement ID]` in the message (hazards), else the ID a deviation's reason starts with, else the "
           "tag covering the contract line its `at` key path names. A diagnostic reported by several trees is "
           "listed once with the trees; \"all\" means every run below.", "",
           "## Runs", "",
           "| recipe | tree | exit | error | warning | deviation | info | text-only scheduling findings | summary |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in runs:
        c = collections.Counter("deviation" if d.get("deviated") else d.get("severity") for d in r["diags"])
        text = ", ".join(f"{k} ×{v}" for k, v in sorted(r["text"].items()))
        out.append(f"| `just {r['recipe']}` | {esc(r['tree'])} | {r['exit']} | {c['error']} | {c['warning']} | "
                   f"{c['deviation']} | {c['info']} | {esc(text)} | {esc(r['summary'])} |")
    nmap = sum(1 for g in groups.values() if g not in unmapped)
    out += ["", f"{len(groups)} distinct diagnostics: {nmap} mapped to {len(by_id)} requirement IDs, "
            f"{len(unmapped)} unmapped. Text-only scheduling findings (`sched:*`) name a platform file but no key "
            "path and are counted, not mapped.", ""]
    sev_count = lambda gs: collections.Counter(g["sev"] for g in gs)
    out += ["## Verdict by requirement", "",
            "| ID | error | warning | deviation | info |", "|---|---|---|---|---|"]
    known = {e.id for e in entries}
    for i in sorted(by_id, key=lambda i: (page_of.get(i, "~"), i)):
        c = sev_count(by_id[i])
        out.append(f"| [{i}](#{i.lower()}) | {c['error'] or ''} | {c['warning'] or ''} | {c['deviation'] or ''} | {c['info'] or ''} |")
    out.append("")
    for i in sorted(by_id, key=lambda i: (page_of.get(i, "~"), i)):
        page = f"[requirement]({page_of[i]}.md#{i.lower()})" if i in known else "**not in the register**"
        out += [f"### {i}", "", page, "", "| trees | severity | rule | where | mapped by | message |",
                "|---|---|---|---|---|---|"]
        for g in sorted(by_id[i], key=order):
            out.append(f"| {trees(g)} | {g['sev']} | `{g['d'].get('rule', '')}` | {where(g)} | {g['how']} | {head(g['d'].get('message', ''))} |")
        out.append("")
    clean = [e for e in entries if e.id not in by_id]
    out += ["## Requirements no diagnostic names", "",
            "No run reported anything these IDs cover (a clean verdict, or a requirement the checker does not judge).", ""]
    out.append(" · ".join(f'<a id="{e.id.lower()}"></a>[{e.id}]({e.subsystem}.md#{e.id.lower()})' for e in clean))
    out += ["", f"## Unmapped diagnostics ({len(unmapped)})", "",
            "No requirement ID could be derived: a cross-scope finding whose key path no single contract file holds, "
            "or a location no tag covers.", "",
            "| trees | severity | rule | where | message |", "|---|---|---|---|---|"]
    for g in sorted(unmapped, key=order):
        out.append(f"| {trees(g)} | {g['sev']} | `{g['d'].get('rule', '')}` | {where(g)} | {head(g['d'].get('message', ''))} |")
    OUT.write_text("\n".join(out).rstrip() + "\n")
    print(f"docs/trace/status.md: {len(groups)} distinct diagnostics, {nmap} mapped to {len(by_id)} IDs, "
          f"{len(unmapped)} unmapped")
    return 0
