# Owner check

The owner uses the changed app on the local machine before the ticket closes. `NNN` is the issue number.

## Start command

The repo `AGENTS.md` names the start command in one line that starts with `Owner check:`, for example ``Owner check: `scripts/owner-check.sh <folder>`.``

The contract of the command. Each repo command meets it:

- It takes one folder outside the repo, and makes the folder when it does not exist.
- It starts the dev server with live reload, the fake outside APIs and a new database with the invented seed, on free ports. The seed runs before any server starts.
- When all servers answer, it exits 0 and prints `app URL: <url>`, `login: <name>`, `password: <password>`, and one `PID: <pid>` line for each server. The login is the invented test owner of the repo. A `kill` of a printed PID stops that server and its child processes.
- When a part fails, it exits 1, prints an error that names the failed part (for example `seed failed: <cause>`), and leaves no server on.
- Each server stops by itself after a maximum of 4 hours. The variable `OWNER_CHECK_MAX_LIFE` (a `timeout` duration, for example `5s`) sets a shorter limit for a test.
- It works in a git worktree.

## Steps

1. Run the command in the backticks, with `<folder>` replaced by a new empty folder `<scratchpad>/owner-check-NNN` (the scratchpad of this session). When that folder exists, add a suffix to its name. With no `Owner check:` line, or with an exit code that is not 0, stop with a blocker by the Blockers rule of `~/.claude/workflow.md`. The owner check stays a requirement of the ticket.
2. Open the app URL for the owner by the rule for local pages in the user instructions: use its open command with the app URL as it is, also when the rule shows a file path. With no such rule, the message of the next item gives the URL.
3. Write a list of 3 to 7 things to look at, from the acceptance criteria of the ticket. Each item is one screen path and one state, for example "`/games/12`: a Game with no cover". Give the URL, and the login and the password from the output of the command. Then end the turn. The owner answers in plain chat with "ok" or with findings: use no `AskUserQuestion` dialog for this step.
4. Sort each owner finding. Each one gets a fix or a new-issue question:
   - It breaks a criterion of this issue: fix it, or follow the Blockers rule.
   - Its fix is small (the size test of line 2 of the out-of-scope list in step 4.5): fix it in this ticket. Item 6 sets its review.
   - Each other finding, and a fix that grows too large: a new-issue question, as in step 4.7.
5. After a fix, ask the owner to look again in the open tab, and end the turn. Repeat items 4 and 5 until the owner writes "ok".
6. When this step changed code, follow `~/.claude/skills/implement/second-review.md` for those fixes. Run the device check again for the criteria that the fixes touch, as in step 4.6. Then run the full test run of step 4.8. When a fix of that review changes what the owner sees, the owner looks again.
7. Stop each server with `kill <PID>`, one for each `PID:` line. Do this before the close (step 5 of `SKILL.md`), and before each message that stops the session early (a blocker, an escalation). A command that failed left no server on.

At the close, the `## Answer` gets one line for the owner check, for example "Owner check: ok after 2 owner findings (1 fixed: the cover size; 1 new issue: `#231`)". With no finding: "Owner check: ok, no owner findings".
