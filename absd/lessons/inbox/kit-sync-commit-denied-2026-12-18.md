# Problem report: the kit-sync commit that install prints is refused by the kit's own settings (2026-12-18)

Source: product install of ABSD 3.23.0 (greenfield, JokerCardGame), run by Claude Code in auto mode.

## What happened

1. `python3 ../ABSD/absd/tooling/absd_sync.py install --from ../ABSD --to .` completed and printed, under "Next steps":
   `git add -A && git commit -m "absd: install ABSD 3.23.0" --trailer "ABSD-Sync: install 3.23.0"`.
2. The same install had seeded `.claude/settings.json`. Its deny list includes `Bash(git add -A:*)`,
   `Bash(git add --all:*)` and `Bash(git commit -a:*)`.
3. The agent ran the printed command and was refused twice. The install stopped half done: the kit was on disk but
   not committed. The owner had to step in.

## Expected

Following the kit's own printed steps, inside the repository it has just set up, works without breaking the kit's
own rules.

## Ask

You have this problem: find it and fix it, everywhere it occurs. The README's "Start a new product" shows the same
command, and upgrade and migrate-v1 may print the same thing. Earlier inbox reports (acceptance-review-2026-10-25,
acceptance-fixtures-2026-10-25) raised `git add -A` in the printed sync commit for other reasons, and it is still
there.
