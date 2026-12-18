# Proposal: the printed kit-sync commit is denied by the kit's own settings (2026-12-18)

Source: a product install of ABSD 3.23.0 (greenfield), run by Claude Code in auto mode.

1. `absd_sync.py install` seeds `.claude/settings.json`, whose deny list holds `Bash(git add -A:*)`,
   `Bash(git add --all:*)` and `Bash(git commit -a:*)`. Its "Next steps" then print
   `git add -A && git commit … --trailer "ABSD-Sync: install …"`, and the README shows the same command. Run by an
   agent in that repository, the printed command is refused by the settings the install has just written, and the
   install stops half done.
2. The same `git add -A` was already reported in acceptance-review-2026-10-25 (it sweeps unrelated product changes,
   untracked `.env` files and build output into the sync commit) and acceptance-fixtures-2026-10-25. The rule exists
   (ci-and-release-gates: stage own paths, never the whole tree); the tool and README never followed it.

Proposal: install, upgrade and migrate-v1 print `git add -- <the paths they wrote>` followed by `git status` and the
commit; the README shows the same shape.
