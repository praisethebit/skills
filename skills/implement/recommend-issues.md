# Recommended issues of step 4.7

Follow these parts in order:

1. Match each recommended follow-up as the Match step of `add-issue` says, with the issue number of this session in the exclude list. Write no file and claim no number in this part. A finding on the issue of this session is no match: it stays in the sort of step 4.5.
2. Group the findings with no match. Two or more findings in one seam (the same test as the Match step) become one recommended issue.
3. Ask one `AskUserQuestion` call for each 4 questions, with one question for each matched finding and for each recommended issue or group. A matched finding has one option "Add to issue NNN" for each of its 2 best candidates (with the issue title and a one-line reason), "New issue" and "No issue". A finding or group with no match has the options "New issue" and "No issue". This question takes the place of the question of the Match step.
4. On "Add to issue NNN", call `add-issue` with `append to NNN` and the finding in full: the file, the line and the failure case. On "New issue", call `add-issue` with all findings of the group in full (a matched finding goes in the no-match group of its seam, or alone). Put the issue of this session and each candidate that the question showed in the exclude list, so the Match step finds no match and `add-issue` asks no second question. Say that a review finding is the source. On "No issue", drop the finding and write the new count of dropped findings in one line after this question.
5. Collect each `edited:` line that `add-issue` prints. Pass these `<work folder>/...` paths, with the new issue files, to the `commit-push` call of step 5.
