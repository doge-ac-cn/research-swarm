#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic integrity checks for a manuscript (manuscript-swarm).

This is NOT a readability or style gate. Readability is judged by a fresh
target-journal reader (MS2-R). This script only checks things a machine can
verify deterministically or report as a hint:

  placeholders   unresolved placeholder tokens (FAIL; allowed in --outline)
  registry       decimal numbers not matching the number registry (WARN)
  figure_refs    caption / citation hints for Markdown (WARN, best-effort)
  diagnostics    optional style statistics (only with --diagnostics, INFO)

Exit code: 0 = no FAIL, 1 = at least one FAIL, 2 = usage/IO/config error.

Usage:
    python3 integrity_check.py MANUSCRIPT [--supp FILE]... [--registry CSV]
                               [--config JSON] [--outline] [--diagnostics] [--json]

    --supp is repeatable: `--supp a.md --supp b.md` (the old `--supp a.md b.md`
    form is no longer accepted; use repeated flags).
"""
import argparse
import copy
import csv
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

DEFAULT_CONFIG = {
    "placeholders": [
        "TO CONFIRM", "TBD", "TODO", "XXX", "PLACEHOLDER", "???", "DRAFT STATUS",
    ],
    "number_exclusions": [
        r"\b10\.\d{4,9}/\S+",                 # DOI
        r"\b\d{4}\.\d{4,5}(?:v\d+)?",         # arXiv id
        r"\bv\d+\.\d+(?:\.\d+)?",             # version tag
        r"§\s*\d+(?:\.\d+)*",                 # section cross-ref
        r"(?i)\b(?:sections?|sec\.|eq\.|equations?|eqn|chapter|chap\.|appendix|app\.)\s*S?\d+(?:\.\d+)*",
    ],
}

NUM_RE = re.compile(r"(?<![A-Za-z0-9_.\-])-?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?(?![A-Za-z0-9_])")
CITE_BRACKET_RE = re.compile(r"\[[0-9,，\-–\s]+\]")
CAPTION_HEAD = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\*{1,2})?\s*(?P<supp>Supplementary\s+)?"
    r"(?P<kind>Fig(?:ure)?s?\.?|Tables?|图|表)\s*(?P<num>S?\d+)(?P<panel>(?:\([A-Za-z]\)|[A-Za-z])?)(?:\*{1,2})?",
    re.I,
)
REF_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?P<supp>Supplementary\s+)?"
    r"(?P<kind>Figs?\.?|Figures?|Tables?|图|表)\s*(?P<num>S?\d+)",
    re.I,
)
BODY_VERB = re.compile(
    r"^\s*(?:\*{1,2})?\s*(?:[,;:]\s*|(?:and|or|is|are|was|were|be|been|has|have|had|can|could|may|might|must|"
    r"shows?|illustrates?|presents?|summari[sz]es?|depicts?|reports?|lists|gives?|details?|"
    r"outlines?|demonstrates?|reveals?|compares?|describes?|plots?|displays?|provides?|"
    r"contains?|includes?|examines?|evaluates?|indicates?|suggests?|highlights?)\b)", re.I
)
BODY_CJK_STRONG = re.compile(
    r"^\s*(?:和|与|及|、|，|,|表明|说明|可见|显示|给出|列出|报告|呈现|描述|包括|包含|展示|代表|提供|提示|支持|证明|"
    r"总结(?:了|过|出|为|，|,|：|:)|比较(?:了|过|出|为|，|,|：|:)|对比(?:了|过|出|为|，|,|：|:)|"
    r"汇总(?:了|过|出|为|，|,|：|:)|示意(?:了|过|出|为|，|,|：|:)|是|为|有)"
)
LIST_TAIL = re.compile(
    r"^\s*(?:(?P<rng>[-–—])\s*(?P<end>S?\d+)|"
    r"(?P<sep>[,，、]|and|&|to|和|与|及)\s*(?:(?:and|&|和)\s*)?"
    r"(?:(?P<supp2>Supplementary\s+)?(?P<kind2>Figs?\.?|Figures?|Tables?|图|表)\s*)?(?P<num>S?\d+))",
    re.I,
)
# A Han character may close a compound ("代表 1 种", "发表 1 篇") rather than cite a figure.
CJK_FUNC = set(
    "如见在与和及至到从按据即是为了中里该本各每另同共含给用由被把将而或等之此这那其对向使随也都只就才则并且还再已不较比似像以因若虽但"
    "下述括指举约于"
)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def uncomment_tex(text):
    """Strip TeX comments; an even number of preceding backslashes starts a comment (\\% is literal)."""
    out = []
    for ln in text.splitlines():
        i, cut = 0, None
        while i < len(ln):
            if ln[i] == "%":
                n, j = 0, i - 1
                while j >= 0 and ln[j] == "\\":
                    n += 1
                    j -= 1
                if n % 2 == 0:
                    cut = i
                    break
            i += 1
        out.append(ln[:cut] if cut is not None else ln)
    return "\n".join(out)


def strip_excluded(text, patterns):
    for p in patterns:
        text = re.sub(p, " ", text)
    return text


def clean_for_numbers(text, cfg):
    text = CITE_BRACKET_RE.sub(" ", text.replace("--", "–"))
    return strip_excluded(text, cfg.get("number_exclusions", []))


def decimal_places(tok):
    if "." not in tok:
        return 0
    frac = tok.split(".", 1)[1]
    frac = re.split(r"[eE]", frac)[0]
    return len(frac)


def non_prose_lines(text):
    """Return (original_lineno, line) for non-heading, non-reference lines."""
    out, in_refs, ref_level = [], False, 0
    for lineno, ln in enumerate(text.splitlines(), 1):
        m = re.match(r"^(#{1,6})\s+(.*?)\s*$", ln)
        if m:
            title = m.group(2)
            if re.search(r"references|bibliography|参考文献", title, re.I):
                in_refs, ref_level = True, len(m.group(1))
                continue
            if in_refs and len(m.group(1)) <= ref_level:
                in_refs = False
            continue
        sm = re.match(r"^\s*\\(section|subsection|subsubsection)\*?\{([^}]*)\}", ln)
        if sm:
            if sm.group(1) == "section":
                in_refs = bool(re.search(r"references|bibliography|参考文献", sm.group(2), re.I))
            continue
        if re.match(r"^\s*\\begin\{thebibliography\}", ln):
            in_refs = True
            continue
        if re.match(r"^\s*\\end\{thebibliography\}", ln):
            in_refs = False
            continue
        if in_refs:
            continue
        out.append((lineno, ln))
    return out


def strip_non_prose(text):
    """Drop Markdown/LaTeX headings and the reference section before number scans."""
    return "\n".join(ln for _, ln in non_prose_lines(text))


def load_config(path):
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if not path:
        return cfg
    if not os.path.isfile(path):
        raise ValueError("config not found: %s" % path)
    try:
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
    except (OSError, ValueError) as e:
        raise ValueError("cannot read config %s: %s" % (path, e))
    if not isinstance(user, dict):
        raise ValueError("config must be a JSON object")
    if "placeholders" in user:
        ph = user["placeholders"]
        if not isinstance(ph, list) or any(not isinstance(t, str) or not t.strip() for t in ph):
            raise ValueError("config.placeholders must be a list of non-empty strings")
        cfg["placeholders"] = ph
    excl = user.get("number_exclusions", [])
    if not isinstance(excl, list) or any(not isinstance(p, str) or not p.strip() for p in excl):
        raise ValueError("config.number_exclusions must be a list of non-empty regex strings")
    for p in excl:
        try:
            re.compile(p)
        except re.error as e:
            raise ValueError("bad number_exclusions regex %r: %s" % (p, e))
    cfg["number_exclusions"] = list(DEFAULT_CONFIG["number_exclusions"]) + excl
    return cfg


def registry_values(path):
    raw = set()
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.reader(fh):
            cells = list(row)
            if len(row) > 1:
                cells.append(",".join(row))  # tolerate unquoted thousands separators
            for cell in cells:
                for tok in NUM_RE.findall(str(cell)):
                    try:
                        raw.add(float(tok.replace(",", "")))
                    except ValueError:
                        pass
    return sorted(raw)


def matches_registry(tok, raw_values):
    try:
        v = Decimal(tok.replace(",", ""))
    except InvalidOperation:
        return False
    d = decimal_places(tok)
    q = Decimal(1).scaleb(-d)
    for r in raw_values:
        try:
            rv = Decimal(str(r))
            if rv.quantize(q, rounding=ROUND_HALF_UP) == v:
                return True
            if (rv * 100).quantize(q, rounding=ROUND_HALF_UP) == v:  # percentage presentation
                return True
        except (InvalidOperation, ValueError):
            continue
    return False


def check_registry(prepared_texts, cfg, registry_path, max_examples=8):
    raw = registry_values(registry_path)
    missing = []
    for name, text in prepared_texts:
        for i, ln in non_prose_lines(text):
            clean = clean_for_numbers(ln, cfg)
            for tok in NUM_RE.findall(clean):
                if "." in tok and not matches_registry(tok, raw):
                    missing.append("%s — %s L%d" % (tok, name, i))
    uniq = sorted(set(missing))
    if not missing:
        return ("PASS", "registry", "all decimal tokens in prose match the registry", [])
    return (
        "WARN", "registry",
        "%d decimal tokens in prose not found in the registry (hint, not a verdict)" % len(uniq),
        uniq[:max_examples],
    )


def placeholder_hits(text, term):
    """Boundary-aware for Latin terms (TBDs, Value???, todo are not hits); substring for CJK."""
    if re.search(r"[\u4e00-\u9fff]", term):
        return term in text
    pattern = r"(?<![A-Za-z0-9_])" + r"\s+".join(re.escape(w) for w in term.split()) + r"(?![A-Za-z0-9_])"
    return re.search(pattern, text) is not None


def is_caption_line(s):
    m = CAPTION_HEAD.match(s)
    if not m:
        return False
    tail = s[m.end():]
    stripped = tail.lstrip()
    # explicit caption punctuation after the number/panel (e.g. "Table 1. ...", "**Fig. 2.** ...")
    # a dash followed by a number is a range ("Figs. 1–3 show..."), not caption punctuation
    if re.match(r"^(?:\*{1,2})?\s*(?:[.:：|]|[-–—](?!\s*\d))", stripped):
        return True
    # check body predicates after an optional parenthetical or range: "Figure 1 (top) shows ..."
    probe = re.sub(r"^\([^)]*\)\s*", "", stripped)
    probe = re.sub(r"^[-–—]\s*S?\d+\s*", "", probe)
    if probe and (BODY_VERB.match(probe) or BODY_CJK_STRONG.match(probe)):
        return False
    return True


def cjk_cite_ok(text, start):
    if start <= 0:
        return True
    ch = text[start - 1]
    return not ("\u4e00" <= ch <= "\u9fff") or ch in CJK_FUNC


def kind_key(word, num, supp=False):
    kind = "Table" if re.match(r"(?i)table|表", word) else "Fig."
    num = num.upper()
    if supp and not num.startswith("S"):
        num = "S" + num
    return "%s %s" % (kind, num)


def refs_from_line(line):
    keys = []
    for m in REF_RE.finditer(line):
        if not cjk_cite_ok(line, m.start()):
            continue
        kind = m.group("kind")
        supp = bool(m.group("supp"))
        cur = m.group("num").upper()
        keys.append(kind_key(kind, cur, supp))
        tail = line[m.end():m.end() + 80]
        pos = 0
        while True:
            lm = LIST_TAIL.match(tail[pos:])
            if not lm:
                break
            pos += lm.end()
            if lm.group("rng"):
                end = lm.group("end").upper()
                a, b = re.search(r"(\d+)$", cur), re.search(r"(\d+)$", end)
                if a and b:
                    lo, hi = int(a.group(1)), int(b.group(1))
                    if 0 < hi - lo <= 50:
                        pref = "S" if (cur.startswith("S") or end.startswith("S") or supp) else ""
                        for k in range(lo + 1, hi + 1):
                            keys.append(kind_key(kind, pref + str(k), supp))
                    cur = end
                continue
            num = lm.group("num").upper()
            item_kind = lm.group("kind2") or kind
            item_supp = bool(lm.group("supp2")) if lm.group("kind2") else supp
            if item_supp or cur.startswith("S"):
                if not num.startswith("S"):
                    num = "S" + num
            keys.append(kind_key(item_kind, num, item_supp))
            kind, supp, cur = item_kind, item_supp, num
    return list(dict.fromkeys(keys))


def strip_markdown_images(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\((?:https?://|\.{0,2}/)[^)]*\)", " ", text)
    return text


def markdown_figure_hint(text, extra_text=""):
    """Best-effort Markdown caption/citation hint. WARN only (never FAIL).

    Captions may live in the main text or supplementary text; citations and
    first-citation order come from the main text only.
    """
    captions = {}
    cap_counts = {}
    for ln in (text + "\n" + extra_text).splitlines():
        s = ln.strip()
        if not s:
            continue
        if is_caption_line(s):
            m = CAPTION_HEAD.match(s)
            key = kind_key(m.group("kind"), m.group("num"), bool(m.group("supp")))
            captions.setdefault(key, 0)
            ck = (key, (m.group("panel") or "").strip("() ").lower())
            cap_counts[ck] = cap_counts.get(ck, 0) + 1
    body = strip_markdown_images(text)
    rows = []
    for ln in body.splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith("|"):
            continue
        if is_caption_line(s):
            continue
        rows.extend(refs_from_line(s))
    cited = {}
    for k in rows:
        cited[k] = cited.get(k, 0) + 1
    issues, notes = [], []
    uncaptioned = sorted(k for k in cited if k not in captions)
    if uncaptioned:
        issues.append("cited but no caption: %s" % ", ".join(uncaptioned))
    never = sorted(k for k in captions if k not in cited)
    if never:
        notes.append("captioned but never cited: %s" % ", ".join(never))
    dups = sorted({k for (k, _), v in cap_counts.items() if v > 1})
    if dups:
        notes.append("duplicate caption: %s" % ", ".join(dups))
    for kind in ("Fig.", "Table"):
        order, seen = [], set()
        for k in rows:
            if k.startswith(kind + " ") and " S" not in k and k not in seen:
                seen.add(k)
                order.append(k)
        nums = []
        for k in order:
            m = re.search(r"(\d+)$", k)
            if m:
                nums.append(int(m.group(1)))
        if nums != sorted(nums):
            issues.append("%s first-cited order: %s" % (kind, "→".join(map(str, nums))))
    return captions, cited, issues, notes


def diagnostics(text, cfg, max_examples=5):
    """Optional style statistics. INFO only; never part of pass/fail."""
    prose = strip_non_prose(text)
    words = re.findall(r"[A-Za-z0-9]+(?:[.'’\-][A-Za-z0-9]+)*|[\u4e00-\u9fff]", prose)
    nums = NUM_RE.findall(clean_for_numbers(prose, cfg))
    sents = [s.strip() for s in re.split(r"(?<=[。！？])|(?<=[.!?])\s+", prose) if s.strip()]
    lens = [len(re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", s)) for s in sents] or [0]
    out = []
    if words:
        out.append("numbers/1000 words: %.1f" % (len(nums) * 1000.0 / len(words)))
    out.append("sentences: %d, mean words %.1f, max %d, >35w %d" % (
        len(sents), sum(lens) / len(lens), max(lens), sum(1 for x in lens if x > 35)))
    seen = {}
    for s in sents:
        key = re.sub(r"\s+", " ", s.lower())
        if len(re.findall(r"[A-Za-z]+|[\u4e00-\u9fff]", key)) >= 8:
            seen[key] = seen.get(key, 0) + 1
    dup = [k for k, v in seen.items() if v > 1]
    out.append("duplicate sentences (>=8 words): %d" % len(dup))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manuscript")
    ap.add_argument("--supp", action="append", default=[], help="supplementary file (repeatable; default: none)")
    ap.add_argument("--registry", help="number registry CSV")
    ap.add_argument("--config", help="optional JSON config (placeholders, number_exclusions)")
    ap.add_argument("--outline", action="store_true", help="outline mode: placeholders allowed; skip registry/figure checks")
    ap.add_argument("--diagnostics", action="store_true", help="print style statistics as INFO only")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-examples", type=int, default=8)
    ap.add_argument("--partial", action="store_true", help=argparse.SUPPRESS)  # deprecated no-op
    a = ap.parse_args(argv)

    for label, path in [("manuscript", a.manuscript)] + [("supp", p) for p in a.supp] + [
        ("registry", a.registry), ("config", a.config)
    ]:
        if path is None:
            continue
        if path == "":
            ap.error("%s path is empty" % label)
        if not os.path.exists(path):
            ap.error("%s not found: %s" % (label, path))
        if not os.path.isfile(path):
            ap.error("%s is not a file: %s" % (label, path))
    try:
        cfg = load_config(a.config)
    except ValueError as e:
        ap.error(str(e))
    if a.registry:
        try:
            registry_values(a.registry)
        except (OSError, csv.Error) as e:
            ap.error("cannot read registry %s: %s" % (a.registry, e))

    def load_text(path):
        try:
            t = read(path)
        except OSError as e:
            ap.error("cannot read %s: %s" % (path, e))
        return uncomment_tex(t) if path.lower().endswith((".tex", ".sty")) else t

    text = load_text(a.manuscript)
    supp_texts = [load_text(p) for p in a.supp]
    items = []

    def add(status, name, summary, examples=()):
        items.append({"status": status, "name": name, "summary": summary,
                      "examples": list(examples)[: a.max_examples]})
        # keep both keys for backwards compatibility with old consumers
        items[-1]["check"] = name

    if a.outline:
        add("INFO", "outline", "outline mode: placeholders and unregistered numbers are allowed")
    else:
        ph = []
        for term in cfg["placeholders"]:
            for fname, ftext in [("manuscript", text)] + [("supp", t) for t in supp_texts]:
                for i, ln in enumerate(ftext.splitlines(), 1):
                    if placeholder_hits(ln, term):
                        ph.append("%s — %s L%d" % (term, fname, i))
        add("FAIL" if ph else "PASS", "placeholders",
            ("%d hits" % len(ph)) if ph else "0 hits", ph)

        if a.registry:
            texts = [("manuscript", text)] + [("supp", t) for t in supp_texts]
            status, name, summary, ex = check_registry(texts, cfg, a.registry, a.max_examples)
            add(status, name, summary, ex)

        if not a.manuscript.lower().endswith((".tex", ".sty")):
            captions, cited, issues, notes = markdown_figure_hint(text, "\n".join(supp_texts))
            summary = "%d captions, %d citations" % (len(captions), len(cited))
            if notes:
                summary += " — " + "; ".join(notes)
            if issues:
                add("WARN", "figure_refs", summary + " — " + "; ".join(issues))
            elif notes:
                add("WARN", "figure_refs", summary)
            else:
                add("PASS", "figure_refs", summary)

    if a.diagnostics:
        for line in diagnostics(text, cfg):
            add("INFO", "diagnostics", line)

    if a.json:
        print(json.dumps(items, ensure_ascii=False, indent=1))
    else:
        for it in items:
            print("[%s] %s: %s" % (it["status"], it["name"], it["summary"]))
            for ex in it["examples"]:
                print("        · " + ex)
    return 1 if any(it["status"] == "FAIL" for it in items) else 0


if __name__ == "__main__":
    sys.exit(main())
