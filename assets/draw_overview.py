#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plain-language overview of the two skills (research-swarm + manuscript-swarm) for first-time readers.

Three stacked panels: what this is and what it does on its own; five project groups (who works, what they
hand over, where the client steps in); the nine safeguards; how a round runs.
One layout, two outputs per language: a high-resolution PNG (Pillow) and an SVG (vector, for READMEs).
Usage:  python3 draw_overview.py [zh|en]   (default: both)
"""
import math
import os
import re
import sys
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont

S = 2                      # supersampling factor for the PNG
W = 1500                   # logical canvas width; the height follows the content
IMG_H = 3300               # upper bound of the logical height
FONT_DIR = "/usr/share/fonts/opentype/noto"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# Nature Publishing Group (NPG) palette
RED, CYAN, GREEN, NAVY = "#E64B35", "#4DBBD5", "#00A087", "#3C5488"
BROWN, TAN, SALMON, BLUE = "#7E6148", "#B09C85", "#F39B7F", "#8491B4"
INK, INK2, WHITE, LINE = "#1F1F1F", "#555555", "#FFFFFF", "#D5DAE3"
RS_BG, MS_BG = "#F2F4F9", "#EEF7F5"

SEP = "/"
STYLES = {}


def style(color, weight, size):
    STYLES[(color, weight, size)] = (color, weight, size)
    return (color, weight, size)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, IMG_H * S), WHITE)      # tall scratch canvas, cropped on save
        self.d = ImageDraw.Draw(self.img)
        self.svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="__H__" viewBox="0 0 %d __H__" '
                    'font-family="Noto Sans CJK SC,Noto Sans SC,Source Han Sans SC,PingFang SC,Hiragino Sans GB,'
                    'Microsoft YaHei,Arial,sans-serif">' % (W, W), '__BG__']
        self._fonts = {}

    def f(self, weight, size):
        key = (weight, size)
        if key not in self._fonts:
            self._fonts[key] = ImageFont.truetype(os.path.join(FONT_DIR, f"NotoSansCJK-{weight}.ttc"),
                                                  int(round(size * S)), index=2)   # index 2 = SC face
        return self._fonts[key]

    def tw(self, s, size, weight="Regular"):
        return self.d.textlength(s, font=self.f(weight, size)) / S

    # ---- primitives -------------------------------------------------------
    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, width=1.2):
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill,
                                 outline=outline, width=int(round(width * S)) if outline else 0)
        stroke = f' stroke="{outline}" stroke-width="{width}"' if outline else ""
        self.svg.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="{r}" '
                        f'fill="{fill or "none"}"{stroke}/>')

    def rect(self, x0, y0, x1, y1, fill):
        self.d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=fill)
        self.svg.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="{fill}"/>')

    def polygon(self, pts, fill, outline=None, width=1.2):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=fill,
                       outline=outline, width=int(round(width * S)) if outline else 0)
        p = " ".join(f"{x},{y}" for x, y in pts)
        stroke = f' stroke="{outline}" stroke-width="{width}" stroke-linejoin="round"' if outline else ""
        self.svg.append(f'<polygon points="{p}" fill="{fill or "none"}"{stroke}/>')

    def line(self, x0, y0, x1, y1, color, width=1.5):
        self.d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=color, width=int(round(width * S)))
        self.svg.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{color}" '
                        f'stroke-width="{width}" stroke-linecap="round"/>')

    def text(self, x, y, s, size, color, weight="Regular", align="center"):
        """y = baseline. align: center | left | right"""
        f = self.f(weight, size)
        anchor = {"center": "ms", "left": "ls", "right": "rs"}[align]
        self.d.text((x * S, y * S), s, font=f, fill=color, anchor=anchor)
        ta = {"center": "middle", "left": "start", "right": "end"}[align]
        fw = {"Regular": 400, "Medium": 500, "Bold": 700}[weight]
        self.svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{fw}" fill="{color}" '
                        f'text-anchor="{ta}">{escape(s)}</text>')

    def diamond(self, cx, cy, r, filled, color=RED):
        pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
        if filled:
            self.polygon(pts, fill=color)
        else:
            self.polygon(pts, fill=WHITE, outline=color, width=1.4)

    def arrow(self, x, y0, y1, color, width=1.8, head=9):
        self.line(x, y0, x, y1 - head, color, width)
        self.polygon([(x, y1), (x - head * 0.5, y1 - head), (x + head * 0.5, y1 - head)], fill=color)

    # ---- output -----------------------------------------------------------
    def save(self, stem, height):
        png = os.path.join(OUT_DIR, stem + ".png")
        self.img = self.img.crop((0, 0, W * S, height * S))
        self.img.save(png, dpi=(300, 300), optimize=True)
        svg = "\n".join(self.svg).replace("__H__", str(height)).replace(
            "__BG__", f'<rect width="{W}" height="{height}" fill="{WHITE}"/>')
        with open(os.path.join(OUT_DIR, stem + ".svg"), "w", encoding="utf-8") as fh:
            fh.write(svg + "\n</svg>")
        return png


# ---------------------------------------------------------------- text layout
def is_cjk(ch):
    o = ord(ch)
    return 0x2E80 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF or 0xFF00 <= o <= 0xFFEF


NO_START = set("，。；：、）】》」』”！？’,.;:!?)]}·+→×–-/")     # never begins a line
NO_END = set("（【《「『“‘([{")                                 # never ends a line
SEP_RUN = re.compile(r"\s*[/·+→×–-]\s*")


def tokens(spans):
    """Wrap tokens: one per CJK character, one per Latin word; "A / B" stays together;
    closing punctuation sticks to the previous token, opening punctuation to the next."""
    raw = []
    for text, st in spans:
        buf = ""
        for ch in text:
            if is_cjk(ch):
                if buf:
                    raw.append((buf, st))
                    buf = ""
                raw.append((ch, st))
            elif ch.isspace():
                buf += ch
                raw.append((buf, st))
                buf = ""
            else:
                buf += ch
        if buf:
            raw.append((buf, st))
    pre, i = [], 0
    while i < len(raw):                                   # " / " after a space is one separator run
        t, st = raw[i]
        if t.isspace() and i + 1 < len(raw) and SEP_RUN.fullmatch(raw[i + 1][0]):
            pre.append((t + raw[i + 1][0], st))
            i += 2
        else:
            pre.append((t, st))
            i += 1
    out, i = [], 0
    while i < len(pre):                                   # a separator run binds its two neighbours
        t, st = pre[i]
        if out and SEP_RUN.fullmatch(t) and i + 1 < len(pre):
            pt, pst = out.pop()
            out.append((pt + t + pre[i + 1][0], pst))
            i += 2
            continue
        out.append((t, st))
        i += 1
    merged = []
    for t, st in out:
        if merged and t[0] in NO_START:
            merged[-1] = (merged[-1][0] + t, merged[-1][1])
        elif merged and merged[-1][0][-1] in NO_END:
            merged[-1] = (merged[-1][0] + t, merged[-1][1])
        else:
            merged.append((t, st))
    return merged


def wrap(c, spans, maxw):
    """Greedy line breaking over mixed CJK / Latin spans -> list of lines, each a list of (text, style)."""
    lines, cur, w = [], [], 0.0
    for t, st in tokens(spans):
        if t.isspace():
            continue
        tw = c.tw(t, st[2], st[1])
        if cur and w + tw > maxw:
            lines.append(cur)
            cur, w = [], 0.0
            t = t.lstrip()
            tw = c.tw(t, st[2], st[1])
        cur.append((t, st))
        w += tw
    if cur:
        lines.append(cur)
    return lines or [[]]


def draw_line(c, x, y, line, lead=""):
    """Draw one wrapped line left-aligned, merging runs of equal style into single text nodes."""
    if lead:
        c.text(x, y, lead, line[0][0][2], line[0][0][0], "Regular", "left")
        x += c.tw(lead, line[0][0][2])
    run, rst = "", None
    for t, st in line:
        if st != rst and run:
            c.text(x, y, run, rst[2], rst[0], rst[1], "left")
            x += c.tw(run, rst[2], rst[1])
            run = ""
        run += t
        rst = st
    if run:
        c.text(x, y, run, rst[2], rst[0], rst[1], "left")


def block(c, x, y, spans, maxw, lh, lead=""):
    ls = wrap(c, spans, maxw - (c.tw(lead, spans[0][1][2]) if lead else 0))
    for ln in ls:
        draw_line(c, x, y, ln, lead)
        y += lh
        lead = " " * len(lead)
    return y, len(ls)


# ---------------------------------------------------------------- content
ZH = dict(
    title="一支随叫随到的 AI 研究团队",
    subtitle="你说一个研究方向，一队智能体专家像实验室一样分头干活，从查文献一路做到论文和开源仓库，全程自动推进；你只在关键节点拍板。",
    chain_label="全自动一条龙：",
    chain=["查文献", "想选题", "定方案", "跑实验", "写论文", "改稿", "打包开源"],
    tiles=[("5", "个项目组", "像实验室一样分工，成果逐组交接"),
           ("22", "类专家角色", "一次完整流程累计有几十个智能体上场"),
           ("6", "个拍板节点", "其余全自动；每个节点都备好事实和选项")],
    a_title="五个项目组：谁干活、交出什么、哪里需要你",
    legend="左侧色条 = 归属哪个 skill      ◆ = 需要你拍板（◆ 下共 6 条决定）      ◇ = 需要你到场（提供信息或过目；过目可事先授权放行）",
    rs="research-swarm（①–③）", ms="manuscript-swarm（④–⑤）",
    out_label="交出", coordinator="总调度（主控）贯穿全程：拆活、派活、收结果、写存档，把该你拍板的事连事实带选项交给你。",
    groups=[
        dict(num="①", name="调研组", code="P0–P5", color=NAVY, skill="rs",
             line="摸清这个方向：别人做到了哪一步、有哪些公开数据、还有什么没人做",
             roles=[("文献综述员（分三路）", "方法怎么做 / 临床证据 / 数据论文"),
                    ("数据侦探 ×3", "盘点公开数据集，逐个核实规模、许可、能不能用"),
                    ("点子手 ×3", "按三个主题方向各出一批选题"),
                    ("三位评分专家", "临床、方法学、投稿策略各一位，给每个选题打分排序"),
                    ("查新员（每个候选选题一位）", "逐个查“有没有人已经做过”")],
             out=["排好序的选题清单", "每个选题的查新报告", "核实过的数据集卡片"],
             you=[("你提供", "hollow", ["填一次目标表；接受一次", "“你手上有什么数据”的访谈"]),
                  ("你拍板", "filled", ["选出候选选题", "决定继续 / 转向 / 放弃"])]),
        dict(num="②", name="规划方案组", code="P6–P7 · 实验计划", color=BROWN, skill="rs",
             line="把选中的选题写成能直接开工的研究方案和实验计划",
             roles=[("方案设计师", "题目、核心主张、方法、数据、实验清单、失败了的退路"),
                    ("方案审稿人 ×2", "方法学一位、临床一位，背靠背审到只剩小意见"),
                    ("竞对情报员", "有没有团队快做出来了，要不要抢时间"),
                    ("实验计划员", "里程碑、验收标准、不能碰的红线")],
             out=["研究方案", "实验计划", "开工指令（附方案承诺对照表）"],
             you=[("你拍板", "filled", ["立项：定哪个方案上", "批准开工"])]),
        dict(num="③", name="实验组", code="阶段执行包 → 门二", color=CYAN, skill="rs",
             line="搭管线、跑实验；开跑前审代码，跑完后核数字",
             roles=[("执行工程师", "下载数据、搭管线、训练、评测、写实验日志；结果不理想时跑一组便宜的诊断实验"),
                    ("代码审查员 ×2", "开跑前查数据读得对不对、有没有数据泄漏"),
                    ("结果复核员 ×2", "跑完后从日志把每个数字重算一遍")],
             out=["冻结的结果", "数字登记册（论文数字的唯一来源，附冻结来源清单）", "论文红线 + 事实出处表"],
             you=[("你过目", "hollow", ["每个里程碑完成后看一眼；", "有待决事项才需要你裁决"])]),
        dict(num="④", name="整理结果与写稿组", code="MS-1–MS5", color=GREEN, skill="ms",
             line="先定主线与读者任务再动笔：图表先行、写作、目标期刊读者盲读、核引用，最后打包投稿与开源",
             roles=[("主线与叙事", "基于冻结结果组织叙事候选，由你选主线与期刊；定下目标读者要做的决定"),
                    ("图表设计师", "先出图再写字；图号按正文引用顺序排；数据可追溯到登记册"),
                    ("论文写手", "按主线写；数字只从登记册取；正文自足，不堆定义/逻辑词"),
                    ("独立评审（按风险派）", "分别看叙事/结构、主张/事实；人数与方式由主控决定"),
                    ("目标期刊读者（MS2-R 盲读）", "只读正文/PDF，带真实阅读任务；报阅读体验，不当审稿人"),
                    ("引用核对员", "逐条核 DOI，回原文核说法；抽查比例按风险定"),
                    ("投稿包与开源仓检查", "按期刊/发布要求过清单；你批准后才投稿/推送")],
             out=["可投稿的论文", "投稿包（含声明、cover letter）", "可再生的开源仓库"],
             you=[("你拍板", "filled", ["选主线与期刊", "批准投稿与开源"])]),
        dict(num="⑤", name="修正组", code="修改回路 · MS5", color=RED, skill="ms",
             line="审稿意见、你的修改意见、新补的实验，都从这里回到流程里",
             roles=[("修订主管", "先查哪些主张受影响，再决定回到哪一步；不许只换词不换框架"),
                    ("执行工程师（按“委托单”补实验）", "新数字先进登记册，再进稿"),
                    ("复盘员", "项目结束后把这次的经验写回流程，下次更顺")],
             out=["修订稿", "复盘报告（写回 skill 的改进提案）"],
             you=[], note="故事线被新结果推翻 → 回到 ④ 重新选"),
    ],
    b_title="靠什么防止出错：九道保险",
    cards=[
        ("关键产物由独立评审把关", "评审按风险派：实验/代码门保留双人背靠背；写作阶段由独立评审 + 目标期刊读者盲读判定可读性。人数与轮次由主控定，不收敛就交给你裁决。"),
        ("实验前后两道强制审核", "开跑前两位审查员审代码，跑完后两位复核员从日志重算数字。任何理由都不能跳过。"),
        ("先核实事实，再设计方法", "数据集有多少病例、哪年发表、许可能不能用，都查原始出处；查不到的标“待核实”，不许进方案。"),
        ("数字不许手抄", "论文、图、表里的每个结果数字，都来自脚本生成的数字登记册，并记下来源文件和校验值。"),
        ("参考文献对照表", "每条引用登记一行，逐字段核对 DOI；还要回原文核对“它是不是真这么写过”。对不上不许投。"),
        ("机器只查确定性事实", "占位符、登记册数字、图表引用等可机器核对的项；可读性由目标期刊读者盲读判定，不靠词表或阈值。"),
        ("说“做完了”要拿证据", "任何“完成 / 通过”都要附可复跑的检查脚本输出；评审员只能看、不能改；会话过期必须重审。"),
        ("本地归档，随时续工", "计划、日志、评审记录、冻结文件都带编号和校验值，存进你电脑上的项目文件夹。换会话、换机器，读上一份存档就能接着干。"),
        ("开源仓库从干净目录重建", "不直接打包工作目录；自动扫密钥、缓存、本机路径；论文里的数字能用仓库脚本重新算出来；你批准后才推送。"),
    ],
    c_title="怎么运转：每一轮都一样",
    chevrons=["① 读上一轮存档", "② 分头干活", "③ 过评审/读者门", "④ 写存档", "⑤ 该你拍板的交给你"],
    c_note="全程归档在你电脑上的工作文件夹（调研夹 / 实验仓 / 稿件目录），每份阶段执行包都先核对里面的 AGENTS.md（记着项目规矩的文件）是否在位；开源发布仓由干净目录构建，不放入内部纪律文件。",
)

EN = dict(
    title="An on-call AI research team",
    subtitle="Name a research direction and a crew of agent experts works like a lab, carrying it from the literature survey to the paper and the public repository. You only decide at a few key points.",
    chain_label="Runs end to end:",
    chain=["Survey", "Ideas", "Plan", "Experiments", "Write", "Revise", "Release"],
    tiles=[("5", "project groups", "divided like a lab; each hands its results to the next"),
           ("22", "expert roles", "dozens of agents take part over a full run"),
           ("6", "decision points", "everything else runs itself; facts and options are prepared for you")],
    a_title="Five project groups: who works, what they hand over, where you step in",
    legend="color bar = owning skill      ◆ = your decision (6 decisions listed under the ◆ marks)      ◇ = your input or sign-off (sign-off can be pre-authorized)",
    rs="research-swarm (①–③)", ms="manuscript-swarm (④–⑤)",
    out_label="Hands over", coordinator="One coordinator (the orchestrator) runs throughout: splits the work, dispatches, collects, archives, and brings you each decision with its facts and options.",
    groups=[
        dict(num="①", name="Survey", code="P0–P5", color=NAVY, skill="rs",
             line="Map the field: what has been done, which public data exist, what nobody has done yet",
             roles=[("Literature reviewers (three tracks)", "methods / clinical evidence / data papers"),
                    ("Data detectives ×3", "inventory public datasets; verify size, license and usability one by one"),
                    ("Idea generators ×3", "each covers one theme and drafts a batch of ideas"),
                    ("Three scoring experts", "clinician, methodologist, submission strategist — score and rank every idea"),
                    ("Novelty checkers (one per shortlisted idea)", "has someone already done it?")],
             out=["a ranked shortlist", "a novelty report per idea", "verified dataset cards"],
             you=[("You provide", "hollow", ["a one-page goal form; a short interview on any private data you hold"]),
                  ("You decide", "filled", ["pick the shortlist", "continue / pivot / drop"])]),
        dict(num="②", name="Planning", code="P6–P7 · experiment plan", color=BROWN, skill="rs",
             line="Turn the chosen idea into a research plan and an experiment plan that are ready to start",
             roles=[("Plan designer", "title, core claim, method, data, experiment list, fallback if it fails"),
                    ("Plan reviewers ×2", "one methodologist, one clinician; review blind until only minor issues remain"),
                    ("Competitor scout", "is another team about to publish? does time matter?"),
                    ("Experiment planner", "milestones, acceptance criteria, red lines")],
             out=["the research plan", "the experiment plan", "the kick-off order (with a plan-vs-order diff table)"],
             you=[("You decide", "filled", ["commit: which plan goes ahead", "approve the start"])]),
        dict(num="③", name="Experiments", code="phase packages → Gate 2", color=CYAN, skill="rs",
             line="Build the pipeline and run; code is reviewed before the run, numbers re-checked after",
             roles=[("Run engineer", "download data, build, train, evaluate, keep the log; run cheap diagnostics when a result disappoints"),
                    ("Code reviewers ×2", "before the run: is the data read correctly, is anything leaking?"),
                    ("Result checkers ×2", "after the run: recompute every number from the logs")],
             out=["frozen results", "number registry (single source for every number in the paper; comes with the frozen-source list)", "paper red lines + fact sources"],
             you=[("You sign off", "hollow", ["a glance at each finished milestone;", "you decide only if something is pending"])]),
        dict(num="④", name="Results & writing", code="MS-1–MS5", color=GREEN, skill="ms",
             line="Mainline first: figures, text, reader gate, citations, submission, release",
             roles=[("Mainline & narrative", "propose storylines from frozen results; you pick the mainline and journal; define the reader's real task"),
                    ("Figure designers", "figures before text; numbered in order of first citation; data traced to the registry"),
                    ("Writer", "writes the mainline; numbers only from the registry; self-contained prose; no term/logic piles"),
                    ("Independent reviewers (risk-based)", "narrative/structure and claims/facts perspectives; count and format decided by the lead"),
                    ("Target-journal readers (MS2-R blind)", "read the main text/PDF only, with a real task; report reading experience, not a reviewer checklist"),
                    ("Citation checkers", "verify each DOI and what the original really says; spot-check share by risk"),
                    ("Submission and release checks", "run journal/release checklists; you approve before submission or push")],
             out=["a submittable manuscript", "the submission package (declarations, cover letter)", "a reproducible public repository"],
             you=[("You decide", "filled", ["pick the mainline and the journal", "approve submission and release"])]),
        dict(num="⑤", name="Revision", code="revision loop · MS5", color=RED, skill="ms",
             line="Reviewer comments, your edits and new experiments re-enter the flow here",
             roles=[("Revision lead", "finds which claims are affected and which step to return to; never a mere word swap"),
                    ("Run engineer (commissioned runs)", "new numbers enter the registry before the text"),
                    ("Retrospective writer", "after the project, feeds the lessons back into the process")],
             out=["the revised manuscript", "a retrospective (a change proposal for the skill)"],
             you=[], note="a storyline overturned by new results → back to ④ to choose again"),
    ],
    b_title="What keeps it from going wrong: nine safeguards",
    cards=[
        ("Key artifacts get independent review", "Review scales with risk: the experiment/code gates keep two blind reviewers; writing uses independent reviewers plus a blind target-journal reader gate. Lead sets counts and rounds; unresolved issues come to you."),
        ("Two mandatory gates around every experiment", "Two reviewers check the code before the run; two re-derive the numbers from the logs afterwards. No excuse skips them."),
        ("Facts before methods", "How many patients, where published, what the license allows — checked at the source. Anything unverifiable is marked and kept out of the plan."),
        ("No hand-copied numbers", "Every result number in the text, figures and tables comes from a script-generated number registry with source files and checksums."),
        ("A reference cross-check table", "One row per citation, every field checked against the DOI; the original is also checked for what it really says. Unverified means no submission."),
        ("Machines check facts only", "Placeholders, registry numbers and figure citations — deterministic checks. Readability is judged by a fresh target-journal reader, not by word lists or thresholds."),
        ("\"Done\" needs evidence", "Any \"done / passed\" claim carries the output of a re-runnable check script; reviewers read but never write; expired reviews are redone."),
        ("Local archive, resume anywhere", "Plans, logs, reviews and frozen files carry IDs and checksums in folders on your machine. A new session or a new machine resumes from the last saved package."),
        ("Public repo rebuilt from a clean tree", "Never zip the working folder; secrets, caches and local paths are scanned out; paper numbers can be regenerated from the repo; you approve the push."),
    ],
    c_title="How it runs: every round is the same",
    chevrons=["① Read the last saved package", "② Work in parallel", "③ Pass review / reader gate",
              "④ Write the archive", "⑤ Bring the decisions to you"],
    c_note="Everything is archived in your working folders — survey, experiments, manuscript — each checked every round for its AGENTS.md, the file that holds the project's rules; the public repo is built from a clean tree and never carries internal discipline files.",
)


# ---------------------------------------------------------------- drawing
def header(c, T):
    c.text(48, 62, T["title"], 33, INK, "Bold", "left")
    y, _ = block(c, 48, 98, [(T["subtitle"], style(INK2, "Regular", 18))], 1404, 25)
    top = y + 22
    # "what it does end to end" chevrons
    c.text(48, top + 27, T["chain_label"], 17, INK, "Bold", "left")
    chips = T["chain"]
    x0, x1, gap = 232, 1452, 24
    w = (x1 - x0 - (len(chips) - 1) * gap) / len(chips)
    tip, h = 15, 40
    for i, t in enumerate(chips):
        a = x0 + i * (w + gap)
        pts = [(a, top), (a + w - tip, top), (a + w, top + h / 2), (a + w - tip, top + h), (a, top + h)]
        if i:
            pts.append((a + tip, top + h / 2))
        c.polygon(pts, fill=NAVY if i < 4 else GREEN)
        c.text(a + w / 2 + 5, top + h / 2 + 6, t, 16.5, WHITE, "Medium")
    top += h + 22
    th = 96
    gap, x0, x1 = 20, 48, 1452
    w = (x1 - x0 - 2 * gap) / 3
    for i, (num, unit, cap) in enumerate(T["tiles"]):
        a = x0 + i * (w + gap)
        c.rrect(a, top, a + w, top + th, 9, RS_BG if i < 2 else MS_BG)
        nw = c.tw(num, 36, "Bold")
        c.text(a + 22, top + 58, num, 36, [NAVY, GREEN, RED][i], "Bold", "left")
        c.text(a + 22 + nw + 12, top + 56, unit, 19, INK, "Bold", "left")
        c.text(a + 22, top + 84, cap, 15, INK2, "Regular", "left")
    return top + th


def panel_title(c, y, letter, title, right=None):
    c.text(48, y, letter, 19, INK, "Bold", "left")
    c.text(72, y, title, 20, INK, "Bold", "left")
    if right:
        c.text(1452, y, right, 14, INK2, "Regular", "right")


def group_panel(c, T, y0):
    y = y0 + 40
    X0, X1 = 100, 1452
    LX0, LX1 = 122, 984
    RX0, RX1 = 1012, 1436
    RH, OUT, YOU = 26, 23, 23
    tops, bots = [], []
    for i, g in enumerate(T["groups"]):
        name_col, desc_col = style(g["color"], "Medium", 16), style(INK, "Regular", 16)
        role_lines = []
        for rn, rd in g["roles"]:
            ls = wrap(c, [("•  ", name_col), (rn, name_col), ("：" if T is ZH else ": ", desc_col), (rd, desc_col)], LX1 - LX0)
            role_lines.append(ls)
        out_lines = wrap(c, [("•  ", desc_col)] * 0 + [(ln, desc_col) for ln in []], 1)
        out_lines = []                                   # one wrapped block per handed-over item
        for ln in g["out"]:
            out_lines.append(wrap(c, [("•  ", style(g["color"], "Medium", 16)), (ln, style(INK, "Regular", 16))], RX1 - RX0))
        you_blocks = []
        for lab, kind, lns in g["you"]:
            body = []
            for ln in lns:
                body += wrap(c, [(ln, style(INK, "Regular", 16))], RX1 - RX0 - 18)
            you_blocks.append((lab, kind, body))
        note_lines = wrap(c, [(g["note"], style(INK2, "Regular", 15))], RX1 - RX0) if g.get("note") else []

        left_h = 50 + sum(len(l) for l in role_lines) * RH + 16
        right_h = 24 + 20 + sum(len(ls) for ls in out_lines) * OUT + 10 + sum(20 + len(b[2]) * YOU + 6 for b in you_blocks) \
            + (len(note_lines) * 20 + 4 if note_lines else 0) + 8
        h = max(left_h, right_h)
        tops.append(y)
        c.rrect(X0, y, X1, y + h, 8, WHITE, g["color"], 1.5)
        # header pill + one-liner + stage codes
        pt = g["num"] + " " + g["name"]
        pw = c.tw(pt, 18, "Bold")
        c.rrect(X0 + 16, y + 13, X0 + 16 + pw + 26, y + 41, 14, g["color"])
        c.text(X0 + 29, y + 34, pt, 18, WHITE, "Bold", "left")
        code = g["code"]
        cw = c.tw(code, 14.5)
        tl = wrap(c, [(g["line"], style(INK, "Regular", 17))], X1 - 24 - (X0 + 16 + pw + 44) - cw - 24)
        assert len(tl) == 1, ("group one-liner must fit one line", g["name"])
        draw_line(c, X0 + 16 + pw + 44, y + 33, tl[0])
        c.text(X1 - 22, y + 34, code, 14.5, INK2, "Regular", "right")
        # roles
        yy = y + 50 + 19
        for ls in role_lines:
            for k, ln in enumerate(ls):
                draw_line(c, LX0 + (20 if k else 0), yy, ln)        # hanging indent under the bullet
                yy += RH
        c.line(RX0 - 16, y + 54, RX0 - 16, y + h - 14, LINE, 1.0)
        # hands over
        yy = y + 50
        c.text(RX0, yy, T["out_label"], 14.5, g["color"], "Bold", "left")
        yy += 20
        for ls in out_lines:
            for k, ln in enumerate(ls):
                draw_line(c, RX0 + (15 if k else 0), yy, ln)
                yy += OUT
        yy += 10
        for lab, kind, body in you_blocks:
            c.diamond(RX0 + 6, yy - 5, 6.5, kind == "filled")
            c.text(RX0 + 20, yy, lab, 14.5, RED, "Bold", "left")
            yy += 20
            for ln in body:
                draw_line(c, RX0 + 18, yy, ln)
                yy += YOU
            yy += 6
        for ln in note_lines:
            draw_line(c, RX0, yy, ln)
            yy += 20
        bots.append(y + h)
        y += h + (44 if i < len(T["groups"]) - 1 else 0)
    # skill bars and connectors
    n = len(T["groups"])
    for i, g in enumerate(T["groups"]):
        col = NAVY if g["skill"] == "rs" else GREEN
        nxt = T["groups"][i + 1]["skill"] if i + 1 < n else g["skill"]
        if i + 1 < n:
            c.arrow(82, bots[i] + 2, tops[i + 1] - 2, NAVY if nxt == "rs" else GREEN)
        if i == 0 or T["groups"][i - 1]["skill"] != g["skill"]:
            j = i
            while j + 1 < n and T["groups"][j + 1]["skill"] == g["skill"]:
                j += 1
            c.rect(52, tops[i], 60, bots[j], col)
    # legend of ownership + coordinator note
    yx = bots[-1] + 30
    c.text(100, yx, T["coordinator"], 15.5, INK2, "Regular", "left")
    return yx + 22


def cards_panel(c, T, y0):
    y = y0 + 46
    gap, x0, x1 = 18, 48, 1452
    w = (x1 - x0 - 2 * gap) / 3
    acc = [RED, NAVY, GREEN, CYAN, BROWN, SALMON, BLUE, "#E64B35", "#00A087"]
    rows = [T["cards"][0:3], T["cards"][3:6], T["cards"][6:9]]
    for r, row in enumerate(rows):
        laid = []
        for t, body in row:
            tl = wrap(c, [(t, style(INK, "Bold", 17.5))], w - 72)      # a title may wrap; the body starts below it
            ls = wrap(c, [(body, style(INK, "Regular", 16))], w - 62)
            laid.append((tl, ls))
        h = max(len(tl) * 22 + 34 + len(ls) * 24 for tl, ls in laid) + 36
        for k, (t, body) in enumerate(row):
            i = r * 3 + k
            a = x0 + k * (w + gap)
            c.rrect(a, y, a + w, y + h, 8, WHITE, LINE, 1.2)
            c.rect(a, y, a + w, y + 5, acc[i])
            c.rrect(a + 16, y + 20, a + 44, y + 48, 14, acc[i])
            c.text(a + 30, y + 40, str(i + 1), 16, WHITE, "Bold")
            yy = y + 40
            for ln in laid[k][0]:
                draw_line(c, a + 56, yy, ln)
                yy += 22
            yy = y + 40 + (len(laid[k][0]) - 1) * 22 + 34
            for ln in laid[k][1]:
                draw_line(c, a + 18, yy, ln)
                yy += 24
        y += h + 16
    return y - 16 + 14


def cadence_panel(c, T, y0, height_for):
    y = y0 + 46
    s = T["chevrons"]
    gap, x0, x1 = 10, 48, 1452
    w = (x1 - x0 - (len(s) - 1) * gap) / len(s)
    tip, h = 16, 46
    for i, t in enumerate(s):
        a = x0 + i * (w + gap)
        pts = [(a, y), (a + w - tip, y), (a + w, y + h / 2), (a + w - tip, y + h), (a, y + h)]
        if i:
            pts.append((a + tip, y + h / 2))
        c.polygon(pts, fill=TAN if i == len(s) - 1 else "#DCE3EE")
        c.text(a + w / 2 + 4, y + h / 2 + 6, t, 15.5, INK, "Medium")
    y += h + 30
    y, _ = block(c, 48, y, [(T["c_note"], style(INK2, "Regular", 15.5))], 1404, 22)
    return y + 14


def draw(T):
    c = Canvas()
    y = header(c, T)
    y += 34
    panel_title(c, y, "a", T["a_title"])
    # ownership legend sits right-aligned on the panel title row, drawn as two colored squares + names
    ms_w = c.tw(T["ms"], 15)
    rs_w = c.tw(T["rs"], 15)
    x_rs = 1452 - ms_w - 26 - 16 - rs_w
    c.rect(x_rs - 18, y - 10, x_rs - 6, y + 2, NAVY)
    c.text(x_rs, y, T["rs"], 15, INK2, "Regular", "left")
    x_ms = 1452 - ms_w
    c.rect(x_ms - 18, y - 10, x_ms - 6, y + 2, GREEN)
    c.text(x_ms, y, T["ms"], 15, INK2, "Regular", "left")
    c.text(48, y + 26, T["legend"], 15, INK2, "Regular", "left")
    y = group_panel(c, T, y + 34)
    y += 26
    panel_title(c, y, "b", T["b_title"])
    y = cards_panel(c, T, y)
    y += 22
    panel_title(c, y, "c", T["c_title"])
    y = cadence_panel(c, T, y, None)
    return c, int(math.ceil(y + 18))


if __name__ == "__main__":
    langs = sys.argv[1:] or ["zh", "en"]
    for lang in langs:
        c, h = draw({"zh": ZH, "en": EN}[lang])
        out = c.save(f"pipeline_overview.{lang}", h)
        print("wrote", out, "height", h)
