"""Facts about a text before and after a rewrite. It reports and judges nothing.

Usage:
  python check.py BEFORE AFTER           what changed, was lost or is new
  python check.py BEFORE AFTER --all     the same, with every changed sentence
  python check.py --facts FILE           sentence length and repeated openings

Files are Markdown or plain text in UTF-8. Exit code 0 means the report ran,
whatever it found. Exit code 2 means a file could not be read.
"""

import argparse
import codecs
import difflib
import re
import statistics
import sys
import unicodedata
from collections import Counter

MAX_CHANGE_LINES = 80
MAX_PER_SIDE = 8

APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})

STOPWORDS = frozenset("""
a about above across actually add after again against ago all almost along also
although always am among an and another answer any anybody anyone anything anyway
are around as ask at away back bad be because been before behind being below
beneath beside besides best better between beyond big both but by ca came can
check choose click close come copy could dear delete did do does done down
download during each early either else enough enter even ever every everybody
everyone everything except far few find finally fine first for found from
further gave get give go going gone good got great had half hard has have he
hello her here hers hey hi high him his how however i if important in indeed
inside install instead into is it its just keep kept knew know last late later
least less let like list little long look looked low made make many may maybe me
meanwhile might mine more moreover most move much must my near nearly need
never new next no nobody none nope nor not note nothing now of off oh ok okay
old on once one only onto open or other others otherwise our ours out over own
past per perhaps please press print probably put quite rather read really right
run said same save saw say second see seem seemed set shall she short should
show simply since small so some somebody someone something sometimes soon
sorry start still stop such sure take tell than thank thanks that the their
theirs them then there therefore these they thing think third this those though
thought through throughout thus till tip to today told tomorrow tonight too
took toward towards try two type under underneath unless until up upon us use
used usually very via want warning was we welcome well went were what whatever
when whenever where whether which while who whoever whole whom whose why will
with within without wo won would write wrong yeah yes yesterday yet you your
yours additionally basically certainly clearly currently essentially eventually
exactly generally initially mostly nevertheless nonetheless originally overall
people recently similarly likewise specifically suddenly surprisingly
ultimately unfortunately fortunately consequently
""".split())

ABBREVIATIONS = frozenset("""
mr mrs ms dr prof sr jr st mt vs etc e.g i.e cf no fig vol pp approx dept
jan feb mar apr jun jul aug sep sept oct nov dec inc ltd co gen col lt sgt
capt rev hon gov sen rep a.m p.m u.s u.k
""".split())

UNITS = frozenset("""
second minute hour day week month year decade century millisecond
millimetre centimetre metre kilometre inch foot yard mile acre hectare gram
kilogram pound ounce ton tonne litre gallon degree dollar euro cent penny pence
franc yen real reais byte kilobyte megabyte gigabyte terabyte kb mb gb tb mph
kmh hz khz mhz ghz px pt am pm
""".split())
# why: two spellings of one unit are not a change.
UNIT_ALIASES = {
    "millimeter": "millimetre", "centimeter": "centimetre", "meter": "metre",
    "kilometer": "kilometre", "liter": "litre", "feet": "foot", "ft": "foot",
    "mm": "millimetre", "cm": "centimetre", "km": "kilometre", "mi": "mile",
    "kg": "kilogram", "lb": "pound", "lbs": "pound", "oz": "ounce", "ms": "millisecond",
    "sec": "second", "secs": "second", "min": "minute", "mins": "minute",
    "hr": "hour", "hrs": "hour",
}

WORD_ONES = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
WORD_TENS = {w: (i + 2) * 10 for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}
WORD_SCALES = {"thousand": 10**3, "million": 10**6, "billion": 10**9,
               "trillion": 10**12}
ORDINAL_ONES = {w: i for i, w in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth "
    "eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth "
    "eighteenth nineteenth".split(), start=1)}
ORDINAL_TENS = {w: (i + 2) * 10 for i, w in enumerate(
    "twentieth thirtieth fortieth fiftieth sixtieth seventieth eightieth "
    "ninetieth".split())}
ORDINAL_SCALES = {"hundredth": 100, "thousandth": 1000, "millionth": 10**6}
VAGUE_AMOUNTS = frozenset("dozens hundreds thousands millions billions".split())
WORD_DECADES = {w: (i + 2) * 10 for i, w in enumerate(
    "twenties thirties forties fifties sixties seventies eighties nineties".split())}
NUMBER_WORDS = frozenset(
    list(WORD_ONES) + list(WORD_TENS) + list(WORD_SCALES) + ["hundred", "dozen"]
    + list(ORDINAL_ONES) + list(ORDINAL_TENS) + list(ORDINAL_SCALES)
    + list(VAGUE_AMOUNTS) + list(WORD_DECADES))
# why: alone, these are mostly no count, so they can match a number but are never reported.
WEAK_NUMBER_WORDS = frozenset(["one", "first", "second"])

WORD_RE = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*")
# why: stories use a bare "~~~" or "---" as a scene break, so neither may start a hidden block.
FENCE_RE = re.compile(r"^[ \t]*(`{3,}(?=[^`\n]*$)|~{3,}(?=[ \t]*\w))[^\n]*\n(.*?)^[ \t]*\1[`~]*[ \t]*$",
                      re.M | re.S)
FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n([\w\-]+[ \t]*:.*?)\n---[ \t]*(?:\n|\Z)", re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
INLINE_CODE_RE = re.compile(r"(`+)(?!`)([^\n]+?)(?<!`)\1(?!`)")
MD_LINK_RE = re.compile(
    r"!?\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(\s*<?((?:[^()\s<>]|\([^()\s]*\))+)>?"
    r"(?:\s+[\"'][^\"']*[\"'])?\s*\)")
# why: the target must look like a link, or "[NARRATOR]: We begin." loses its whole line.
REF_LINK_RE = re.compile(
    r"^[ \t]{0,3}\[[^\]\n]+\]:[ \t]+<?((?:https?://|mailto:|#|\.{0,2}/)[^\s>]+"
    r"|[^\s>:]+\.(?:md|html?|png|jpe?g|gif|svg|pdf|txt))>?(?:[ \t]+[\"'(][^\n]*)?[ \t]*$", re.M)
URL_RE = re.compile(r"\b(?:(?:https?|ftp)://|www\.)[^\s<>\"'`\]\[]+"
                    r"|\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
FLAG_RE = re.compile(r"(?<![\w\-])--[A-Za-z][\w\-]*")
PATH_RE = re.compile(
    r"(?<![\w/\\.~])(?:~|\.{1,2}|[A-Za-z]:)?[/\\][\w.\-]+(?:[/\\][\w.\-]*)*"
    r"|(?<![\w/\\.\-])[\w\-]+(?:\.[\w\-]+)*\."
    r"(?:md|txt|py|js|ts|json|ya?ml|toml|ini|cfg|conf|log|csv|sh|ps1|exe|dll|html|css|sql|pdf)"
    r"(?![\w])")
HEADING_RE = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+(.*?)[ \t#]*$")
LIST_RE = re.compile(r"^[ \t]*(?:[-*+•]|\d{1,3}[.)])[ \t]+(?:\[[ xX]\][ \t]+)?")
RULE_RE = re.compile(r"^[ \t]*(?:[-*_=][ \t]*){3,}$")
SENTENCE_END_RE = re.compile(r"[.!?…]+[\"'”’»)\]*_]*(?=\s|$)")
NUMBER_RE = re.compile(
    r"(?<![^\W\d_])(?<!\d)(?<!\d[.,:])([$€£¥]\s?)?((?<![\w)])[-−])?"
    r"(\d{1,3}(?:,\d{3})+(?!\d)|\d+)((?:[.:]\d+)*)(st|nd|rd|th)?")
CUE_RE = re.compile(r"\[[^\[\]]*\]")


class Block:
    """One paragraph, heading, list item, table row, speaker name or [screen cue]."""

    def __init__(self, text, heading=False, spoken=True):
        self.text = text
        self.heading = heading
        self.spoken = spoken and not heading


class Doc:
    """A file split into the parts that are compared separately."""

    def __init__(self, raw):
        text = unicodedata.normalize("NFC", raw.replace("\r\n", "\n").replace("\r", "\n"))
        self.normalized = "\n".join(line.rstrip() for line in text.split("\n")).strip("\n")
        self.code_blocks = []
        front = FRONTMATTER_RE.match(text)
        if front:
            self.code_blocks.append(front.group(1).rstrip())
            text = text[front.end():]

        def take_fence(match):
            body = "\n".join(line.rstrip() for line in match.group(2).split("\n")).strip("\n")
            if body:
                self.code_blocks.append(body)
            return "\n\n"

        text = FENCE_RE.sub(take_fence, text)
        text = COMMENT_RE.sub(" ", text)
        self.inline_code = [m.group(2).strip() for m in INLINE_CODE_RE.finditer(text)]

        self.links = []
        text = REF_LINK_RE.sub(lambda m: self._keep_link(m.group(1)), text)
        text = MD_LINK_RE.sub(lambda m: self._keep_link(m.group(2), m.group(1)), text)
        text = URL_RE.sub(self._take_url, text)

        self.blocks = split_blocks(text)
        self.prose = "\n".join(block.text for block in self.blocks)
        self.words = WORD_RE.findall(self.prose)
        self.everything = "\n".join([self.prose] + self.inline_code + self.code_blocks + self.links)

        plain = INLINE_CODE_RE.sub(" ", "\n".join(block.text for block in split_blocks(text, keep_code=True)))
        self.code_words = [t.rstrip(".,") for t in FLAG_RE.findall(plain) + PATH_RE.findall(plain)]
        self.quotes = find_quotes([block.text for block in self.blocks])

    def _keep_link(self, target, label=""):
        self.links.append(target)
        return label

    def _take_url(self, match):
        url = match.group(0)
        while url and (url[-1] in ".,;:!?*_" or (url[-1] == ")" and url.count(")") > url.count("("))):
            url = url[:-1]
        self.links.append(url)
        return " " + match.group(0)[len(url):]

    def sentences(self, headings=True):
        found = []
        for block in self.blocks:
            if block.heading and not headings:
                continue
            found.extend(split_sentences(block.text))
        return found


def split_blocks(text, keep_code=False):
    """Join wrapped lines and drop Markdown marks. keep_code leaves backticks in."""
    blocks = []
    current = []

    def flush():
        if current:
            blocks.append(Block(clean_marks(" ".join(current), keep_code)))
            current.clear()

    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped or RULE_RE.match(stripped):
            flush()
            continue
        heading = HEADING_RE.match(line)
        if heading:
            flush()
            blocks.append(Block(clean_marks(heading.group(1), keep_code), heading=True))
        elif stripped.startswith("|"):
            flush()
            if not re.fullmatch(r"[|:\-\s]+", stripped):
                cells = [c.strip() for c in stripped.strip("|").split("|")]
                blocks.append(Block(clean_marks(" | ".join(cells), keep_code)))
        elif LIST_RE.match(line):
            flush()
            current.append(LIST_RE.sub("", line).strip())
        elif CUE_RE.fullmatch(stripped) or (
                len(stripped) <= 40 and stripped.isupper() and stripped[-1] not in ".!?…,"):
            # why: a screen cue or a speaker's name is not said aloud and is no part of the next line.
            flush()
            blocks.append(Block(clean_marks(stripped, keep_code), spoken=False))
        else:
            current.append(re.sub(r"^(?:>[ \t]*)+", "", stripped))
            if line.endswith("  ") or stripped.endswith("\\"):
                flush()
    flush()
    return [b for b in blocks if b.text]


def clean_marks(text, keep_code):
    """Remove emphasis marks, and backticks unless keep_code, from one block."""
    parts = []
    last = 0
    for match in INLINE_CODE_RE.finditer(text):
        parts.append(strip_emphasis(text[last:match.start()]))
        parts.append(match.group(0) if keep_code else match.group(2))
        last = match.end()
    parts.append(strip_emphasis(text[last:]))
    return re.sub(r"[ \t]+", " ", "".join(parts)).strip()


def strip_emphasis(text):
    text = re.sub(r"\*+(?=\S)|(?<=\S)\*+", "", text)
    text = re.sub(r"(?<![^\W_])_+(?=\S)|(?<=\S)_+(?![^\W_])", "", text)
    return text.rstrip("\\")


def split_sentences(text):
    """Split one block into sentences. Dialogue tags stay with their line."""
    sentences = []
    start = 0
    for match in SENTENCE_END_RE.finditer(text):
        rest = text[match.end():].lstrip()
        if rest:
            first = rest.lstrip("\"'“‘«([*_—–-")
            if first and first[0].islower():
                continue
        if match.group(0).startswith("."):
            before = text[start:match.start()].split()
            last = before[-1].lstrip("\"'“‘«([").casefold() if before else ""
            if last in ABBREVIATIONS and not (last == "no" and not rest[:1].isdigit()):
                continue
            if len(last) == 1 and last.isalpha() and last != "i":
                continue
        piece = text[start:match.end()].strip()
        if piece:
            sentences.append(piece)
        start = match.end()
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences


def find_quotes(paragraphs):
    """Return the text inside quote marks, paragraph by paragraph."""
    pattern = re.compile(
        r"“([^“”]+)(?:”|$)"
        r"|«([^«»]+)»"
        r"|(?<![^\s(\[—–-])\"(?=\S)([^\"]+?)(?:(?<=\S)\"|$)"
        r"|‘(?=\S)((?:[^‘’]|’(?=[^\W\d_]))+)’(?![^\W\d_])"
        r"|(?<![^\s(\[—–])'(?=[^\W\d_])(?!(?:em|til|cause|twas|tis)\b)"
        r"((?:[^'\n]|'(?=[^\W\d_]))+?)(?<=\S)'(?![^\W_])")
    quotes = []
    for paragraph in paragraphs:
        for match in pattern.finditer(paragraph):
            quote = next(group for group in match.groups() if group is not None).strip()
            if quote:
                quotes.append(quote)
    return quotes


def quote_key(quote):
    """Make two quotes equal when only their marks, spacing or last comma differ."""
    key = " ".join(quote.translate(APOSTROPHES).split()).rstrip(".,;:")
    return key[:1].casefold() + key[1:]


def numbers(doc):
    """Return a list of (value, unit, context, weak) for every number in the prose."""
    found = []
    for block in doc.blocks:
        text = block.text
        used = []
        for match in NUMBER_RE.finditer(text):
            currency, sign, whole, decimals, _ = match.groups()
            value = ("-" if sign else "") + whole.replace(",", "") + decimals
            end = match.end()
            scale = re.match(r"[ \-]?(thousand|million|billion|trillion)\b", text[end:], re.I)
            if scale:
                value = scaled(value, WORD_SCALES[scale.group(1).lower()])
                end += scale.end()
            unit = currency.strip() if currency else unit_after(text[end:])
            found.append((value, unit, context(text, match.start(), match.end()), False))
            used.append(range(match.start(), end))
        # why: the "million" in "1.5 million" is already counted.
        found.extend(word_numbers(text, used))
    return found


def scaled(value, factor):
    number = float(value) * factor
    return str(int(number)) if number.is_integer() else str(number)


def unit_after(rest):
    if re.match(r"[ \-]?(?:%|percent\b|per cent\b)", rest, re.I):
        return "%"
    match = re.match(r"[ \-]?([A-Za-z]+)", rest)
    if not match:
        return ""
    word = match.group(1).casefold()
    word = UNIT_ALIASES.get(word, word)
    if word in UNITS:
        return word
    if word.endswith("s"):
        single = UNIT_ALIASES.get(word[:-1], word[:-1])
        if single in UNITS:
            return single
    return ""


def context(text, start, end, size=4):
    """Return a few words on each side of text[start:end]."""
    before = text[:start].split()
    after = text[end:].split()
    left = " ".join(before[-size:]) + (" " if before and text[:start][-1:].isspace() else "")
    right = (" " if text[end:][:1].isspace() else "") + " ".join(after[:size])
    snippet = left + text[start:end] + right
    return ("…" if len(before) > size else "") + snippet + ("…" if len(after) > size else "")


def word_numbers(text, used=()):
    """Find numbers written as words, such as "two hundred and sixteen".

    used has the ranges of text that hold a number in digits.
    """
    tokens = [(m.group(0).casefold(), m.start(), m.end())
              for m in re.finditer(r"[^\W\d_]+", text)
              if not any(m.start() in span for span in used)]
    found = []
    i = 0
    while i < len(tokens):
        word = tokens[i][0]
        follows = tokens[i + 1][0] if i + 1 < len(tokens) else ""
        article = word in ("a", "an") and (follows in WORD_SCALES or follows in ("hundred", "dozen"))
        if word not in NUMBER_WORDS and not article:
            i += 1
            continue
        if word in VAGUE_AMOUNTS:
            found.append((word, "", context(text, tokens[i][1], tokens[i][2]), False))
            i += 1
            continue
        value, last = read_number(tokens, i, text)
        start, end = tokens[i][1], tokens[last][2]
        weak = i == last and word in WEAK_NUMBER_WORDS
        found.append((str(value), unit_after(text[end:]), context(text, start, end), weak))
        i = last + 1
    return found


def read_year(tokens, i, text):
    """Read a year said in two halves, such as "fifteen seventeen". Or return None."""
    def word(j):
        if j < len(tokens) and re.fullmatch(r"[ \-]+", text[tokens[j - 1][2]:tokens[j][1]]):
            return tokens[j][0]
        return ""

    first = tokens[i][0]
    century = WORD_ONES.get(first, WORD_TENS.get(first, 0))
    if not 10 <= century <= 20:
        return None
    second = word(i + 1)
    if second == "oh" and 0 < WORD_ONES.get(word(i + 2), 0) < 10:
        return century * 100 + WORD_ONES[word(i + 2)], i + 2
    if second in WORD_DECADES:
        return century * 100 + WORD_DECADES[second], i + 1
    if 10 <= WORD_ONES.get(second, 0):
        return century * 100 + WORD_ONES[second], i + 1
    if second in WORD_TENS:
        third = word(i + 2)
        if 0 < WORD_ONES.get(third, 0) < 10:
            return century * 100 + WORD_TENS[second] + WORD_ONES[third], i + 2
        if 0 < ORDINAL_ONES.get(third, 0) < 10:
            return None
        return century * 100 + WORD_TENS[second], i + 1
    return None


def read_number(tokens, i, text):
    """Read one number that starts at tokens[i]. Return (value, last index)."""
    year = read_year(tokens, i, text)
    if year:
        return year
    if tokens[i][0] in WORD_DECADES:
        return WORD_DECADES[tokens[i][0]], i
    total = 0
    current = 0
    previous = None
    last = i
    j = i
    while j < len(tokens):
        word = tokens[j][0]
        if j > i and not re.fullmatch(r"[ \-]+", text[tokens[j - 1][2]:tokens[j][1]]):
            break
        after_big = previous in (None, "hundred", "scale", "and")
        if j == i and word in ("a", "an"):
            previous = "article"
            j += 1
            continue
        if word in WORD_ONES:
            if not (after_big or (previous == "tens" and 0 < WORD_ONES[word] < 10)):
                break
            current += WORD_ONES[word]
            previous = "one"
        elif word in WORD_TENS:
            if not after_big:
                break
            current += WORD_TENS[word]
            previous = "tens"
        elif word == "hundred":
            if previous not in (None, "one", "tens", "article"):
                break
            current = max(current, 1) * 100
            previous = "hundred"
        elif word == "dozen":
            if previous not in (None, "one", "article"):
                break
            return total + max(current, 1) * 12, j
        elif word in WORD_SCALES:
            if previous == "and":
                break
            total += max(current, 1) * WORD_SCALES[word]
            current = 0
            previous = "scale"
        elif word == "and" and previous in ("hundred", "scale"):
            follows = tokens[j + 1][0] if j + 1 < len(tokens) else ""
            if not (follows in WORD_ONES or follows in WORD_TENS or follows in ORDINAL_ONES):
                break
            previous = "and"
            j += 1
            continue
        elif word in ORDINAL_ONES:
            if after_big or (previous == "tens" and ORDINAL_ONES[word] < 10):
                return total + current + ORDINAL_ONES[word], j
            break
        elif word in ORDINAL_TENS:
            if after_big:
                return total + current + ORDINAL_TENS[word], j
            break
        elif word in ORDINAL_SCALES:
            return total + max(current, 1) * ORDINAL_SCALES[word], j
        else:
            break
        last = j
        j += 1
    return total + current, last


def word_base(word):
    """Drop a possessive or a contraction: "Dina's" gives "Dina"."""
    word = word.translate(APOSTROPHES)
    word = re.sub(r"n't$|'(?:s|re|ve|ll|d|m)$", "", word, flags=re.I)
    if len(word) > 2 and word.endswith("s") and word[:-1].isupper():
        word = word[:-1]
    return word


def name_words(doc):
    """Yield (word, starts_a_sentence, in_heading) for every word in the prose."""
    for block in doc.blocks:
        words = [m for m in WORD_RE.finditer(block.text)]
        capitals = sum(1 for m in words if m.group(0)[0].isupper())
        # why: a title in capitals is not evidence that its words are names.
        title = block.heading or (
            0 < len(words) <= 8 and block.text[-1] not in ".!?…\"'”’:,;]"
            and capitals > len(words) / 2)
        previous_end = 0
        starts = {0}
        offset = 0
        for sentence in split_sentences(block.text):
            offset = block.text.find(sentence, offset)
            starts.add(offset)
        for match in words:
            gap = block.text[previous_end:match.start()]
            first = (previous_end == 0
                     or any(previous_end <= s <= match.start() for s in starts if s)
                     or bool(re.search(r"[:|—–]|[\"“‘«(\[]\s*$|(?<!\w)'$", gap)))
            previous_end = match.end()
            for part, base in enumerate(word_base(match.group(0)).split("-")):
                if base:
                    yield base, first and part == 0, title


def names(before, after):
    """Return ({name: count} before, {name: count} after, names that only start sentences)."""
    both = [list(name_words(before)), list(name_words(after))]
    lowercase = {w.casefold() for words in both for w, _, _ in words if w.islower()}
    strong = set()
    weak = set()
    for words in both:
        for word, first, title in words:
            if len(word) < 2 or not any(c.isupper() for c in word):
                continue
            low = word.casefold()
            all_caps = word.isupper()
            mixed = any(c.isupper() for c in word[1:]) or any(c.isdigit() for c in word)
            if low in NUMBER_WORDS or (low in STOPWORDS and not all_caps):
                continue
            if mixed or (not first and not title):
                if not (all_caps and low in STOPWORDS and title):
                    strong.add(low)
            elif not title and low not in lowercase:
                weak.add(low)
    wanted = strong | weak
    counts = []
    for words in both:
        seen = {}
        for word, _, _ in words:
            low = word.casefold()
            if low in wanted and any(c.isupper() for c in word):
                seen.setdefault(low, [word, 0])
                seen[low][1] += 1
        counts.append(seen)
    return counts[0], counts[1], weak - strong


def present(needle, haystack):
    """True if needle is in haystack and is not a piece of a longer token."""
    left = r"(?<![\w\-/\\])(?<!\w\.)" if re.match(r"\w", needle) else r"(?<![\w\-])"
    right = r"(?![\w\-/\\])(?!\.\w)" if re.search(r"\w\Z", needle) else ""
    return re.search(left + re.escape(needle) + right, haystack) is not None


def pair_up(lost, new, parts, minimum=0.4):
    """Match each lost item with the new item that shares most of its parts."""
    pairs = []
    free = [(item, Counter(parts(item))) for item in new]
    left = []
    for item in lost:
        mine = Counter(parts(item))
        best = None
        best_score = minimum
        for index, (_, other) in enumerate(free):
            shared = sum((mine & other).values())
            if not shared:
                continue
            score = 2 * shared / (sum(mine.values()) + sum(other.values()))
            if score >= best_score:
                best, best_score = index, score
        if best is None:
            left.append(item)
        else:
            pairs.append((item, free.pop(best)[0]))
    return pairs, left, [item for item, _ in free]


def section(title, total, lines):
    if lines:
        return [f"{title} ({total} before)"] + lines
    if total:
        return [f"{title}: {total} before, none lost or new."]
    return [f"{title}: none in either text."]


def number_report(before, after):
    old = numbers(before)
    new = numbers(after)
    old_values = Counter(n[0] for n in old)
    new_values = Counter(n[0] for n in new)
    old_solid = {n[0] for n in old if not n[3]}
    new_solid = {n[0] for n in new if not n[3]}
    lines = []

    def label(value, unit):
        if unit in ("$", "€", "£", "¥"):
            return unit + value
        return f"{value}{unit}" if unit == "%" else f"{value} {unit}".strip()

    def first(items, value):
        return next(n for n in items if n[0] == value and not n[3])

    for value in dict.fromkeys(n[0] for n in old if not n[3]):
        if value not in new_values:
            n = first(old, value)
            lines.append(f"  lost: {label(value, n[1])}   \"{n[2]}\"")
    for value in dict.fromkeys(n[0] for n in new if not n[3]):
        if value not in old_values:
            n = first(new, value)
            lines.append(f"  new:  {label(value, n[1])}   \"{n[2]}\"")
    for value in dict.fromkeys(n[0] for n in old if not n[3]):
        if value not in new_values:
            continue
        old_units = Counter(n[1] for n in old if n[0] == value)
        new_units = Counter(n[1] for n in new if n[0] == value)
        # why: a unit that is only new ("the ninth night", "nine days") changes no figure.
        gone = [u for u in old_units - new_units if u]
        came = [u for u in new_units - old_units if u]
        if gone and (came or old_values[value] <= new_values[value]):
            was = next(n for n in old if n[0] == value and n[1] == gone[0])
            now = next(n for n in new if n[0] == value and (not came or n[1] == came[0]))
            lines.append(f"  unit differs: \"{was[2]}\"  ->  \"{now[2]}\"")
        elif value in new_solid and value in old_solid and old_values[value] != new_values[value]:
            lines.append(f"  count of {value}: {old_values[value]} before, {new_values[value]} after")
    return section("NUMBERS", sum(1 for n in old if not n[3]), lines)


def name_report(before, after):
    old, new, weak = names(before, after)
    new_lower = {w.casefold() for w in after.words}
    old_lower = {w.casefold() for w in before.words}
    new_parts = {p for w in new_lower for p in [word_base(w)] + word_base(w).split("-")}
    old_parts = {p for w in old_lower for p in [word_base(w)] + word_base(w).split("-")}
    lines = []
    for mark, mine, other, other_words in (("lost", old, new, new_parts), ("new", new, old, old_parts)):
        sure = []
        unsure = []
        for low, (word, count) in mine.items():
            if low in other:
                continue
            text = word if count == 1 else f"{word} (x{count})"
            if low in other_words:
                text += " [the word is there, without a capital]"
            (unsure if low in weak else sure).append(text)
        if sure:
            lines.append(f"  {mark}: " + ", ".join(sure))
        if unsure:
            lines.append(f"  {mark}, only seen at the start of a sentence (may not be names): "
                         + ", ".join(unsure))
    return section("NAMES", len(old), lines)


def link_report(before, after):
    lost = [u for u in dict.fromkeys(before.links) if u not in after.links]
    new = [u for u in dict.fromkeys(after.links) if u not in before.links]
    pairs, lost, new = pair_up(lost, new, lambda u: re.findall(r"\w+", u), minimum=0.5)
    lines = []
    for old, now in pairs:
        lines += [f"  changed: {old}", f"      now: {now}"]
    lines += [f"  lost: {u}" for u in lost] + [f"  new:  {u}" for u in new]
    return section("LINKS", len(before.links), lines)


def code_report(before, after):
    lines = []

    def missing(source, target):
        gone = []
        spans = set(target.inline_code) | set(target.code_blocks)
        for block in source.code_blocks:
            if block not in spans and not re.search(
                    r"(?m)^[ \t]*" + re.escape(block) + r"[ \t]*$", target.everything):
                gone.append(block)
        for item in source.inline_code + source.code_words:
            if item and item not in spans and not present(item, target.everything):
                gone.append(item)
        return list(dict.fromkeys(gone))

    lost = missing(before, after)
    new = missing(after, before)
    for mark, items in (("lost", lost), ("new: ", new)):
        for item in items:
            if "\n" in item:
                lines.append(f"  {mark.strip()} or changed, block:" if mark == "lost" else "  new or changed, block:")
                lines += ["      " + line for line in item.split("\n")]
            else:
                lines.append(f"  {mark}{':' if mark == 'lost' else ''} {item}")
    total = len(before.code_blocks) + len(set(before.inline_code + before.code_words))
    return section("CODE, PATHS AND FLAGS", total, lines)


def quote_report(before, after):
    old = {quote_key(q): q for q in before.quotes}
    new = {quote_key(q): q for q in after.quotes}
    lines = []
    new_text = " ".join(after.prose.translate(APOSTROPHES).split()).casefold()
    old_text = " ".join(before.prose.translate(APOSTROPHES).split()).casefold()
    lost = [k for k in old if k not in new]
    added = [k for k in new if k not in old]
    unmarked = [k for k in lost if present(k.casefold(), new_text)]
    lost = [k for k in lost if k not in unmarked]
    marked = [k for k in added if present(k.casefold(), old_text)]
    added = [k for k in added if k not in marked]
    pairs, lost, added = pair_up(lost, added, lambda q: [w.casefold() for w in WORD_RE.findall(q)])
    for was, now in pairs:
        lines += [f"  changed: \"{old[was]}\"", f"      now: \"{new[now]}\""]
    lines += [f"  lost: \"{old[k]}\"" for k in lost]
    lines += [f"  same words, quote marks gone: \"{old[k]}\"" for k in unmarked]
    lines += [f"  new:  \"{new[k]}\"" for k in added]
    lines += [f"  same words, quote marks added: \"{new[k]}\"" for k in marked]
    return section("QUOTED TEXT AND DIALOGUE", len(before.quotes), lines)


def common_in_order(old, new):
    """Return how many words the two lists share in the same order (the LCS length)."""
    # why: difflib takes tens of seconds here on text that repeats words; this bit-vector form does not.
    places = {}
    for i, word in enumerate(old):
        places[word] = places.get(word, 0) | (1 << i)
    every = (1 << len(old)) - 1
    row = every
    for word in new:
        match = row & places.get(word, 0)
        row = ((row + match) | (row - match)) & every
    return len(old) - bin(row).count("1")


def change_amount(before, after):
    old = [w.translate(APOSTROPHES).casefold() for w in before.words]
    new = [w.translate(APOSTROPHES).casefold() for w in after.words]
    kept = common_in_order(old, new)
    share = round(100 * kept / len(old)) if old else 0
    return (f"Words: {len(old)} before, {len(new)} after. Kept in the same order: {kept} "
            f"({share}% of the old ones). Removed: {len(old) - kept}. Added: {len(new) - kept}.")


def changed_sentences(before, after, show_all):
    old = before.sentences()
    new = after.sentences()
    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    changes = [(tag, old[i1:i2], new[j1:j2])
               for tag, i1, i2, j1, j2 in matcher.get_opcodes() if tag != "equal"]
    removed = Counter(s for _, gone, _ in changes for s in gone)
    added = Counter(s for _, _, came in changes for s in came)
    moved = removed & added
    room = sys.maxsize if show_all else MAX_CHANGE_LINES
    side = sys.maxsize if show_all else MAX_PER_SIDE
    hidden = 0
    lines = []
    if moved:
        sentences = list(moved.elements())
        lines.append("SENTENCES THAT MOVED, with the same words")
        lines += [f"  {s}" for s in sentences[:side]]
        hidden += len(sentences[side:])
        room -= len(sentences[:side])
    passages = []
    skip_gone = Counter(moved)
    skip_came = Counter(moved)
    for _, gone, came in changes:
        passage = []
        for mark, sentences, skip in (("-", gone, skip_gone), ("+", came, skip_came)):
            kept = []
            for sentence in sentences:
                if skip[sentence]:
                    skip[sentence] -= 1
                else:
                    kept.append(f"  {mark} {sentence}")
            if kept:
                passage.append(kept)
        if passage:
            passages.append(passage)
    if passages:
        same = sum(block.size for block in matcher.get_matching_blocks())
        lines.append(f"CHANGED PASSAGES (- before, + after). {same} of {len(old)} old sentences "
                     "are untouched and in place.")
        for number, passage in enumerate(passages):
            if room <= 0:
                hidden += sum(len(half) for later in passages[number:] for half in later)
                break
            if number:
                lines.append("")
            for half in passage:
                lines += half[:side]
                room -= len(half[:side])
                if len(half) > side:
                    hidden += len(half) - side
                    lines.append(f"    … {len(half) - side} more {half[0].strip()[0]}")
    if hidden:
        lines.append(f"\n  {hidden} changed sentences are not shown. --all shows every one.")
    return lines


def compare(before_raw, after_raw, show_all=False):
    """Return the report for two texts as one string."""
    before = Doc(before_raw)
    after = Doc(after_raw)
    if before.normalized == after.normalized:
        return "The two texts are the same. Nothing changed."
    out = [change_amount(before, after), ""]
    for report in (number_report, name_report, link_report, code_report, quote_report):
        out += report(before, after)
    changes = changed_sentences(before, after, show_all)
    if changes:
        out += [""] + changes
    else:
        out += ["", "No sentence changed. What differs is listed above, or is layout or formatting."]
    return "\n".join(out)


def shorten(text, words=8):
    parts = text.split()
    return text if len(parts) <= words else " ".join(parts[:words]) + "…"


def similar_run(lengths, breaks):
    """Return (start, size) of the longest run of sentences of about one length.

    A run holds when longest - shortest is at most 3 words or 25% of its mean.
    breaks has the indexes where a new section starts, and no run crosses one.
    """
    best = (0, 0)
    for start in range(len(lengths)):
        low = high = lengths[start]
        total = 0
        for end in range(start, len(lengths)):
            if end > start and end in breaks:
                break
            low = min(low, lengths[end])
            high = max(high, lengths[end])
            total += lengths[end]
            mean = total / (end - start + 1)
            if high - low > max(3, mean / 4):
                break
            if end - start + 1 > best[1]:
                best = (start, end - start + 1)
    return best


def facts(raw):
    """Return rhythm and opening facts for one text as one string."""
    doc = Doc(raw)
    sentences = []
    breaks = set()
    for block in doc.blocks:
        if block.heading:
            breaks.add(len(sentences))
        if block.spoken:
            sentences += [s for s in split_sentences(block.text) if WORD_RE.search(s)]
    if not sentences:
        return "No sentences found."
    words = [WORD_RE.findall(s) for s in sentences]
    lengths = [len(w) for w in words]
    mean = statistics.fmean(lengths)
    spread = statistics.pstdev(lengths)
    out = [
        f"Sentences: {len(sentences)}. Words in them: {sum(lengths)}. Headings, code, "
        "speaker names and [screen cues] are left out.",
        f"Words per sentence: mean {mean:.1f}, median {statistics.median(lengths):g}, "
        f"shortest {min(lengths)}, longest {max(lengths)}.",
        f"Variation in sentence length (standard deviation / mean): {spread / mean:.2f}. "
        "0 means all are the same length.",
    ]
    start, size = similar_run(lengths, breaks)
    if size > 1:
        counts = ", ".join(str(n) for n in lengths[start:start + size][:20])
        more = ", …" if size > 20 else ""
        out += [f"Longest run of similar length (within 3 words or 25%): {size} sentences "
                f"({counts}{more} words), from \"{shorten(sentences[start])}\""]
    else:
        out.append("Longest run of similar length (within 3 words or 25%): none, "
                   "no two neighbors are that close.")

    openings = [[w.translate(APOSTROPHES).casefold() for w in ws[:2]] for ws in words]
    shown = {}
    for ws, opening in zip(words, openings):
        shown.setdefault(opening[0], ws[0])
        if len(opening) > 1:
            shown.setdefault(" ".join(opening), " ".join(ws[:2]))
    ones = Counter(o[0] for o in openings)
    twos = Counter(" ".join(o) for o in openings if len(o) > 1)
    out.append("")
    repeated = [f"{shown[k]} ({n})" for k, n in ones.most_common(8) if n >= 3]
    out.append("First words used 3 or more times: " + (", ".join(repeated) or "none"))
    repeated = [f"{shown[k]} ({n})" for k, n in twos.most_common(8) if n >= 2]
    out.append("First two words used 2 or more times: " + (", ".join(repeated) or "none"))
    runs = []
    i = 0
    while i < len(openings):
        j = i + 1
        while j < len(openings) and openings[j][0] == openings[i][0] and j not in breaks:
            j += 1
        if j - i >= 3:
            runs.append(f"  {shown[openings[i][0]]} x{j - i}, from \"{shorten(sentences[i])}\"")
        i = j
    if runs:
        out.append("Same first word 3 or more sentences in a row:")
        out += runs
    else:
        out.append("Same first word 3 or more sentences in a row: none")
    return "\n".join(out)


def read_text(path):
    with open(path, "rb") as handle:
        data = handle.read()
    # why: Windows PowerShell 5 writes UTF-16 with a byte order mark when output is redirected.
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16")
    return data.decode("utf-8-sig")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="check.py",
        description="Show what a rewrite changed, lost or added. With --facts, show "
                    "sentence length and repeated openings for one file.")
    parser.add_argument("files", nargs="*", metavar="FILE", help="BEFORE AFTER")
    parser.add_argument("--facts", metavar="FILE", help="describe one file")
    parser.add_argument("--all", action="store_true", help="list every changed passage")
    args = parser.parse_args(argv)
    if (args.facts and args.files) or (not args.facts and len(args.files) != 2):
        parser.error("give BEFORE and AFTER, or --facts FILE")
    # why: a Windows console or pipe can default to a code page that lacks letters such as "ō".
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    texts = []
    for path in [args.facts] if args.facts else args.files:
        try:
            texts.append(read_text(path))
        except OSError as error:
            print(f"Cannot read {path}: {error.strerror}", file=sys.stderr)
            return 2
        except UnicodeError:
            print(f"Cannot read {path}: it is not UTF-8 text.", file=sys.stderr)
            return 2
    print(facts(texts[0]) if args.facts else compare(texts[0], texts[1], args.all))
    return 0


if __name__ == "__main__":
    sys.exit(main())
