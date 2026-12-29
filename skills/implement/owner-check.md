# Owner check

The owner uses the changed app, or plays the changed game, on the local machine before the ticket closes. `NNN` is the issue number.

## Start command

The repo `AGENTS.md` names the start command in one line that starts with `Owner check:`, for example ``Owner check: `scripts/owner-check.sh <folder>`.`` The line of a game can have a second placeholder, for example ``Owner check: `python scripts/game.py open <folder> <place>`.`` `<place>` is the scene, level or start point that shows the change. The engine document of the repo names the places.

The output of the command shows its kind: an `app URL:` line is a web app, and a `game:` line is a game.

### Web app

The contract of the command. Each repo command meets it:

- It takes one folder outside the repo, and makes the folder when it does not exist.
- It starts the dev server with live reload, the fake outside APIs and a new database with the invented seed, on free ports. The seed runs before any server starts.
- When all servers answer, it exits 0 and prints `app URL: <url>`, `login: <name>`, `password: <password>`, and one `PID: <pid>` line for each server. The login is the invented test owner of the repo. A `kill` of a printed PID stops that server and its child processes.
- When a part fails, it exits 1, prints an error that names the failed part (for example `seed failed: <cause>`), and leaves no server on.
- Each server stops by itself after a maximum of 4 hours. The variable `OWNER_CHECK_MAX_LIFE` (a `timeout` duration, for example `5s`) sets a shorter limit for a test.
- It works in a git worktree.

### Game

The contract of the command. Each repo command meets it:

- It takes the folder and the place, makes the folder when it does not exist, and opens the game in a window at that place.
- When the window is open, it exits 0 and prints one `game: <title of the window>` line and one `stop: <command>` line. The stop command ends the game, and it exits 0 when the owner closed the game already.
- When a part fails, it exits with a code that is not 0, prints an error that names the failed part, and leaves no game open.
- The game ends by itself after a maximum of 4 hours. The variable `OWNER_CHECK_MAX_LIFE` (a `timeout` duration) sets a shorter limit for a test.
- It works in a git worktree.
- Saved games of the check go in the folder, not in the real save folder of the owner, when the engine permits it.

## Steps

For a game, `## Steps of a game` changes items 1, 2, 3, 5 and 7.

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

## Steps of a game

Items 4 and 6 of `## Steps` apply as written. "The owner sees" also covers what the owner hears and feels.

- **Item 1, start.** Also replace `<place>` with the place that shows the change.
- **Item 2, open.** The command opens the window. There is no URL and no login.
- **Item 3, list.** Write a list of 3 to 5 things to try, from the acceptance criteria of the ticket. Each item is one action of the player and one question about the feel, the look or the sound, for example "Shoot while you turn. Does the ship feel too slow?". Name the title of the window, so the owner finds the game, and give the controls that the owner needs. Then end the turn, and wait for the answer as in item 3.
- **Places.** All items of one message work from one place. Give an item that needs a different place in a second message: after the owner answers the first one, run the `stop:` command, then start the game at that place. The first message says that more places follow. The check ends only after an "ok" for each place.
- **Closed game.** The message says that the owner can ask for the game again when the window is gone. Then run the `stop:` command and start it at the same place and folder.
- **Item 5, after a fix.** Run the `stop:` command, start the game again with the same folder (the saved games stay) at the place that shows the fix, and ask the owner to look again. Then end the turn. A new look of item 6 uses the same restart.
- **Item 7, end.** Run the `stop:` command of the last start. Do this before the close, and before each message that stops the session early. A command that failed left no game open.

## Answer line

At the close, the `## Answer` gets one line for the owner check, for example "Owner check: ok after 2 owner findings (1 fixed: the cover size; 1 new issue: `#231`)". With no finding: "Owner check: ok, no owner findings".
