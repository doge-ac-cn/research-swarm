# manuscript-swarm

写稿、改稿、发布蜂群。接在 [research-swarm](../README.zh-CN.md) 之后：research-swarm 把课题做成冻结的实验结果和结果登记册；本 skill 把结果变成可投稿的稿件、可再生的开源仓库，以及一份回写 skill 的复盘。

![两个 skill 的全流程](../assets/pipeline_overview.zh.png)

[English version of the figure](../assets/pipeline_overview.en.png)

## 安装

本目录是 research-swarm 仓库的子目录；两个 skill 各有独立的 SKILL.md，是两个 skill。把仓库 clone 到智能体的
skills 目录，再在 skills 根目录下给本目录建一个符号链接，它就会作为独立 skill 被发现（嵌套在别的 skill
目录里不会被自动发现）：

```
git clone https://github.com/doge-ac-cn/research-swarm.git <技能目录>/research-swarm
ln -s research-swarm/manuscript-swarm <技能目录>/manuscript-swarm
```

之后在仓库里 `git pull`，两个 skill 一起更新。克隆后若 `research-swarm/` 里还没有 `manuscript-swarm/`，
说明拿到的是尚未包含它的版本（旧克隆，或它还没并入你克隆的分支）：更新到包含它的版本再建链接。不方便用符号链接（例如 Windows 未开启开发者模式）时，
把本目录复制到 skills 根目录下也可以，只是更新后要重新复制。

## 何时使用

- 写提纲 / 大纲 / 起稿 / 起草、把实验结果写成论文
- 改稿、重写主线、回复审稿意见
- 清 AI 腔、流程词、术语墙、数字堆砌、去预注册腔、提升可读性
- 核对参考文献、做投稿包
- 整理仓库准备开源、打包发布

**前提**：结果冻结 + 结果登记册（最好有）。如果结果尚未冻结或用户只要求提纲/起稿，仍会进入本 skill 的 **MS-1 提纲模式**（数字用登记册 key 或占位符，不编造结果）；不要跳过 skill 裸写，也没有登记册时不要写带结果数字的正文。

## 流程

MS-1 提纲/起稿 → MS0 结果解读与主线裁决（人工）→ MS1 图表先行 → MS2 写作 → 机械完整性检查 → **MS2-R 目标期刊读者门** → MS3 引用核验 → 修改回路 → MS4 投稿与发布门（人工批准投稿、推送与 DOI）→ MS5 复盘回写。

本 skill 设计为**目的驱动**：SKILL.md 定义成功/失败、边界和最小契约；人数、读者/评审角色、轮次、问法和改写策略由执行的主控按项目自行决定。可读性由未看过内部材料的目标期刊读者盲读判定，不是靠规则匹配或术语表。实战经验见 [references/playbook.md](references/playbook.md)。

详细说明见 [SKILL.md](SKILL.md)，阶段 brief 见 [references/writing-prompts.md](references/writing-prompts.md)。

## 目录结构

```
SKILL.md                      # 入口：目的/成功定义、流水线、原则、读者门、接口
AGENTS.md                     # 执行铁律（自 research-swarm 逐字复制）+ 写作与发布纪律
references/
  writing-prompts.md          # MS-1–MS5 与修改回路的目的性 brief
  integrity-checks.md         # 机械完整性检查（原 style-gate，风格阈值已退役）
  citation-policy.md          # 引用核验原则与默认做法
  release-policy.md           # 发布目的与默认检查表
  playbook.md                 # 实战案例与启发式（含 B-10 读者门案例）
templates/                    # 主张/证据表、图数据 manifest、引用登记册、投稿清单、写稿开工指令、integrity_check.json
scripts/
  integrity_check.py          # 确定性完整性检查（占位符、登记册数字、图表引用提示）
  style_gate.py               # 兼容壳：转调 integrity_check.py（旧 --partial 忽略；旧 --config 只取 placeholders/number_exclusions）
examples/case-structure.md    # 写作与发布段的文档集示例
```

与 research-swarm 共用的件在仓库根目录：阶段执行包、委托单、变更单、结果登记册四个模板（`../templates/`），
以及全流程图（`../assets/`）。

## License

MIT，见仓库根目录 [LICENSE](../LICENSE)。
