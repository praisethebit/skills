# Audit step 0: read the audit log

The audit log is the memory of past audits. One file for each audit: `<work folder>/audits/YYYY-MM-DD-HHMM.md`. Ticket labels are not reliable, so use the log and the code.

1. Read the newest file in `<work folder>/audits/`. If there is no file, go to step 1 of `SKILL.md`. Read a log in an older layout in the same way. A log with no `Scope:` line has the scope `whole repo`.
2. Open each logged finding, left-out entry and known entry at its path. Sort it: **gone** (the code no longer has the fault) or **still there**. A `Dropped` entry whose fault is gone is also gone: do not copy it to the new log. An `[idea]` entry of `Dropped` is not a fault: sub-step 3a handles it.
3. Sort each finding that is still there:
   - **known**: its `#NNN` is an open issue (the issue file has `status: open`). For a finding with no number, an open issue in the issue folder has a title that names it.
   - **dropped**: the log has it under `Dropped`.
   - **open**: none of these.

   When `#NNN` is a closed issue and the fault is still there, report the fault as a new finding and name the closed issue.

   3a. Ideas. Read only the newest log, the same as for findings.
   - Copy each `## Ideas` entry whose issue file is still open in the issue folder (any stage) to the new `## Ideas` section. Remove an entry whose issue file is in `done/` or is missing.
   - Copy each `[idea]` entry of `Dropped` to the new `Dropped` section. Make no check and ask no question.
   - A new audit does not suggest an idea that has the same proof path and the same subject as an entry in `## Ideas` or an `[idea]` entry in `Dropped`.
4. Ask about each open finding that has no `asked` tag in the log. Use `AskUserQuestion` with a maximum of 4 findings in one call, and make as many calls as needed. Give each finding these options: `report it again` and 2 or 3 drop options. Write each drop option from the code of that finding, with the reason in the label (for example `drop: too small to merge`, `drop: differs on purpose`). The user can give a different drop reason in the text of "Other". If the text of "Other" says the user wants to keep the finding, treat it as `report it again`. The reason in the `Dropped` entry of the log is the text of the selected drop option without the `drop: ` prefix, or the text of "Other". Start no second dialog for the reason. A finding that the user wants again gets the tag `asked` in `Findings` of the new log, and you report it as a new finding. A finding with the tag `asked` is reported as a new finding and is not asked again.
5. Find the diff since the last audit. Read `Commit:` and `Scope:` of the newest log. Skip this sub-step when the scope of the log differs from the scope of this audit, or when the commit is not in the history. If not, run `git diff --stat <Commit>..HEAD -- <scope>`. For the scope `whole repo`, give no pathspec: run `git diff --stat <Commit>..HEAD`.
   - With 0 changed files, ask one question with `AskUserQuestion`: `continue with new probes` or `stop`. When the user selects `stop`, write no log and end the skill.
   - The report states one line after `What this repo does:`: "N files changed since the audit of <date>."
6. Put the logged `Not read` parts first in your reading plan. Put the changed files of the diff after them. Pick probes that differ from the logged `Probes`. The mutation probe of step 3 is an exception: run it again.

7. Count the entries of the old log: findings, left-out entries, known entries and `Dropped` entries. Do not count `## Ideas` entries and `[idea]` entries of `Dropped`. The sum of gone, known, dropped and reported again must equal that count. If not, find the entry that you did not sort, and sort it with sub-steps 2 to 4.

Done when each logged finding is gone, known, dropped, or reported again, the idea entries are copied or removed by sub-step 3a, the count check from sub-step 7 matches, and the diff rule has run.
