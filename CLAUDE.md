# autoware-contract

Deployable rlm contracts for Autoware, one branch per Autoware release
(`autoware-2.1.0` is current and the default branch; `autoware-1.5.0` is
frozen). Read README.md first.

## Where things live

| You need | Go to |
|---|---|
| Provenance tags (AWF/GAP/REC) and register format | docs/provenance.md |
| Requirement registers | docs/requirements/<subsystem>.md |
| Requirement trace (source <-> requirement <-> contract line, check status) | docs/trace/README.md (`just trace`, `just trace-status`) |
| Speed, stop profile, FTTI derivation | docs/odd.md |
| How a vehicle, sensor kit, map and platform plug in | docs/deployment.md |
| Autoware and toolchain version pins | docs/sources.md, docs/toolchain.md |
| Plan and progress | GitHub: tracking issues (label C-tracking) and milestones |
| Bugs, Autoware findings, upstream tool issues | GitHub issues (C-bug, C-finding, C-upstream) |

docs/roadmap.md and the tables in docs/upstream.md are frozen history; GitHub
is the only tracker.

## Workflow

- Push directly to the `autoware-<version>` branch; history is linear (the
  ruleset refuses force-push, deletion and merge commits). `git pull --rebase`,
  never merge. Stage named paths, never `git add -A`.
- Run `just hooks` once; the pre-push hook runs `just lint`. Run `just check`
  (needs Autoware 2.1.0 and play_launch, see docs/toolchain.md) before pushing a
  contract change.
- Commit messages: `type(scope, #N): what changed`, `Part of #N` for partial
  work, `Closes #N` only on the commit that meets the issue's acceptance. End
  with the Co-Authored-By and Claude-Session trailers.
- File issues with `gh issue create --label A-x,C-y,P-z --body-file f`; the
  body states symptom, evidence (exact check line, commit), cause if known and
  acceptance. A work item is a sub-issue of its tracking issue.
- After a push that addresses an issue, `gh issue comment N` with the SHA and
  what was verified; close it when acceptance is met.
- Upstream fixes go to rlm and play_launch main (pushed) or nano-ros (PR only);
  track them here as C-upstream issues.
