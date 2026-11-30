# Invocation brief — the only way the Manager delegates

Workers see none of the Manager's conversation. Every delegation passes this brief, filled in completely, as the
whole prompt. A worker that receives a request without a brief refuses and answers "ABSD brief missing".

```markdown
# ABSD brief — <agent> · <mode>

| Field | Value |
|---|---|
| Cycle | C### — <slug> (branch `absd/C###-<slug>`) |
| Route | Mode F / S / D / B / X / R (a change request keeps its cycle's letter, Mode C) — step <n> of `absd-project/working/cycle.md` |
| Agent mode | one of — Analyst: Analyze · Delta · Catalogue apply · Designer: Design · Design System · Design QA · Architect: Architect · Delta · Foundation · Tester: Baseline · Facts · Plan & Bind · Reproduce · Verify · Log · Builder: Build · Fix · Auditor: Architecture Review · Audit (cycle, defect, Mode S, cross-cycle) · Re-audit |
| Model | <level> → <model> — the PIPE-1 level for this role and step, mapped by `context.md` §14 (ABSD:PIPE-2) |
| Iteration | Builder pass <n>/3 · gate round <n>/3 · halts <n>/3 |
| Revision | HEAD <sha> · product SHA <sha> (last commit outside `absd-project/`) · T-SHA chain <sha, …, oldest first, or "not yet"> |
| Resume | "fresh start" or "resume from <artifact section / WP-n>; artifact status IN-PROGRESS" |

## Read first
- `absd/RULES.md` (always) and the checklists of your manual's playbook list (`absd/tooling/checklists.py <files>`)
- `absd-project/context.md`
- <input artifacts, each with its path — a delta names the exact parts or sections to read (`architecture/S2-deploy.md`,
  `analysis.md` §5), never "all of"; the Auditor and the Tester keep their full reading>

## Produce
- <artifact path(s)> — full / delta (unchanged sections: "Unchanged — <reason>")
- Commit only your own paths (+ `absd-project/working/evidence/<agent>/`) with trailers `ABSD-Agent: <agent>` and
  `ABSD-Cycle: C###`; leave the working tree clean
- Temporary files only in one directory you create for this run; remove it before you reply, also after a failure
  (ABSD:PIPE-9)
- Tester Log only: the lesson ids to write (`DEF-n → <slug>-L<n>`), from `absd-project/lessons.md`

## Address (only when routed back)
| Finding | Severity | Source | What is expected |
|---|---|---|---|
| C###/F-n | Major | audit.md | <one line> |

## Constraints for this run
- <scope limits: Mode S delta, defect ids, profiles in scope, sections to leave untouched>
- <Facts: the external systems and EXT ids in scope; Design QA ∥ Audit: the product SHA both review>

## Reply format (≤ 15 lines, never artifact contents)
Status: COMPLETE | COMPLETE-WITH-CONFLICTS | HALTED | BLOCKED | IN-PROGRESS (interrupted)
Artifacts: <paths> · Commit: <sha>
Findings: Critical <n> · Major <n> · Minor <n>
Blockers / questions for the Manager: <list or "none">
Temp: clean | <what is left and why>
```

## Manager checklist before sending

- [ ] `cycle.md` updated: invocation logged (agent, mode, brief summary, time).
- [ ] Model resolved (role · step → level → model) and passed with the invocation, not left to frontmatter (ABSD:PIPE-2).
- [ ] Working tree clean (`git status --porcelain` empty) and on the cycle branch.
- [ ] Every input artifact the worker needs has passed its gate (or the brief says it is a draft input).
- [ ] Findings to address are copied with their ids — never paraphrased into new requirements.
- [ ] No technical decision is made in the brief; questions go to the owner agent, business questions to the user.
