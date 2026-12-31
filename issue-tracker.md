# Issue tracker: Local Markdown

This is the shared tracker doc for all repos. Each repo's `AGENTS.md` points to `~/.claude/issue-tracker.md`. Read `~/.claude/local/issue-tracker.md` when it exists, and follow its steps.

Issues and specs live as markdown files in the work folder.

## Where the files are

- The work folder holds the issues, specs, research and audit logs of a repo. The first line ``Work folder: `<name>`.`` in the `AGENTS.md` of the repo names it. `~/.claude/bin/work-folder` prints the name. With no such line, the work folder is `planning`. The issue folder is `<work folder>/issues/`.
- A work folder can be a symlink into another git repo (the issue repo). Then the issue files are in the issue repo, not in the code repo. `ship` commits both repos in one call. In the issue repo, it commits only the `<work folder>/...` paths that you pass. Use `ship --issues` with the `<work folder>/...` paths for a change with no code paths.

## Conventions

- Open issues live in `<work folder>/issues/NNN-<slug>.md`. Closed ones (`resolved`/`wontfix`) move to `<work folder>/issues/done/`.
- `NNN` is a zero-padded number for this repo. A new issue takes the highest number across both folders + 1. Numbers are never reused. Refer to an issue as `#007`. Refer to an issue in another repo as `other-repo#160`.
- A file uses YAML frontmatter at the top of the file. Then comes `# <title>`.
- Write a frontmatter value with quotes only where YAML needs them: `status: open`, `blocked_by: 018, 019`, `was: other-repo#123`, but `blocked_by: "019"`. Then a change of one value changes one line.
- Keys (frontmatter keys are lowercase, and a space becomes `_`): `project` and `status` (`open`, `resolved` or `wontfix`) always. Optional: `category` (`bug|enhancement`), `model` (`opus|sonnet`), `effort` (`low|medium|high`), `blocked_by` (`018, 019`; quote a lone number, such as `"026"`, because YAML reads `026` as the number 26), `stage` (the planning stage: `idea`, `backlog`, `spec`, `next` or `done`), `feature` (the name of the feature; set it only when 2 or more open issues share it), `created` (`YYYY-MM-DDTHH:MM:SS` in local time, set by `ship` on the first commit of the file; do not write it by hand), `closed` (`YYYY-MM-DDTHH:MM:SS` in local time, set by `close-issue`), `spec` (`<work folder>/specs/<slug>.md`), `behavior_spec` (one or more files in `docs/spec/`, for example `docs/spec/sync.md` or `docs/spec/sync.md, docs/spec/login.md` (a comma list, like `blocked_by`), or `none`; see `## Behavior spec`), `seam` (a comma list of repo-relative paths, or `none`; see `## Seam`), `was` (`other-repo#NNN`, the old number of a moved issue), `host` (the one host that the work changes, for example `host: docker01`; only a repo that has hosts uses it), `owner_check` (`yes`; a missing key means no; see `## Owner check`), `review` (`none`; a missing key means that the card gets the code review; see `## Review key`), `subproject` (the sub-project that the card serves, or `global`; only a repo with sub-projects uses it; see `## Sub-project`). An old file keeps `YYYY-MM-DD` in `created` or `closed`. Every reader must accept both forms.
- `model` is the recommended model for the session that implements the issue. Set it when you create the issue. `opus`: a study, an idea, a decision, or a root-cause search. Also use `opus` when the cause is not known. Also use `opus` when the proof is an app device proof. `sonnet`: a clear ticket with acceptance criteria, when the ticket has no other `opus` reason. This covers a local proof and each proof that is not local, except an app device proof. A local proof is a unit test, a local script, a browser test on a local build, a lint or hook check, or a read of changed text (a docs-only change).

  A proof is not local in each of these cases. Each case gives `sonnet`, except an app device proof, which gives `opus`:

  - A server host or a VM.
  - An app device proof: the app that the repo builds runs on an emulator or a real device. This case gives `opus`.
  - A home device proof: a home device, such as a phone, a sensor or a button, shows a result, and the repo builds no code for the device.
  - A read from a hosted API, such as a GitHub API call.
  - A scripted DNS check, or a check of a live route.
  - A proof that waits for a later outside event.
  - A load test on a real host.

  Also use `opus` for a root-cause search of a network or timing failure.

  Also use `opus` for a migration (data, schema or config format) and for a performance optimization, also with a clear spec and a local proof. Why: a clear spec is not sufficient for these.

  `haiku` is not a value for an implement session. Why: an `/implement` session is a long loop, and Haiku is weak in long loops. When you are not sure, use the stronger model. A major refactor is split by `/to-tickets`, so the rule has no `fable` value.

- A ticket (an issue with acceptance criteria) has two more parts:
  - `## Out of scope` comes after `## Acceptance criteria`. It lists the adjacent work that the ticket does not ask for. "None." is valid. Why: a cheap model tends to do adjacent work, and the review must not report an item that the user declined.
  - Each acceptance criterion ends with its proof in parentheses, for example `(proof: unit test)`. Why: the planner needs the proof to set `model`, so the implementer does not choose it.
  - Proof types, local: `unit test`, `local script`, `browser test on a local build`, `lint or hook check`, `dry run or validate step`, `read of the changed text`. Not local, and the issue gets `sonnet`: `server host or VM`, `home device` (a home device, such as a phone, a sensor or a button, shows a result, and the repo builds no code for the device), `hosted API read`, `DNS or live route check`, `later outside event`, `load test on a real host`. Not local, and the issue gets `opus`: `app on emulator or device` (the app that the repo builds runs on an emulator or a real device). The old name `emulator or device` gives `opus`.
  - An idea card has neither part.

- `effort` is the recommended effort for the session. Each writer of `model` also writes `effort` in each new issue, so a session does not depend on the saved default effort. The mapping:

  | Case | `model` | `effort` |
  |---|---|---|
  | Small change, no decisions, local proof | `sonnet` | `low` |
  | Clear ticket, local proof | `sonnet` | `medium` |
  | Migration (data, schema or config format) or performance optimization | `opus` | `medium` |
  | Proof is not local, and not an app device proof | `sonnet` | `medium` |
  | App device proof | `opus` | `medium` |
  | Study, idea, decision, root-cause search, cause not known | `opus` | `high` |

  When 2 rows match, use the row with the higher `effort`. When rows with the same `effort` give different models, use `opus`. A not-local proof gives `sonnet` only when the ticket has no other `opus` reason: a root-cause search, a migration, a performance optimization, a study or a decision. A ticket with the old proof name `emulator or device` gets the row "App device proof".

- Escalation: `/implement` stops when one criterion still fails its check after 2 fixes. It recommends the next step of this order: a test of the assumption that the 2 failed fixes share (one observation; a false assumption gives one more fix), then more effort (`low` → `medium` → `high`), then `sonnet high` → `opus medium` → `opus high`. After `opus high`, the issue goes back to an Opus planning session. The session writes the new `model` and `effort` in the issue file before it stops.
- Each stage names the next action of an issue. Next means "ready", not "few". An issue can skip a stage.

  | `stage` | Meaning | Next action |
  |---|---|---|
  | `idea` | The user is not sure that they want it | The user decides |
  | `backlog` | The user wants it, and nobody discussed it yet | `/grill-with-docs` |
  | `spec` | Clear, and too big for one ticket | `/to-tickets` |
  | `next` | Clear and ready | `/implement NNN` |
  | `done` | Closed | None |

- Who changes `stage`:
  - `add-issue` writes the first stage of an issue, by the stage rule in step 4 of the skill: `next` for an issue with no open question that fits one ticket, `spec` for an issue with no open question that is too big for one ticket, and `backlog` for each other issue. "add idea: X" writes `idea`.
  - `add-issue` moves an open issue to `backlog` when an added finding breaks its ticket size (more than 10 criteria, or a file outside its seam).
  - The end of `/grill-with-docs` writes `next` or `spec`, after the user confirms the shared understanding.
  - `/to-tickets` writes `next` on each ticket, and closes the source issue with an `## Answer` that lists the new tickets.
  - `close-issue` writes `done`.
  - The user changes any other stage by hand. An agent changes `stage` in no other case, unless the user tells it to. Do not set `done` by hand: only `close-issue` closes an issue.
- Example of the frontmatter:

  ```
  ---
  project: example
  status: open
  model: sonnet
  effort: medium
  stage: backlog
  ---
  # Title
  ```

- Specs live at `<work folder>/specs/<slug>.md`.
- Comments go at the bottom of the file under a `## Comments` heading.
- To close an issue as `resolved`: append an `## Answer` section that says what changed. An issue that `/implement` closes also has a `### Rulings` list in the Answer (one line for each ruling: what, why, cost if wrong; or "None."), then run `~/.claude/bin/close-issue NNN` in the repo. The command is in `~/.claude/bin/`, the same as `ship`. It reads both formats. It sets the status to `resolved`, `stage` to `done` and `closed` to the date and the time (`YYYY-MM-DDTHH:MM:SS`). It ticks every `- [ ]` above `## Answer`, and moves the file into `<work folder>/issues/done/`. It removes the closed number from `blocked_by` in the other open issues. It does not commit. For `wontfix`, write the `## Answer` with the reason, then run `~/.claude/bin/close-issue --wontfix NNN`.
- An issue is only `resolved` when its lasting facts are in the README, the config, the behavior spec (a behavior fact) or a `why:` comment (only for a fact about an external tool that the code cannot show, or about our own design that no test name or doc can hold). The Answer names each place as a code-format path, for example `docs/recovery.md`. A rebuild never reads `done/`.
- In an issue file, write a repo file or a different issue in code format, not as a Markdown link. Why: a relative link breaks when `close-issue` moves the file to `done/`, or when a parallel session renames the target.

## Behavior spec

A ticket that changes what a product does also changes the behavior spec of that product, in the same commit.

- **Which repos.** The rule is on in a repo when its `AGENTS.md` has the line ``Behavior spec: `docs/spec/`.`` In a repo with no such line, nothing changes.
- **File.** One file for each capability: `docs/spec/<capability>.md`. The name of a capability is a durable behavior of the product (for example `sync`), not the work of one ticket. A new file starts with a title line (`# <Capability>`) and one sentence that says what the capability covers. Then the entries follow, with one empty line between 2 entries. The implementer creates the folder and the file when they do not exist.
- **Entry.** One plain sentence in the form "When (condition), the app (result).", then one line that starts with `Why:` and gives the reason. The result is the effect that the user or an outside system sees. An outside system is a system that the product talks to, for example the Server, Android or a different app. A mechanism is a step that the app takes only to get the result, also when an outside system can see the step (for example "with no logoff"). A mechanism goes in the `Why:` line, not in the sentence. When the text before the `Why:` line has 2 sentences, it becomes 2 entries. A `Why:` line can name an ADR. It names no issue number, because the issues can be private. A changed behavior replaces its entry, and a removed behavior removes its entry. Git keeps the history.
- **Content.** Behavior only. The test: if the implementation can change with no change that the user or an outside system can see, the fact does not go in the behavior spec.
- **Behavior criterion.** An acceptance criterion in the sentence form of an entry. The planner uses this form for each criterion that states what the product does, and for no other criterion. One behavior criterion can have 2 entries.
- **One home for each fact.** Behavior spec: a behavior and its reason. ADR: a structural decision that is hard to reverse. README: setup and use. `GLOSSARY.md`: a term.
- **Key `behavior_spec`.** `/to-tickets` and the end step of `/grill-with-docs` write the key in a repo where the rule is on: the files in `docs/spec/`, or `none` for a ticket with no behavior change. `add-issue` writes the key only when it writes a behavior criterion. With no behavior criterion, it writes no key, and a later grill adds it.
- **Implementer.** Step 2 of `/implement` writes one or 2 entries for each behavior criterion, in the file of its capability among the files that the key names. The `## Answer` names the spec file as the place of each behavior fact.
- **Old tickets.** A ticket with no `behavior_spec` key, or with `none`, gets no spec edit.

## Owner check

A ticket with `owner_check: yes` does not close before the owner uses the changed app, or plays the changed game, on the local machine. Step 4.10 of `/implement` runs the check.

- **Writers.** `add-issue`, `/to-tickets` and the end step of `/grill-with-docs` write `owner_check: yes` by these rules on a ticket that they make, or turn into `stage: next`. Each other ticket gets no key.
  - In a repo with a `GDD.md` (a game): the key is for a ticket whose criteria change the feel, the look or the sound of the game, and for no other ticket. A changed menu or text of the game counts as the look.
  - In each other repo: the key is for a ticket whose criteria change a screen, a text or a control that the owner sees.
- **No key.** A Finish ticket (its title starts with "Finish") gets no key. `add-issue` writes no key when it appends a finding to an open ticket.

## Review key

A card with `review: none` runs with `/implement`, closes and ships with no code review. It is for work with no code, for example a video, an upload or research. `none` is the only value.

- **Switch for a repo.** The skills write the key only in a repo whose `AGENTS.md` has the line ``Cards without code: `review: none`.``. In a repo with no such line, the skills write no key. `/implement` obeys a key that the user wrote by hand in each repo.
- **Folders that never count.** The switch line can name folders after the key: ``Cards without code: `review: none`. Not code: `videos/`.`` A file in such a folder is not code.
- **What counts as code.** A program, a script, config (also `.gitignore`, `.gitattributes` and a settings file), a skill file (each file in a skill folder) and a rule file (`AGENTS.md`, `CLAUDE.md`). Each other file that is not a program (text, JSON, CSV, HTML, SVG) is not code, also when an agent wrote it.
- **Writers.** `add-issue`, `/to-tickets` and the end step of `/grill-with-docs` write `review: none` on a card whose work changes no file that counts as code. When the writer is not sure, it writes no key.
- **Changed card.** When `add-issue` or `/grill-with-docs` adds work to a card with the key, and that work changes code, it removes the key.
- **Effect.** Step 4 of `/implement` skips the review. When a changed path counts as code, the full review runs.

## Sub-project

A sub-project is one of the independent products that a project holds. The key `subproject` of a card names it.

- **Switch.** The rule is on in a repo when its `AGENTS.md` has a line in this form: ``Sub-projects: `mug-stand`, `desk-clip`.`` In a repo with no such line, the skills write no key.
- **Value.** One name from that line, or `global` for a card that serves 2 or more sub-projects, for example a better workflow. When neither value fits (for example an idea for a product that the line does not name), write no key and ask no question.
- **Source of the value.** Take the value from the files that the work changes, or from the words of the user. Ask the user only when these 2 sources do not make the value clear. When a line in the `AGENTS.md` of the repo tells the skill to ask no question, write no key and add the question to `## Open questions` of the card. The stage rule then gives `backlog`.
- **Title.** The title does not name the sub-project, because a tag on the card shows it. The titles of old cards stay as they are.
- **`feature`.** The key `feature` keeps its own meaning (the name of a feature) and its own rule.
- **Writers.** `add-issue` (also for an idea card), `/to-tickets` and the end step of `/grill-with-docs` write the key on each card that they write.
- **Existing card.** The end step of `/grill-with-docs` adds the key to a card that has none, for a result of `next` and of `spec`. A key that is there stays, unless the decisions change the sub-project. When `add-issue` appends a finding for a different sub-project to an open card, the value becomes `global`. Each other append leaves the key as it is, also on a card with no key.

## Seam

The **Seam** of a ticket is the code folders or files that the ticket changes. The key `seam` holds it.

- **Value.** A comma list of repo-relative paths, in the same form as `behavior_spec`. Example: `seam: src/sync/, docs/setup.md`.
- **Rules.**
  - A maximum of 5 paths. When the ticket changes more files, name the folders that hold them.
  - A folder path ends with `/`. Use a folder when the ticket changes 2 or more files in it. Otherwise name the file.
  - Never the repo root.
  - `none` for a ticket that changes no file of the repo, for example a ticket that changes only a host, or only issue files in the work folder.
- **Writers.** `add-issue`, `/to-tickets` and the end step of `/grill-with-docs` write the key for each issue that they write at `stage: next`. An idea card, and an issue at `backlog` or `spec`, need no key, and the writers write none there.
- **Old tickets.** A ticket with no `seam` key stays valid.

Open work: `ls <work folder>/issues`.

## When a skill says "publish to the issue tracker"

Create a new file `<work folder>/issues/NNN-<slug>.md` with the next free number.

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. Match the number (`#007`, `007`) against the `NNN-` prefix in `<work folder>/issues/` or `<work folder>/issues/done/`.
