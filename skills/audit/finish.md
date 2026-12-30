# Audit finish: steps 6 and 7

## 6. Write the audit log

First get the answer of the user to the question of step 5 (sub-step 7.1), because the log records it. If the work folder of the repo exists, write `<work folder>/audits/YYYY-MM-DD-HHMM.md` with this fixed layout. A finding has its path and its symbol, not a line number. Why: line numbers move with each commit.

```
# Audit YYYY-MM-DD HH:MM

Commit: <short hash>
Scope: <folder, or `whole repo`>
Load: <the expected load>

## Findings
1. [proven] <title>: `<path>` (`<symbol>`). #NNN
2. [read, asked] <title>: `<path>` (`<symbol>`).

## Left out
- <title>: `<path>` (`<symbol>`).

## Known
- <title>: `<path>`. #NNN, or `no issue`

## Ideas
- <title>: `<path>`. #NNN

## Dropped
- <title>: `<path>` (`<symbol>`). Reason: <reason>. ADR candidate
- [idea] <title>: `<path>`. Reason: not picked.

## Probes
- <the check and its result>

## Not read
- <the part>
```

- `Probes`: a mutation run has one entry with the command, the run time and the counts of killed and survived mutants.
- `Dropped`: keep the old entries of the last log. Add the tag `ADR candidate` only when the reason meets the 3 ADR rules of `domain-modeling`: hard to reverse, surprising without context, and the result of a real trade-off. The user writes the ADR later. Do not write it.
- `Ideas`: write these lines from the answer of the user to the question of step 5. One line for each picked idea, and the entries that step 0 copied. Skip the section when it has no entry.
- `Dropped`: each idea that the user does not pick gets an `[idea]` line. When the user gives a reason, that text replaces `not picked`. Keep the `[idea]` entries that step 0 copied.
- `#NNN` is the issue number. Step 7 adds it.

Done when each item in the report is in the log.

## 7. Turn findings into issues

1. Ask "Which findings and ideas become issues?" if the user did not answer yet. Wait for the numbers (for example "2, 5, I1"). With no findings and no ideas, or when the user answers "none", go to sub-step 5.
2. Group the picked findings (skip sub-steps 2 to 4 when no finding and no idea is picked) by seam, with a maximum of 6 findings in one issue. Show the groups before you write. Each picked idea is its own item and is not in a group.
3. Call `add-issue` one time for each group. Give it the 5 parts of each finding. `add-issue` sets the stage. Call `add-issue` for each picked idea with the form "add idea: <title>" and the proof path. This gives `stage: idea`, and the Match step does not run.
4. Write each `#NNN` in the log. For a picked idea, the `#NNN` is the number that `add-issue` gave to its new issue file. Decide it for each group by itself: the `#NNN` of a group is the number of the issue that got the group.
   - `add-issue` made a new issue (it printed no `edited:` line): use the new number from `--claim`. This includes the user answer "New issue" in the match question.
   - `add-issue` appended the group to an open issue (it printed `edited: <work folder>/issues/<file name>`): use the digits before the first `-` of the file name, as written. Example: `042-some-title.md` gives `#042`. The number from `--claim` stays unused.
5. Ship the log as the last step: call `commit-push` with the `--issues` form when the work folder is a symlink, and with the plain form if not. `commit-push` commits only the `<work folder>/...` paths that it gets.

Done when the `commit-push` call of the log has run.

Do not change code. The skill writes only the log, the probe files in the scratchpad, and the issues through `add-issue`.
