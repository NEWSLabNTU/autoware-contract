"""Shared parsing for the provenance lint and the trace report.

See docs/provenance.md. Stdlib only, so the lint runs anywhere Python 3 does.

- the tag, register-entry and tagged-key patterns;
- split_comment(): a YAML line into code and comment;
- contract_files(): every contract and platform file of the repository;
- read_register(): the register entries of docs/requirements/*.md;
- scan_yaml(): a contract file line by line, with each line's key path and the
  tags that cover it (its own, or the nearest tagged ancestor's).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ID = r"(?:AWF|GAP|REC)-[A-Z0-9]+-\d{3}"
TAG = re.compile(r"\[(" + ID + r")\]")
ID_RE = re.compile(r"\b(" + ID + r")\b")
ENTRY = re.compile(r"^###\s+(" + ID + r")\b", re.M)
WITHDRAWN = re.compile(r"^- \*\*Status:\*\*\s+withdrawn\b", re.M)
FIELD = re.compile(r"^- \*\*([^*]+?):\*\*\s?(.*)$")
KEYS = {
    # requirements
    "min_rate", "max_rate", "max_age", "max_outage", "availability", "max_latency", "max_jitter", "drop",
    "miss", "arrival_curve", "max_response", "fault_reaction", "within",
    "max_transport", "integrity", "ftti", "settle", "fallback", "overrides",
    "commands", "independence", "deadline_by", "max_publish_age", "outages",
    # design / facts with a value
    "rate", "period", "reliability", "durability", "depth", "history",
    "deadline", "lease_duration", "timeout", "sampled", "sync", "source_latency",
}
KEY_RE = re.compile(r"(?:^|[{,\s])(" + "|".join(sorted(KEYS)) + r")\s*:")


def split_comment(line):
    """Return (code, comment) splitting at the first # outside quotes."""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i], line[i + 1:]
    return line, ""


def contract_files(root=ROOT):
    """Contract and platform files, sorted, as paths under root."""
    return sorted(p for p in root.rglob("*.yaml")
                  if ".git" not in p.parts and "docs" not in p.parts
                  and (p.name.endswith(".contract.yaml") or ".system." in p.name))


def is_platform_file(path):
    return ".system." in pathlib.Path(path).name


class Entry:
    """One register entry: ### <ID> — <title>, then - **Field:** value lines."""

    def __init__(self, id_, title, md, line, heading):
        self.id, self.title, self.md, self.line, self.heading = id_, title, md, line, heading
        self.fields = []  # [(name, text)], text keeps continuation lines
        self.body = ""

    def field(self, name):
        for n, text in self.fields:
            if n == name:
                return text
        return None

    @property
    def cls(self):
        return self.id.split("-")[0]

    @property
    def subsystem(self):
        return self.md.stem

    @property
    def withdrawn(self):
        return bool(WITHDRAWN.search(self.body))


def read_register(root=ROOT):
    """Every entry of docs/requirements/*.md, in file order (files sorted)."""
    entries = []
    for md in sorted((root / "docs" / "requirements").glob("*.md")):
        lines = md.read_text().splitlines()
        rel = md.relative_to(root)
        cur = None
        for n, line in enumerate(lines, 1):
            m = ENTRY.match(line)
            if m:
                title = line[m.end():].strip().lstrip("—-").strip()
                cur = Entry(m.group(1), title, rel, n, line[3:].strip())
                entries.append(cur)
                continue
            if cur is None:
                continue
            if line.startswith("#"):  # the next heading ends the entry
                cur = None
                continue
            cur.body += line + "\n"
            f = FIELD.match(line)
            if f:
                cur.fields.append([f.group(1).strip(), f.group(2)])
            elif cur.fields and line.strip() and (line.startswith(" ") or line.startswith("\t")):
                cur.fields[-1][1] += "\n" + line
    return entries


KEY_AT = re.compile(r"""^("[^"]*"|'[^']*'|[^\s:#'"{\[][^:#]*?)\s*:(?:\s|$)""")


def _unquoted(code):
    """The code with quoted strings blanked, so brackets in them do not count."""
    out, quote = [], None
    for ch in code:
        if quote:
            if ch == quote:
                quote = None
            out.append(" ")
        elif ch in "'\"":
            quote = ch
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def _flow_keys(text):
    """Relative key paths written in a one-line flow mapping `{ a: 1, b: { c: 2 } }`."""
    out, stack, token, quote = [], [], "", None
    for i, ch in enumerate(text):
        if quote:
            token += ch
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
            token += ch
        elif ch in "{[":
            stack.append([ch, None])
            token = ""
        elif ch in "}]":
            if stack:
                stack.pop()
            token = ""
        elif ch == ":" and stack and stack[-1][0] == "{" and text[i + 1:i + 2] in (" ", "{", "[", ""):
            stack[-1][1] = token.strip().strip("'\"")
            out.append(".".join(k for kind, k in stack if kind == "{" and k))
            token = ""
        elif ch == ",":
            if stack and stack[-1][0] == "{":
                stack[-1][1] = None
            token = ""
        else:
            token += ch
    return out


class Line:
    __slots__ = ("n", "raw", "code", "comment", "path", "own", "cover", "cover_line",
                 "key", "value", "is_value", "is_header", "flow")


def scan_yaml(path):
    """Scan a contract file the way the lint reads it.

    Returns (lines, orphans): lines are Line records for every line that
    holds a key or a list item; orphans are (line, [ids]) for tagged comment
    blocks that attach to no key (a blank line follows them, or the file ends).
    A line's own tags are the tags in its end-of-line comment and in the
    comment block directly above it; its cover is its own tags, or else the
    nearest ancestor's.
    """
    text = pathlib.Path(path).read_text().splitlines()
    out, orphans = [], []
    frames = []  # dicts: indent, seg, item, tags, tag_line, nitems
    pending, pending_line = [], None
    in_block_scalar = None
    open_brackets = 0
    for n, raw in enumerate(text, 1):
        code, comment = split_comment(raw)
        if open_brackets > 0:  # continuation of a multi-line flow collection
            u = _unquoted(code)
            open_brackets += u.count("[") + u.count("{") - u.count("]") - u.count("}")
            continue
        if not code.strip():
            if comment:
                ids = TAG.findall(comment)
                if ids:
                    if not pending:
                        pending_line = n
                    pending += ids
            elif pending:
                orphans.append((pending_line, pending))
                pending = []
            continue
        col = len(code) - len(code.lstrip(" "))
        rest = code.strip()
        indent = len(code) - len(code.lstrip(" -"))  # the lint's indent
        if in_block_scalar is not None:
            if indent > in_block_scalar:
                continue
            in_block_scalar = None
        item = rest.startswith("- ") or rest == "-"
        if item:
            while frames and (frames[-1]["indent"] > col or (frames[-1]["indent"] == col and frames[-1]["item"])):
                frames.pop()
            parent = frames[-1] if frames else None
            idx = 0
            if parent is not None:
                parent["nitems"] += 1
                idx = parent["nitems"] - 1
            frames.append({"indent": col, "seg": f"[{idx}]", "item": True, "tags": [], "tag_line": None, "nitems": 0})
            rest = rest[1:].lstrip()
            col = indent
        else:
            while frames and frames[-1]["indent"] >= col:
                frames.pop()
        own = list(dict.fromkeys(pending + TAG.findall(comment)))
        own_line = n
        pending = []
        rec = Line()
        rec.n, rec.raw, rec.code, rec.comment = n, raw, code, comment
        rec.key, rec.value, rec.flow = None, rest, []
        m = KEY_AT.match(rest)
        if m:
            rec.key = m.group(1).strip("'\"")
            rec.value = rest[m.end():].strip()
            frames.append({"indent": col, "seg": rec.key, "item": False, "tags": own, "tag_line": own_line if own else None, "nitems": 0})
            if rec.value.startswith("{"):
                rec.flow = _flow_keys(rec.value)
        elif item and own:
            frames[-1]["tags"], frames[-1]["tag_line"] = own, own_line
        segs = []
        for f in frames:
            if f["item"] and segs:
                segs[-1] += f["seg"]
            else:
                segs.append(f["seg"])
        rec.path = ".".join(segs)
        rec.own = own
        rec.cover, rec.cover_line = own, (n if own else None)
        if not own:
            for f in reversed(frames[:-1] if (m or item) else frames):
                if f["tags"]:
                    rec.cover, rec.cover_line = f["tags"], f["tag_line"]
                    break
        km = KEY_RE.search(rest)
        rec.is_header = km is not None and rest.rstrip().endswith(":") and rest.count(":") == 1
        rec.is_value = km is not None and not rec.is_header
        out.append(rec)
        if re.search(r":\s*[|>][-+]?\s*$", code):
            in_block_scalar = indent
        u = _unquoted(code)
        bal = u.count("[") + u.count("{") - u.count("]") - u.count("}")
        if bal > 0:
            open_brackets = bal
    if pending:
        orphans.append((pending_line, pending))
    return out, orphans
