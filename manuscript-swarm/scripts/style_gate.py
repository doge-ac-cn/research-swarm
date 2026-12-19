#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""style_gate.py — machine checks for the writing gate (manuscript-swarm, stage MS2).

    python3 style_gate.py MANUSCRIPT [--supp FILE ...] [--config templates/style_gate.json]
                                     [--registry number_registry.csv] [--partial] [--json] [--max-examples 8]

MANUSCRIPT may be Markdown or LaTeX (chosen by extension). Exit code 0 = no FAIL,
1 = at least one FAIL. --partial is for section-by-section drafting under "figures first":
figures already have captions but later sections are not written yet, so "captioned but never
cited" and "orphan panels" are reported as WARN instead of FAIL (drop the flag on the full text).
Every threshold is project-configurable (see templates/style_gate.json):

  abstract_numbers   numbers in the abstract (CI bounds count one each)      FAIL over budget
  precision          decimal places by zone: prose / table+caption / supp     FAIL over tier
  must_clear_words   project jargon & process wording in the paper's own voice     FAIL on any hit
  keep_labels        statistical status labels (exploratory, post hoc, …)     FAIL over quota, INFO with locations
  internal_codenames project-internal code names                              FAIL on any hit
  placeholders       TO CONFIRM / TBD / TODO / …                              FAIL on any hit
  figure_order       first-citation order, coverage, dangling refs, orphans   FAIL (missing figure envs: WARN)
  emdash_density     "—" per 1000 words                                       WARN
  registry           decimal numbers absent from the number registry          WARN (needs --registry)

Number scope of the registry check: it can only see decimals, so literature values and
hyperparameters show up as "not found" too — the WARN is a pointer for a human, not a verdict.

Why machine checks come first: text review tends not to converge, while these counts
separate early drafts from accepted manuscripts cleanly and cost nothing to re-run.
"""
import argparse
import csv
import json
import os
import re
import sys

DEFAULT_CONFIG = {
    "abstract_number_budget": 15,
    "precision": {"prose": 3, "table": 3, "supp": 4},
    "precision_exempt_sections": [r"method", r"material", r"implementation", r"experimental setup",
                                  r"training", r"pipeline", r"reproducibility statement"],
    "precision_allow_values": [],      # numbers quoted verbatim (e.g. a literature anchor)
    "keep_label_quota_main": 6,
    "must_clear": ["sealed", "caliber", "protocol-frozen", "protocol frozen", "voided",
                   "time-stamped", "ledger", "gate 1", "gate 2", "kickoff", "commission order"],
    "keep_labels": ["exploratory", "post-hoc", "post hoc", "confirmatory", "pre-specified",
                    "pre-registered", "preregistered"],
    "internal_codenames": [],
    "orphan_allow": {},
    "emdash_per_1000_words": 12,
    "placeholders": ["TO CONFIRM", "TBD", "TODO", "XXX", "PLACEHOLDER", "???", "DRAFT STATUS"],
    # numbers inside these contexts are never counted (identifiers, cross-refs, versions)
    "number_exclusions": [
        r"\b10\.\d{4,9}/\S+",                  # DOI
        r"\b\d{4}\.\d{4,5}(?:v\d+)?",          # arXiv id
        r"\bv\d+\.\d+(?:\.\d+)?",              # version tag
        r"§\s*\d+(?:\.\d+)*",                  # section cross-ref
        r"(?i)\b(?:sections?|sec\.|eq\.|equations?|eqn|chapter|chap\.|appendix|app\.)\s*S?\d+(?:\.\d+)*",
    ],
}

# ASCII-only guards: \w would also cover Han characters and hide every number or citation
# that touches Chinese text ("纳入12例", "如图1所示").
NOT_WORD = r"(?<![A-Za-z0-9_.])"
NOT_WORD_AFTER = r"(?![A-Za-z0-9_])"
KIND = r"(?P<kind>Fig(?:ure)?s?\.?|Tables?|Figs?\.?|[图表])"
CITE_RE = re.compile(r"(?<![A-Za-z0-9_])" + KIND + r"\s*(?P<num>S?\d+)(?P<panels>[a-z](?:\s*[,，\-–]\s*[a-z])*)?", re.I)
CAP_HEAD = r"^\s*\**\s*" + KIND + r"\s*(?P<num>S?\d+)(?P<panels>[a-z](?:\s*[,，\-–]\s*[a-z])*)?(?![A-Za-z0-9])"
CAPTION_RE = re.compile(CAP_HEAD, re.I)                       # reads the number of a line known to be a caption
CAP_MARK = re.compile(CAP_HEAD + r"\s*(?:[.:：|—–]|\*\*)", re.I)   # caption punctuation after the number
BODY_VERB = re.compile(r"^\s*(?:and|[,;]|shows?|illustrates?|presents?|summari[sz]es?|depicts?|reports?|lists?|"
                       r"gives?|details?|outlines?|demonstrates?|reveals?|compares?|describes?|plots?|displays?|"
                       r"provides?|contains?|includes?|examines?|evaluates?)\b", re.I)
# CJK: location / verb starters that only occur in body sentences vs. verbs that also head captions ("图2 汇总表")
BODY_CJK_ALWAYS = re.compile(r"^\s*(?:中|的|里|所示|可见|对应|包含|展示|给出|列出|报告|呈现|描述|阐明|解释|绘出|画出|显示|说明)")
BODY_CJK_VERB = re.compile(r"^\s*(?:总结|比较|对比|汇总|示意)(?:了|过|出|地|为|，|,|：|:)")
# a Han character may also close a compound ("表达2类", "代表3") rather than point at a figure
CJK_FUNC = set("如见在与和及至到从按据即是为了中里该本各每另同共含给用由被把将而或等之此这那其对向使随也都只就才则并且还再已不较比似像以因若虽但"
               "下述括指举约于")
NUM_RE = re.compile(NOT_WORD + r"\d[\d,]*(?:\.\d+)?" + NOT_WORD_AFTER)
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
ABSTRACT_HEAD = re.compile(r"^(?:abstract|摘要)\b", re.I)
KEYWORDS_LINE = re.compile(r"^\s*\**\s*(?:keywords?|index terms|关键词)\b", re.I)
PANEL_BOLD_RE = re.compile(r"\*\*([a-z])\*\*")
PANEL_PAREN_RE = re.compile(r"\(([a-z])\)")
PANEL_LEAD_RE = re.compile(r"(?:^|[\s.;,])([a-z])\s*[,，](?=\s)")


# --------------------------------------------------------------------------- parsing
def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def uncomment(tex):
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in tex.splitlines())


def strip_excluded(text, patterns):
    for p in patterns:
        text = re.sub(p, " ", text)
    return text


def detex(text):
    """Light LaTeX → text. Keeps line structure; drops commands but keeps their text."""
    text = re.sub(r"\\includegraphics(?:\[[^\]]*\])?\{[^}]*\}", " ", text)
    text = re.sub(r"\\(?:label|cite\w*|usepackage|documentclass|bibliography|bibliographystyle)"
                  r"(?:\[[^\]]*\])?\{[^}]*\}", " ", text)
    text = re.sub(r"\\textbf\{([a-z])\}", r"(\1)", text)
    text = re.sub(r"\\(begin|end)\{[^}]*\}(?:\[[^\]]*\])?", " ", text)
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", " ", text)
    return text.replace("{", " ").replace("}", " ").replace("~", " ")


class Segment:
    """A run of text with a zone, a starting line and the section it belongs to."""
    __slots__ = ("text", "zone", "line", "section")

    def __init__(self, text, zone, line, section=""):
        self.text, self.zone, self.line, self.section = text, zone, line, section


def _tail_is_body(tail, head):
    """Does what follows the figure head read like a sentence predicate rather than a caption title?"""
    if re.match(r"[图表]", head.group("kind")):
        return bool(BODY_CJK_ALWAYS.match(tail) or BODY_CJK_VERB.match(tail))
    if BODY_VERB.match(tail):
        return True
    first = re.match(r"\s*([A-Za-z])", tail)
    return bool(first and first[1].islower())


def is_caption_line(text):
    """A caption line — not a body sentence that merely starts with 'Fig. 1 shows …'.

    Caption signals: a bold lead (**Fig. 1 Title.** or **Fig. 3** Title), caption punctuation
    after the number (Fig. 1. / Fig. 1: / Fig. 1 |), or a following word that is not a sentence verb.
    A bold that closes right on the head (**Fig. 1** shows …) is an emphasised citation in body text.
    """
    head = CAPTION_RE.match(text)
    if not head:
        return False
    body = text.lstrip()
    if body.startswith("**"):
        close = body.find("**", 2)
        if close < 0 or not body[close + 2:].strip():
            return True
        if close > head.end() and not re.fullmatch(r"\s*[.:：|—–]?\s*", body[head.end():close]):
            return True                      # words of the title are inside the bold run
        return not _tail_is_body(body[close + 2:], head)
    if CAP_MARK.match(text):
        return True
    return not _tail_is_body(text[head.end():], head)


def cjk_cite_ok(text, start):
    """图/表 counts as a citation unless a Han character immediately before it closes another word."""
    if start == 0:
        return True
    ch = text[start - 1]
    return not ("\u4e00" <= ch <= "\u9fff") or ch in CJK_FUNC


def extend_caption_blocks(segs):
    """A caption line pulls the lines directly under it into the caption (multi-line legends)."""
    for i, s in enumerate(segs):
        if s.zone != "caption":
            continue
        j = i + 1
        while j < len(segs) and segs[j].zone == "prose" and segs[j].line == segs[j - 1].line + 1 \
                and not is_caption_line(segs[j].text):
            segs[j].zone = "caption"
            j += 1
    merged, k = [], 0
    while k < len(segs):
        s = segs[k]
        j = k + 1
        # consecutive caption lines merge into one legend, but a new "Fig. N" head starts a new caption
        while s.zone == "caption" and j < len(segs) and segs[j].zone == "caption" \
                and segs[j].line == segs[j - 1].line + 1 and not CAPTION_RE.match(segs[j].text):
            s.text += "\n" + segs[j].text
            j += 1
        merged.append(s)
        k = j
    return merged


def segments_md(text):
    segs, section, in_refs, ref_level = [], "", False, 0
    abstract, in_abstract = [], False
    prev_zone, prev_line = "", 0
    for i, ln in enumerate(text.splitlines(), 1):
        m = HEAD_RE.match(ln)
        if m:
            title = m.group(2).strip("* ")
            if re.search(r"references|bibliography|参考文献", title, re.I):
                in_refs, ref_level = True, len(m.group(1))
            elif in_refs and len(m.group(1)) <= ref_level:
                in_refs = False
            in_abstract = bool(ABSTRACT_HEAD.match(title))
            if is_caption_line(title):            # a heading such as "### Table S1. …"
                segs.append(Segment(title, "caption", i, section))
                prev_zone, prev_line = "caption", i
                continue
            if not in_abstract:
                section = title
            segs.append(Segment("", "heading", i, section))
            prev_zone, prev_line = "heading", i
            continue
        if in_refs:
            segs.append(Segment(ln, "refs", i, section))
            continue
        if not ln.strip():
            continue
        if not in_abstract and re.match(r"^\s*\**\s*(?:abstract|摘要)\**\s*[:.]?\s*$", ln, re.I):
            in_abstract = True
            continue
        if in_abstract:
            if KEYWORDS_LINE.match(ln):
                in_abstract = False
                section = "Abstract"
                continue
            abstract.append(ln)
            segs.append(Segment(ln, "abstract", i, "Abstract"))
            continue
        if ln.lstrip().startswith("|"):
            zone = "table"
        elif is_caption_line(ln):
            zone = "caption"
        elif prev_zone == "table" and i <= prev_line + 2 and re.match(r"^\s*(?:[\^*†‡]|[A-Za-z]?\d?\s*\^|Note\b|注)", ln):
            zone = "table_note"          # footnotes attached to a table
        else:
            zone = "prose"
        segs.append(Segment(ln, zone, i, section))
        prev_zone, prev_line = zone, i
    return extend_caption_blocks(segs), "\n".join(abstract)


def segments_tex(text):
    code = uncomment(text)
    heads = [(m.start(), detex(m.group(1)).strip()) for m in re.finditer(r"\\(?:sub)*section\*?\{([^}]*)\}", code)]
    head_lines = [(code.count("\n", 0, off) + 1, title) for off, title in heads]
    span_zone = {}
    for m in re.finditer(r"\\begin\{(table\*?|figure\*?|thebibliography|abstract)\}(.*?)\\end\{\1\}", code, re.S):
        env = m.group(1)
        zone = {"thebibliography": "refs", "abstract": "abstract"}.get(env) or ("table" if env.startswith("table") else "caption")
        for l in range(code.count("\n", 0, m.start()) + 1, code.count("\n", 0, m.end()) + 2):
            span_zone[l] = zone
    segs = []
    for i, ln in enumerate(code.splitlines(), 1):
        zone = span_zone.get(i, "prose")
        t = detex(ln)
        if not t.strip():
            continue
        if zone == "prose" and is_caption_line(t):
            zone = "caption"                  # plain-text legends (figures uploaded separately)
        title = ""
        for hl, h in head_lines:
            if hl <= i:
                title = h
            else:
                break
        segs.append(Segment(t, zone, i, title))
    am = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", code, re.S)
    return extend_caption_blocks(segs), detex(am.group(1)) if am else ""


def figure_envs(tex):
    """[(number, kind, caption, [labels])] in order of appearance; commented-out environments do not count."""
    out, counters = [], {"figure": 0, "table": 0}
    for m in re.finditer(r"\\begin\{(figure\*?|table\*?)\}(.*?)\\end\{\1\}", uncomment(tex), re.S):
        kind = "figure" if m.group(1).startswith("figure") else "table"
        counters[kind] += 1
        caps = [detex(c) for c in re.findall(r"\\caption\*?\{(.*)\}", m.group(2), re.S)]
        labels = re.findall(r"\\label\{([^}]*)\}", m.group(2))
        out.append((counters[kind], kind, " ".join(caps), labels))
    return out


# --------------------------------------------------------------------------- helpers
def count_hits(text, term, flags=re.I):
    """Whole-word match for Latin terms ("gate 1" must not hit "gate 10"); substring for terms holding Han
    characters, where word boundaries do not exist."""
    if re.search(r"[\u4e00-\u9fff]", term):
        pattern = re.escape(term)
    else:
        pattern = r"(?<![A-Za-z0-9_])" + r"\s+".join(re.escape(w) for w in term.split()) + r"(?![A-Za-z0-9_])"
    return [m.start() for m in re.finditer(pattern, text, flags)]


def decimal_places(tok):
    return len(tok.split(".")[1]) if "." in tok else 0


def kind_of(word):
    return "Table" if re.match(r"(?i)tables?|表", word) else "Fig."


def panels_from_caption(cap):
    letters = []
    for m in list(PANEL_BOLD_RE.finditer(cap)) + list(PANEL_PAREN_RE.finditer(cap)) + list(PANEL_LEAD_RE.finditer(cap)):
        if m.group(1) not in letters:
            letters.append(m.group(1))
    run, nxt = [], "a"                  # keep the plausible run a, b, c …
    for c in letters:
        if c == nxt:
            run.append(c)
            nxt = chr(ord(nxt) + 1)
    return run


def panel_words(cap, letter, following):
    start = cap.find("(%s)" % letter)
    if start < 0:
        start = cap.find("**%s**" % letter)
    end = cap.find("(%s)" % following) if following else -1
    slice_ = cap[start:end if end > start else len(cap)]
    return {w for w in re.findall(r"[A-Za-z]{4,}", slice_.lower())}


def expand_panels(s):
    out = []
    for part in re.split(r"[,，]", s or ""):
        part = part.strip()
        m = re.match(r"^([a-z])\s*[\-–]\s*([a-z])$", part)
        if m:
            out.extend(chr(c) for c in range(ord(m.group(1)), ord(m.group(2)) + 1))
        elif re.match(r"^[a-z]$", part):
            out.append(part)
    return out


# --------------------------------------------------------------------------- report
class Report:
    def __init__(self, as_json, max_examples):
        self.items, self.as_json, self.max_examples = [], as_json, max_examples

    def add(self, status, name, summary, examples=(), value=None):
        self.items.append({"status": status, "check": name, "summary": summary,
                           "examples": list(examples)[: self.max_examples], "value": value})

    def failed(self):
        return any(i["status"] == "FAIL" for i in self.items)

    def dump(self):
        if self.as_json:
            print(json.dumps(self.items, ensure_ascii=False, indent=1))
            return
        for i in self.items:
            print("[%s] %s: %s" % (i["status"], i["check"], i["summary"]))
            for ex in i["examples"]:
                print("        · " + ex)


# --------------------------------------------------------------------------- checks
def run(paths, supp_paths, cfg, rep, registry, partial=False):
    excl = cfg.get("number_exclusions", DEFAULT_CONFIG["number_exclusions"])
    exempt = [re.compile(p, re.I) for p in cfg.get("precision_exempt_sections", [])]
    segs, abstracts = [], []
    for path in paths + supp_paths:
        text = read(path)
        is_supp = path in supp_paths
        sgm, abstract = (segments_tex if path.lower().endswith((".tex", ".sty")) else segments_md)(text)
        for s in sgm:
            s.text = strip_excluded(s.text, excl)
            if is_supp:
                if s.zone in ("prose", "table", "caption", "table_note"):
                    s.zone = "supp_" + ("table" if s.zone == "table_note" else s.zone)
                s.section = os.path.basename(path)
        segs.extend(sgm)
        if abstract.strip():
            abstracts.append(abstract)

    main = [s for s in segs if not s.zone.startswith("supp_")]
    body = "\n".join(s.text for s in main if s.zone in ("prose", "table", "table_note", "caption", "abstract"))
    words = len(re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", body))

    # 1. abstract numbers
    abs_text = strip_excluded("\n".join(abstracts), excl + [r"\[\d+(?:\s*[,，\-–]\s*\d+)*\]"])
    n_abs = len(NUM_RE.findall(abs_text))
    budget = cfg["abstract_number_budget"]
    if abstracts:
        rep.add("PASS" if n_abs <= budget else "FAIL", "abstract_numbers",
                "%d numbers, budget %d" % (n_abs, budget), value=n_abs)
    else:
        rep.add("INFO", "abstract_numbers", "no abstract found")

    # 2. precision by zone
    prec = cfg["precision"]
    tiers = {"prose": prec["prose"], "abstract": prec["prose"], "table": prec["table"], "table_note": prec["table"],
             "caption": prec["table"], "supp_prose": prec["supp"], "supp_table": prec["supp"],
             "supp_table_note": prec["supp"], "supp_caption": prec["supp"]}
    bad = []
    allowed = {float(v) for v in cfg.get("precision_allow_values", [])}
    for s in segs:
        limit = tiers.get(s.zone)
        if limit is None or any(e.search(s.section) for e in exempt):
            continue
        for tok in NUM_RE.findall(s.text):
            try:
                quoted = float(tok.replace(",", "")) in allowed
            except ValueError:
                quoted = False
            if decimal_places(tok) > limit and not quoted:
                bad.append("L%d %s (%d dp, %s — %s)" % (s.line, tok, decimal_places(tok), s.zone, s.section or "front"))
    rep.add("FAIL" if bad else "PASS", "precision", "%d numbers over their tier (prose %d / table %d / supp %d)" % (
        len(bad), prec["prose"], prec["table"], prec["supp"]), bad)

    # 3. must-clear words
    hits = []
    for term in cfg["must_clear"]:
        for s in segs:
            if s.zone in ("heading", "refs"):
                continue
            n = len(count_hits(s.text, term))
            if n:
                hits.append((term, n, s))
    if cfg["must_clear"]:
        per = {}
        for term, n, _ in hits:
            per[term] = per.get(term, 0) + n
        ex = ["%s ×%d — %s L%d" % (t, n, s.section or "front matter", s.line) for t, n, s in hits]
        rep.add("FAIL" if hits else "PASS", "must_clear_words",
                ("%d hits: " % sum(n for _, n, _ in hits) if hits else "0 hits across ") +
                (", ".join("%s×%d" % kv for kv in sorted(per.items())) if hits else "%d terms" % len(cfg["must_clear"])),
                ex)

    # 4. status labels (kept on purpose, capped)
    keep = []
    for term in cfg["keep_labels"]:
        for s in main:
            if s.zone in ("heading", "refs"):
                continue
            for _ in count_hits(s.text, term):
                keep.append((term, s.section or "front matter", s.line))
    quota = cfg["keep_label_quota_main"]
    if keep:
        rep.add("FAIL" if len(keep) > quota else "INFO", "keep_labels",
                "%d status labels in main text (quota %d)" % (len(keep), quota),
                ["%s — %s L%d" % h for h in keep])

    # 5. internal code names
    codes = []
    for term in cfg["internal_codenames"]:
        for s in segs:
            if s.zone not in ("heading", "refs") and count_hits(s.text, term):
                codes.append("%s — %s L%d" % (term, s.section or "front matter", s.line))
    if cfg["internal_codenames"]:
        rep.add("FAIL" if codes else "PASS", "internal_codenames", "%d hits" % len(codes), codes)

    # 6. placeholders (case-sensitive: "todo" in Spanish text is not a placeholder)
    ph = []
    for term in cfg["placeholders"]:
        for s in segs:
            if s.zone != "heading" and count_hits(s.text, term, flags=0):
                ph.append("%s — %s L%d" % (term, s.section or "front matter", s.line))
    rep.add("FAIL" if ph else "PASS", "placeholders", "%d hits" % len(ph), ph)

    # 7. figures and tables
    fig_checks(paths, segs, cfg, rep, partial)

    # 8. em-dash density
    if words:
        dens = body.count("\u2014") * 1000.0 / words
        lim = cfg["emdash_per_1000_words"]
        rep.add("WARN" if dens > lim else "PASS", "emdash_density", "%.1f per 1000 words (limit %d)" % (dens, lim),
                value=round(dens, 2))

    # 9. number registry
    if registry:
        reg = set()
        with open(registry, encoding="utf-8", errors="replace") as fh:
            for row in csv.reader(fh):
                for cell in row:
                    for tok in NUM_RE.findall(strip_excluded(cell, excl)):
                        reg.add(round(float(tok.replace(",", "")), 6))
        raw = sorted(reg)                    # a printed number is valid if it rounds from a registered raw value
        missing = set()
        for s in segs:
            if s.zone in ("refs", "heading"):
                continue
            for tok in NUM_RE.findall(s.text):
                if "." in tok:
                    v, d = float(tok.replace(",", "")), decimal_places(tok)
                    ok = any(abs(round(r, d) - v) < 1e-9 or abs(round(100 * r, d) - v) < 1e-9 for r in raw)
                    if not ok:
                        missing.add("%s — %s L%d" % (tok, s.section or "front matter", s.line))
        rep.add("WARN" if missing else "PASS", "registry",
                "%d decimal numbers not found in the registry" % len(missing), sorted(missing))


NAME_STOP = {"See", "In", "Fig", "Figs", "The", "As", "Note", "And", "But", "Table", "Tables", "Figure",
            "Figures", "Section", "Results", "Here", "We", "This", "These", "Those", "Both", "All", "Compare",
            "Per", "Under", "Over", "Within", "Across", "Between", "Among", "For", "From", "With", "When",
            "While", "Since", "Although", "Though", "Because", "If", "Then", "Thus", "Hence", "However",
            "Moreover", "Furthermore", "Finally", "First", "Second", "Third", "Next", "Last", "Overall",
            "Specifically", "Notably", "Importantly", "Similarly", "Instead", "Rather", "Also", "Even",
            "Still", "Yet", "Now", "Once", "At", "On", "To", "By", "Of", "Or", "Nor", "So", "Such", "Most",
            "Many", "Few", "Some", "Any", "Each", "Every", "Either", "Neither", "Our", "Its", "Their"}
EXT_LOWER = re.compile(r"(?:(?:\(|\b)(?:its|their|official|officially|challenge|reference|refs?\.|published|"
                       r"original|prior|previous|existing|literature|source|released)\s*"
                       r"|\b(?:figures?|tables?|figs?)\s*\(\s*)$", re.I)
EXT_NAME = re.compile(r"[(;,]\s*([^\W\d_][\w\-'’]*)\s+$", re.UNICODE)   # "(Smith Table 7"


def is_external(text, start):
    """'its Fig. 4', 'official Fig. 4', '(Smith Table 7' refer to somebody else's figure."""
    pre = text[max(0, start - 28):start]
    if EXT_LOWER.search(pre):
        return True
    m = EXT_NAME.search(pre)
    return bool(m and m.group(1)[0].isupper() and m.group(1) not in NAME_STOP)


def fig_checks(paths, segs, cfg, rep, partial=False):
    """Hard problems (dangling refs, citations without caption, first-citation order) always FAIL.
    Soft ones (captions never cited, orphan panels) depend on the text being complete, so under --partial
    (section-by-section drafting) they are reported as WARN until the full text is checked."""
    allow = {k: set(v) for k, v in cfg.get("orphan_allow", {}).items()}
    captions, citations = {}, []
    for s in segs:
        if s.zone in ("caption", "supp_caption"):
            m = CAPTION_RE.match(s.text)
            if m:
                captions["%s %s" % (kind_of(m.group("kind")), m.group("num"))] = (s.text, s.zone.startswith("supp_"))
            continue
        if s.zone in ("heading", "refs", "abstract"):
            continue
        for m in CITE_RE.finditer(s.text):
            if not cjk_cite_ok(s.text, m.start()):
                continue
            citations.append(("%s %s" % (kind_of(m.group("kind")), m.group("num")), expand_panels(m.group("panels")),
                              s, not is_external(s.text, m.start())))
    tex_text = "\n".join(read(p) for p in paths if p.lower().endswith(".tex"))
    envs, dangling, n_fig_env = [], [], 0
    if tex_text:
        envs = figure_envs(tex_text)
        label_to_key = {}
        for num, kind, cap, labels in envs:
            key = "%s %d" % ("Fig." if kind == "figure" else "Table", num)
            captions.setdefault(key, (cap, False))
            label_to_key.update({lb: key for lb in labels})
            n_fig_env += kind == "figure"
        for m in re.finditer(r"\\(?:auto|C|c)?ref\{([^}]+)\}([a-z](?:,[a-z])*)?", uncomment(tex_text)):
            key = label_to_key.get(m.group(1))
            if key is None:
                if re.match(r"(?i)\s*(?:fig|tab)", m.group(1)):     # figure/table label whose env is gone
                    dangling.append(m.group(1))
                continue
            citations.append((key, expand_panels(m.group(2)), Segment("", "prose", 0, "tex"), True))
    internal = [(k, ps, s) for k, ps, s, ok in citations if ok]
    cited_keys = {k for k, _, _ in internal}
    problems, notes = [], []
    if dangling:
        problems.append("%d dangling \\ref (%s)" % (len(dangling), ", ".join(sorted(set(dangling))[:4])))
    uncaptioned = sorted(k for k in cited_keys if k not in captions)
    main_missing = [k for k in uncaptioned if not re.search(r" S\d+$", k)]
    supp_missing = [k for k in uncaptioned if re.search(r" S\d+$", k)]
    if main_missing:
        problems.append("cited but no caption: %s" % ", ".join(main_missing))
    for kind in ("Fig.", "Table"):
        for supp in (False, True):
            order = []
            for k, _, _ in internal:
                m = re.match(r"^%s (S?)(\d+)$" % re.escape(kind), k)
                if m and bool(m.group(1)) == supp and int(m.group(2)) not in order:
                    order.append(int(m.group(2)))
            if order != sorted(order):
                problems.append("%s%s first cited in order %s" % (kind, " S" if supp else "", "→".join(map(str, order))))
    soft = []
    never = sorted(k for k in captions if k not in cited_keys)
    if never:
        soft.append("captioned but never cited: %s" % ", ".join(never))
    cited_panels = {}
    for k, ps, _ in internal:
        cited_panels.setdefault(k, set()).update(ps)
    orphan_panels = []
    for k, (cap, _) in captions.items():
        letters = panels_from_caption(cap)
        bare = [s for kk, ps, s in internal if kk == k and not ps]
        for idx, letter in enumerate(letters):
            if letter in cited_panels.get(k, set()) or letter in allow.get(k, set()):
                continue
            words = panel_words(cap, letter, letters[idx + 1] if idx + 1 < len(letters) else None)
            if any(words and len(words & set(re.findall(r"[A-Za-z]{4,}", s.text.lower()))) >= max(2, int(0.4 * len(words)))
                   for s in bare):
                continue                                   # covered by an enumerating sentence
            orphan_panels.append(k + letter)
    if orphan_panels:
        soft.append("orphan panels: %s" % ", ".join(orphan_panels))
    if supp_missing:
        notes.append("supplementary items whose captions are not in the given files: %s" % ", ".join(supp_missing))
    external = sorted({k for k, _, _, ok in citations if not ok})
    if external:
        notes.append("external references ignored: %s" % ", ".join(external))
    summary = "%d captions, %d citations" % (len(captions), len(internal))
    if notes:
        summary += " — " + "; ".join(notes)
    if problems:
        mark = (lambda x: x + " (deferred until the full text)") if partial else (lambda x: x)
        rep.add("FAIL", "figure_order", summary + " — " + "; ".join(problems + [mark(x) for x in soft]))
    elif soft and partial:
        rep.add("WARN", "figure_order", summary + " — " + "; ".join(soft) +
                " — deferred: re-check the full text without --partial")
    elif soft:
        rep.add("FAIL", "figure_order", summary + " — " + "; ".join(soft))
    elif tex_text and any(k.startswith("Fig.") for k in cited_keys) and n_fig_env == 0:
        rep.add("WARN", "figure_order", summary + " — no figure environments in the .tex (fine if figures are uploaded separately)")
    else:
        rep.add("PASS", "figure_order", summary)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manuscript")
    ap.add_argument("--supp", nargs="*", default=[])
    ap.add_argument("--config", help="JSON; see templates/style_gate.json")
    ap.add_argument("--registry", help="number registry CSV (columns of values)")
    ap.add_argument("--partial", action="store_true",
                    help="section-by-section drafting: 'never cited' and 'orphan panels' become WARN")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-examples", type=int, default=8)
    a = ap.parse_args(argv)
    if not os.path.exists(a.manuscript):
        ap.error('manuscript not found: %s' % a.manuscript)
    cfg = dict(DEFAULT_CONFIG)
    if a.config:
        with open(a.config, encoding="utf-8") as fh:
            user = json.load(fh)
        cfg.update(user)
        cfg["precision"] = dict(DEFAULT_CONFIG["precision"], **user.get("precision", {}))
        # the fixed counting rules always apply; a project config may only add exclusions
        cfg["number_exclusions"] = list(DEFAULT_CONFIG["number_exclusions"]) + list(user.get("number_exclusions", []))
    rep = Report(a.json, a.max_examples)
    run([a.manuscript], a.supp, cfg, rep, a.registry, a.partial)
    rep.dump()
    return 1 if rep.failed() else 0


if __name__ == "__main__":
    sys.exit(main())
