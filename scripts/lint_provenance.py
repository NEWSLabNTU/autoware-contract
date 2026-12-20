#!/usr/bin/env python3
"""Check that every value in a contract carries a provenance tag.

See docs/provenance.md. A tag is [AWF|GAP|REC-<SUB>-nnn] in a YAML comment,
either at the end of the line or in the comment block directly above it. A
tag on a mapping key covers every key nested under it.

Errors (exit 1):
  untagged   a line writes a tagged-class key and neither it nor an ancestor
             carries a tag
  undefined  a tag ID has no entry in docs/requirements/*.md
  withdrawn  a tag cites an entry whose Status is withdrawn
Warnings:
  unused     a register entry no file uses (withdrawn entries excepted)
Platform files (*.system.<target>.yaml) are checked too, but only warned.
"""
import re
import sys

from provenance import KEY_RE, ROOT, TAG, contract_files, is_platform_file, read_register, split_comment


def lint_file(path, rel):
    errors, used = [], set()
    stack = []  # (indent, covered)
    pending = False  # a tag in the comment block directly above
    in_block_scalar = None
    for n, raw in enumerate(path.read_text().splitlines(), 1):
        code, comment = split_comment(raw)
        for m in TAG.finditer(comment):
            used.add(m.group(1))
        if not code.strip():
            if comment and TAG.search(comment):
                pending = True
            elif not comment:
                pending = False
            continue
        indent = len(code) - len(code.lstrip(" -"))
        if in_block_scalar is not None:
            if indent > in_block_scalar:
                continue
            in_block_scalar = None
        while stack and stack[-1][0] >= indent:
            stack.pop()
        tagged = pending or bool(TAG.search(comment))
        covered = tagged or any(c for _, c in stack)
        stripped = code.strip()
        m = KEY_RE.search(stripped)
        # A block header ("key:" with nothing after it) carries no value of its
        # own; the lines nested under it are checked instead.
        is_header = m is not None and stripped.rstrip().endswith(":") and stripped.count(":") == 1
        if m and not covered and not is_header:
            errors.append(f"{rel}:{n}: untagged '{m.group(1)}': {stripped[:80]}")
        stack.append((indent, covered))
        if re.search(r":\s*[|>][-+]?\s*$", code):
            in_block_scalar = indent
        pending = False
    return errors, used


def main():
    entries = read_register()
    register = {e.id: e.md for e in entries}
    withdrawn = {e.id for e in entries if e.withdrawn}
    errors, warnings, used_all = [], [], set()
    files = contract_files()
    for p in files:
        rel = p.relative_to(ROOT)
        errs, used = lint_file(p, rel)
        used_all |= used
        (warnings if is_platform_file(p) else errors).extend(errs)
        for tag in sorted(used - register.keys()):
            errors.append(f"{rel}: undefined tag {tag} (no entry in docs/requirements/)")
        for tag in sorted(used & withdrawn):
            errors.append(f"{rel}: tag {tag} cites a withdrawn entry ({register[tag]})")
    for tag in sorted(register.keys() - used_all - withdrawn):
        warnings.append(f"{register[tag]}: unused register entry {tag}")
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    counts = {c: sum(1 for t in used_all if t.startswith(c)) for c in ("AWF", "GAP", "REC")}
    print(f"{len(files)} files, {len(register)} register entries, "
          f"tags used: AWF {counts['AWF']}, GAP {counts['GAP']}, REC {counts['REC']}; "
          f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
