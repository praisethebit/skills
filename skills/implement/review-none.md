# A card with `review: none`

Read `## Review key` in `~/.claude/issue-tracker.md` first: it says which file counts as code. The key works in each repo, with or without the switch line.

## Safety rule

Run it before the skip, and again before step 5.

1. List each path that this session changed: `git status --porcelain --untracked-files=all`, the paths of each commit of this session, and each file that you changed outside the repo. Leave out a temporary file in the scratchpad that the card does not deliver.
2. When one path counts as code, the card gets the full review. Run step 4 with each sub-step, write in the `## Answer` which path made the review run, and remove a `Review: skipped` line. At the run before step 5, a review that already ran is enough.
3. When no path counts as code, apply the skip.

## Skip

- Skip sub-steps 1, 2, 4 and 5 of step 4, and the part of sub-step 6 about review findings.
- Run each other sub-step of step 4: the device check, its failures, the full test run and the owner check.
- With no review to wait for, run the tests that the repo `AGENTS.md` asks for before a device check, then sub-step 3, at once. Sort a device-check failure by the rules of sub-step 5.
- A review that `live-write.md` asks for stays: its script is code.
- Write this line in the `## Answer`: ``Review: skipped (`review: none`)``.
