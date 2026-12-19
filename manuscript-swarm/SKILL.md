---
name: manuscript-swarm
description: "Manuscript finishing and release pipeline for experiment projects, typically handed off from research-swarm with frozen results and a number registry. Use whenever the user asks to 写稿、改稿、重写主线、定叙事、降 AI 腔、清流程词、压数字、做投稿包、核对参考文献、打包开源仓库、注册 DOI, or to fix 报告腔、实验报告腔、数字堆砌、孤儿图、引用失实、vibe coding 痕迹 — even if they only say '把实验结果写成论文' or '整理仓库准备开源'. Runs MS0 narrative gate (human) → MS1 figures first → MS2 writing gate → MS3 citation checks, a revision loop, MS4 release gate (human) and MS5 retrospective. Requires frozen experiment results and a number registry; if the registry is missing, build it first instead of drafting prose."
---

# manuscript-swarm — 写稿、改稿、发布蜂群

接在 research-swarm 之后。输入是门二交付的四件（结果登记册、冻结来源清单、论文红线清单、事实溯源表），
加方案的结果分层决策树、发布物边界表和委托人的期刊硬约束问卷；输出是可投稿的稿件、可再生的开源仓库，
以及一份回写 skill 的复盘。全程多智能体蜂群，人在两处裁决：选主线与期刊、批准发布。

## 何时使用

- "把实验结果写成论文" / "开始写稿"：先走 MS0，不要直接起草
- "改稿" / "重写" / "回复审稿意见" / "主线不对"
- "清 AI 腔、流程词" / "数字太多"
- "核对参考文献" / "做投稿包"
- "整理仓库准备开源" / "打包发布"

前提是冻结的实验结果加结果登记册。缺登记册就先补（research-swarm 的
`templates/number-registry-template.md`），因为手抄数字是报告腔和数字事故的共同源头。

## 流水线总览

```
输入：结果登记册 · 冻结来源清单 · 论文红线清单 · 事实溯源表 · 结果分层决策树 · 发布物边界表 · 期刊硬约束问卷
MS0 结果解读与主线裁决 [人工] → MS1 图表先行（产出图数据 manifest）→ MS2 写作门 → MS3 引用核验
   ⇄ 修改回路（变更单 → 主张表 diff → 委托单 → 整改 → 多格式同步 → 复检）
→ MS4 投稿与发布门 [人工:批准推送 / DOI] → MS5 复盘回写
```

| 阶段 | 提示词位置 | 并行度 | 产出物 | 人工门 |
|---|---|---|---|---|
| MS0 | `references/writing-prompts.md` §MS0 | 3 个叙事候选 + 2 评审 | 主张表（含验收标准）、叙事蓝图、期刊决定、项目 `style_gate.json` | **选主线与期刊**（选主线，再批准主张表与期刊决定） |
| MS1 | 同上 §MS1 | 每图 1 个 | 图表 + 图数据 manifest | — |
| MS2 | 同上 §MS2 | 起草 1 + 评审 2 | 正文 | — |
| MS3 | 同上 §MS3 | 每节 1 个批量核验 + 2 个抽查 | `references_check.csv` 清零、参考文献文件 | — |
| 修改回路 | 同上 §修订 | 按需 | 变更单、委托单、修订稿 | 触及主张时回 MS0 重批 |
| MS4 | 同上 §MS4 | 2（稿件、发布各一） | 投稿包、发布树 | **批准投稿、推送 / DOI** |
| MS5 | 同上 §MS5 | 1 | retrospective、skill changelog 提案 | — |

## 文件导航

- `AGENTS.md`：执行铁律（自 research-swarm 逐字复制）+ 写作与发布纪律。开工第一动作是核对稿件仓根目录的 AGENTS.md 是否在位、是否齐全（发布仓是干净构建的产物，不放入）
- `references/writing-prompts.md`：MS0–MS5 与修改回路的全部提示词
- `references/style-gate.md`：写作门的机器硬指标、计数口径、评审封顶规则
- `references/citation-policy.md`：引用登记册的列与批量核验流程
- `references/release-policy.md`：发布门清单与数字可再生边界
- `references/pitfalls.md`：反模式与检测方法
- `templates/`：主张表、图数据 manifest、引用登记册、投稿清单、写稿开工指令、`style_gate.json`
- `scripts/style_gate.py`：机器检查（摘要数字、精度分级、两栏黑名单、图表首引顺序、孤儿面板、占位符）
- `examples/case-structure.md`：写作与发布段的最小文档集
- 共用件在 research-swarm：阶段执行包、委托单、变更单、结果登记册四个模板（同仓 `../templates/`）

## 快速开始

1. 读最新一份阶段执行包，核对输入七件齐备。缺件处理：经过 research-swarm 的项目回 research-swarm 补；
   没经过的项目在 MS0 的执行包里现建（见 §MS0 提示词开头）。不开写
2. MS0：主控起草阶段执行包，给 3 个叙事候选，2 位评审按 rubric 打分，交委托人选；选定后产出主张表、
   叙事蓝图、期刊决定、项目 `style_gate.json`，交委托人批准
3. MS1–MS3 顺序推进。逐节写作期每节写完跑
   `python3 scripts/style_gate.py <稿件> --config style_gate.json --partial`（在 skill 根目录下运行），
   全文完成后去掉 `--partial`；并做引用批量核验
4. MS4 双审、P0 / P1 清零后交委托人批准，再投稿、推送与注册 DOI
5. MS5 用一小时复盘，产出 skill changelog 提案

## 六条纪律

1. **主线先行。** 主张表没经人工批准不动笔。写作期任何新实验触及主张表任一行，先停下重批主线，禁止用限定从句续写。实战中出现过主线在写作期被新实验推翻、成稿后重写的情况。
2. **数字只从登记册来。** 本项目产生的每个结果数字（正文、图、表、cover letter）必须命中结果登记册的 key，由脚本生成，禁止手抄和二次舍入。文献数值与外部数据集事实不归登记册管，走引用登记册与事实溯源表。
3. **机器检查先行，评审有封顶。** 写作门先跑机器硬指标，全绿后再派评审：一位管叙事文体，一位管主张与事实。P0 修后复审，P1 修后机器复查，P2 只记录，轮数上限 2+1。文字评审不收敛：实战中多轮格式检查仍在出新意见。
4. **完成声明由断言产生。** 沿用 AGENTS.md 的完成声明纪律。多格式镜像（tex、docx、PDF、cover letter、highlights）用同一套断言各跑一遍，diff 归零才算同步。
5. **发布以数字可再生为边界。** 论文和补充材料里的每个本项目结果数字能从发布树再生。投稿、推送与 DOI 由人完成或批准。
6. **语言与声明。** 公开仓库默认英文；GenAI 使用声明默认口径"参与了代码修改和语言润色"，投稿前按期刊要求调整并留痕。

## 与 research-swarm 的接口

- 每个阶段以阶段执行包开场，第一动作是核对稿件仓等工作仓根目录的 AGENTS.md（发布仓不放入）
- 需要补实验就签委托单，写明上游依据、验收、阻塞什么；新数字先入登记册，再进稿
- 委托人的叙事或范围指令先走变更单：列清承载旧叙事的产物，禁止只做字符串替换
