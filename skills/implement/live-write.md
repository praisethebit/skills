# Live write

A live write changes data on a live system: a database, a host or a store. The review must see the write before it runs. Why: a bug that the review finds after the write needs a second write on live data.

1. Write the script and its dry-run plan (the list of each change that the write makes). Do not write yet.
2. Run step 4.1 to 4.6 of `~/.claude/skills/implement/SKILL.md` on the script and the plan. Give the review the paths of the script and the plan.
3. Fix each in-scope finding, and make the plan again.
4. Ask the user before the write, as the issue says. Then do the write.

Done when the write ran on a plan that has no open in-scope finding. The review of step 4 after the write needs no new run for the script, only for the other changes of the issue.
