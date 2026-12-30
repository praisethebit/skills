#!/usr/bin/env bash
# PreToolUse (Bash): block a file write in Bash to a repo file. The agent uses the Edit or Write tool.
# why: the harness file-state check sees only Edit and Write
# why: the auto-mode prompt of the harness allows sed and heredoc writes, so the CLAUDE.md rule alone does not stop them
# why: the hook never stops a session on its own failure, so it exits 0
set -uo pipefail
command -v jq >/dev/null || exit 0
input=$(cat 2>/dev/null || true)
cmd=$(jq -r '.tool_input.command // empty' <<<"$input")
[[ -n $cmd ]] || exit 0
# why: a process start takes approximately 50 ms in Git Bash, so a command with no write form stops here
[[ $cmd =~ (\>|tee|sed|perl|write|Write|open\() ]] || exit 0
deny() {
  echo "Change a repo file with the Edit or Write tool, not with $1 in Bash. Why: the harness file-state check sees only Edit and Write. A write to a literal path under /tmp or /dev/shm passes." >&2
  exit 2
}
# why: a heredoc body and a quoted string are text, not a program, so a commit message or a Markdown quote passes the sed and redirect checks
# why: a quoted string right after `>` or `cd` stays, because it is a redirect target or the folder of a relative target
# why: the Python check reads the full command, because a Python program is a heredoc body
txt=$(awk '
  end != "" { if ($0 ~ "^[[:space:]]*" end "$") end = ""; next }
  match($0, /<<-?[[:space:]]*["\x27]?[A-Za-z_][A-Za-z_0-9]*/) {
    w = substr($0, RSTART, RLENGTH); gsub(/<<-?[[:space:]]*["\x27]?/, "", w); end = w
  }
  { print }' <<<"$cmd" | perl -0pe "s/((?:> ?|tee |cd )(?:'[^']*'|\"(?:[^\"\\\\]|\\\\.)*\"))|('[^']*'|\"(?:[^\"\\\\]|\\\\.)*\")/defined \$1 ? \$1 : q('')/ge")
# why: Windows paths come in 4 forms (/mnt/c, /c, C:/, C:\), so one regex matches them all.
# why: the drive letter and AppData\Local\Temp can have any case, so the match runs on the lower-case path.
# why: a Python string holds a backslash as \\, so one or more separators match
wintmp_re='^((/mnt)?/[a-z]|[a-z]:)[/\\]+users[/\\]+[^/\\ ]+[/\\]+appdata[/\\]+local[/\\]+temp([/\\]|$)'
is_win_tmp() { local l=${1,,}; [[ $l =~ $wintmp_re ]]; }
# why: Git Bash on Windows sets TEMP and TMP to the temp folder of the user.
tmpvars=$'TEMP\nTMP'
# Return 0 when the folder or value $1 is a temp path or starts with a temp variable.
is_tmp_dir() {
  local d=${1//[\"\']/} v
  d=${d%"${d##*[![:space:]]}"}
  # why: a session sets a folder with $(cygpath -u <temp path>) or $(dirname $S)
  [[ $d =~ ^\$\((cygpath|dirname)\ +(-[a-z]+\ +)?([^\)]*)\) ]] && d=${BASH_REMATCH[3]}
  [[ $d =~ ^(/tmp/|/dev/shm/|\$TMPDIR|\$\{TMPDIR|\$\(mktemp) ]] && return 0
  is_win_tmp "$d" && return 0
  for v in $tmpvars; do [[ $d == "\$$v" || $d == "\$$v/"* || $d == "\${$v}"* ]] && return 0; done
  return 1
}
# why: a session sets S=<scratchpad> and then T=$S/x, so the assignments are read in order.
while IFS= read -r a; do
  is_tmp_dir "${a#*=}" && tmpvars+=$'\n'${a%%=*}
done < <(grep -oE '(^|[;&|[:space:]])[A-Za-z_][A-Za-z_0-9]*=("[^"]*"|'"'[^']*'"'|\$\([^)]*\)[^[:space:];&|]*|[^[:space:];&|]+)' <<<"$cmd" | sed -E 's/^[;&|[:space:]]+//')
# why: a relative write is a temp write only when the last cd before it goes to a temp folder, so the text has one part for each of the 2 cases.
txt_repo='' txt_tmp='' tmpcwd=0 sub=0 pytmp=1 inline=0
run_re='(^|[[:space:]/])(python3?|node)[[:space:]]'
inline_re="$run_re"'(.*<<|(.*[[:space:]])?-[ce][[:space:]])'
while IFS= read -r seg; do
  if [[ $seg =~ ^[[:space:]]*(\(?)[[:space:]]*cd[[:space:]]+(.*)$ ]]; then
    [[ -n ${BASH_REMATCH[1]} ]] && sub=1
    is_tmp_dir "${BASH_REMATCH[2]}" && tmpcwd=1 || tmpcwd=0
  fi
  if ((tmpcwd)); then txt_tmp+=$seg$'\n'; else txt_repo+=$seg$'\n'; fi
  # why: a script file that runs after a program in the command text (a heredoc, -c or -e) does not hold the write that the Python check looks for
  if [[ $seg =~ $inline_re ]]; then
    inline=1
    ((tmpcwd)) || pytmp=0
  elif [[ $seg =~ $run_re ]] && ((!inline && !tmpcwd)); then
    pytmp=0
  fi
  # why: the cd of a subshell ends at its closing parenthesis
  [[ $sub == 1 && $seg == *')'* ]] && { sub=0; tmpcwd=0; }
done < <(perl -pe 's/&&|\|\||;|(?<=\s)&(?=\s|$)/\n/g' <<<"$txt")
# Return 0 when the write target $1 is a temp path: /tmp, /dev, TMPDIR, Windows Temp, a temp variable, or a relative path when $intmp is 1.
is_tmp() {
  local t=${1//[\"\']/} v
  [[ $t == /tmp/* || $t == /dev/* || $t == '$TMPDIR'* || $t == '${TMPDIR'* ]] && return 0
  is_win_tmp "$t" && return 0
  for v in $tmpvars; do [[ $t == "\$$v/"* || $t == "\${$v}/"* ]] && return 0; done
  [[ $intmp == 1 && $t != /* && $t != '~'* && $t != '$'* && ! $t =~ ^[A-Za-z]:[/\\] ]] && return 0
  return 1
}
sfx='md|sh|json|jsonc|py|ts|tsx|js|go|kt|kts|yml|yaml|toml|txt|base|ps1|conf'
# Check the sed, perl, redirect and tee writes of the text $1. $2 is 1 when its commands run in a temp folder.
check_writes() {
  local txt=$1 intmp=$2 seg w prog files k x t
  # why: the first word that is not an option is the sed or perl program, unless an -e or -f option gives it.
  while IFS= read -r seg; do
    read -ra w <<<"$seg"
    prog=1 files=0
    for ((k = 1; k < ${#w[@]}; k++)); do
      x=${w[k]}
      case $x in
        -e | -f | --expression | --file) prog=0; ((k++)); continue ;;
        *'>'* | *'<'*) break ;;
        -*) continue ;;
      esac
      if ((prog)); then prog=0; continue; fi
      files=1
      is_tmp "$x" || deny '`sed -i` or `perl -i`'
    done
    ((files)) || deny '`sed -i` or `perl -i`'
  done < <(grep -oE '(^|[;&|(]|\s)(sed|perl)\s+(-[a-zA-Z]*i|--in-place)[^;&|)]*' <<<"$txt" | sed -E 's/^[;&|([:space:]]+//')
  # why: a redirect or a tee to a file with a source or doc suffix is a repo write, unless the path is a temp path.
  while IFS= read -r t; do
    is_tmp "$t" && continue
    [[ ${t//[\"\']/} =~ \.($sfx)$ ]] && deny 'a shell redirect or `tee`'
  done < <(
    grep -oE '(^|[^0-9&>])>>?\s*("[^"]*"|'"'[^']*'"'|[^[:space:];&|<>()]+)' <<<"$txt" | sed -E 's/^[^>]*>>?\s*//'
    grep -oE '(^|[[:space:]|])tee(\s+-a)?\s+("[^"]*"|'"'[^']*'"'|[^[:space:];&|<>()]+)' <<<"$txt" | sed -E 's/^.*tee(\s+-a)?\s+//'
  )
}
check_writes "$txt_repo" 0
[[ -z $txt_tmp ]] || check_writes "$txt_tmp" 1
intmp=$pytmp
# why: a Python or Node write names its path in a literal or in a variable, so the hook tests the literal or the last string set to the variable.
if grep -qE "open\([^)]*,\s*['\"][wa]|\.write_text\(|(write|append)FileSync\(" <<<"$cmd"; then
  while IFS= read -r a; do
    a=$(sed -E 's/^\s+|\s+$//g' <<<"$a")
    if [[ $a =~ ^[rR]?[\"\'](.*)[\"\']$ ]]; then
      val=${BASH_REMATCH[1]}
    elif [[ $a =~ ^[A-Za-z_][A-Za-z_0-9]*$ ]]; then
      val=$(grep -oE "(^|[^A-Za-z_0-9.])$a\s*=\s*[\"'][^\"']+[\"']" <<<"$cmd" | tail -1 | sed -E "s/^.*=\s*[\"']//; s/[\"']$//")
    else
      val=''
    fi
    if [[ -n $val ]]; then
      is_tmp "$val" || deny 'a Python or Node write'
    elif [[ $pytmp == 0 ]] && ! grep -q '/tmp/' <<<"$cmd"; then
      deny 'a Python or Node write'
    fi
  done < <(
    grep -oE "open\(\s*[^,)]+\s*,\s*['\"][wa]" <<<"$cmd" | sed -E "s/^open\(//; s/,\s*['\"][wa]$//"
    grep -oE "(write|append)FileSync\(\s*[^,)]+" <<<"$cmd" | sed -E 's/^(write|append)FileSync\(//'
    grep -oE "Path\(\s*[^)]+\)\.write_text\(" <<<"$cmd" | sed -E 's/^Path\(//; s/\)\.write_text\($//'
    grep -qE '\.write_text\(' <<<"$cmd" && ! grep -qE 'Path\([^)]+\)\.write_text\(' <<<"$cmd" && echo '?'
  )
fi
exit 0
