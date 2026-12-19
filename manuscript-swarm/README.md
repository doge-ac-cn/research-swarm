# manuscript-swarm

写稿、改稿、发布蜂群。接在 [research-swarm](../README.zh-CN.md) 之后：research-swarm 把课题做成冻结的实验结果和结果登记册；本 skill 把结果变成可投稿的稿件、可再生的开源仓库，以及一份回写 skill 的复盘。

![两个 skill 的全流程](../assets/pipeline_overview.zh.png)

[English version of the figure](../assets/pipeline_overview.en.png)

## 安装

本目录是 research-swarm 仓库的子目录；两个 skill 各有独立的 SKILL.md，是两个 skill。把仓库 clone 到智能体的
skills 目录，再在 skills 根目录下给本目录建一个符号链接，它就会作为独立 skill 被发现（嵌套在别的 skill
目录里不会被自动发现）：

```
git clone https://github.com/doge-ac-cn/research-swarm.git <skills 目录>/research-swarm
ln -s research-swarm/manuscript-swarm <skills 目录>/manuscript-swarm
```

之后在仓库里 `git pull`，两个 skill 一起更新。克隆后若 `research-swarm/` 里还没有 `manuscript-swarm/`，
说明拿到的是尚未包含它的版本（旧克隆，或它还没并入你克隆的分支）：更新到包含它的版本再建链接。不方便用符号链接（例如 Windows 未开启开发者模式）时，
把本目录复制到 skills 根目录下也可以，只是更新后要重新复制。

## 何时使用

- 把实验结果写成论文、改稿、重写主线、回复审稿意见
- 清 AI 腔、流程词、数字堆砌
- 核对参考文献、做投稿包
- 整理仓库准备开源、打包发布

前提：冻结的实验结果 + 结果登记册。缺登记册先补，不开写。

## 流程

MS0 结果解读与主线裁决（人工）→ MS1 图表先行 → MS2 写作门 → MS3 引用核验 → 修改回路 → MS4 投稿与发布门（人工批准投稿、推送与 DOI）→ MS5 复盘回写。

详细说明见 [SKILL.md](SKILL.md)，提示词见 [references/writing-prompts.md](references/writing-prompts.md)。

## 目录结构

```
SKILL.md                      # 入口：定位、阶段表、六条纪律、接口
AGENTS.md                     # 执行铁律（自 research-swarm 逐字复制）+ 写作与发布纪律
references/
  writing-prompts.md          # MS0–MS5 与修改回路
  style-gate.md               # 机器硬指标与评审封顶
  citation-policy.md          # 引用登记册与批量核验
  release-policy.md           # 发布门清单
  pitfalls.md                 # 反模式与检测方法
templates/                    # 主张表、图数据 manifest、引用登记册、投稿清单、写稿开工指令、style_gate.json
scripts/style_gate.py         # 机器检查
examples/case-structure.md    # 写作与发布段的最小文档集
```

与 research-swarm 共用的件在仓库根目录：阶段执行包、委托单、变更单、结果登记册四个模板（`../templates/`），
以及全流程图（`../assets/`）。

## License

MIT，见仓库根目录 [LICENSE](../LICENSE)。
