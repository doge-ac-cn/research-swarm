# 案例结构：写作与发布段的最小文档集

用一个假想的课题说明每件产出长什么样、由哪个阶段产生。文件名可按项目习惯调整，字段不要省。

```
docs/
  phase_package_{{n}}.md           阶段执行包：状态账本、待裁决清单、任务与验收      → 每个阶段开场
  number_registry.csv + 生成脚本   结果登记册 + 冻结来源清单（门二交付，写作期只读）    → research-swarm 门二
  decision_tree.md / release_scope.md / venue_form.md   结果分层决策树、发布物边界表、期刊硬约束问卷   → 研究方案 / P0（独立项目在 MS0 现建）
  red_lines.md / fact_trace.md     论文红线清单、事实溯源表（门二交付）                → research-swarm 门二
  fact_summary.md                  事实摘要：每个主结果一句话，支持或推翻哪根支柱    → MS0
  narrative_A.md / _B.md / _C.md   三个叙事候选                                        → MS0
  scoring_summary.md               两位评审的 rubric 评分与分歧                        → MS0
  claim_map.md                     主张表（含验收标准）：来源工件、允许与禁止措辞      → MS0，委托人批准
  blueprint.md                     叙事蓝图：逐节字数预算、图表的首引顺序              → MS0
  venue_decision.md                期刊决定与换刊记录                                  → MS0，委托人批准
  style_gate.json                  本项目的机器检查阈值与词表                          → MS0
  figures/ + figure_manifest.csv   图表，以及"图值 → 登记册 key → 来源工件"清单       → MS1
  manuscript.md 或 manuscript.tex  正文                                                → MS2
  references_check.csv             引用登记册                                          → MS2–MS3
  verify_*.py                      跑所有格式的断言脚本                                → MS2–MS4
  submission_checklist.md          投稿清单（含声明包）                                → MS4
release/                           从干净目录构建的发布树 + manifest                   → MS4
retrospective.md                   复盘 → skill changelog 提案                         → MS5
```

## 最小可用的一套

1. 一份阶段执行包（含待裁决清单）
2. 一张经人批准的主张表，连同 `style_gate.json`
3. 一本结果登记册与冻结来源清单，以及它的生成脚本
4. 一份 `references_check.csv`
5. 一套跑所有格式的断言脚本
6. 一张图数据 manifest
