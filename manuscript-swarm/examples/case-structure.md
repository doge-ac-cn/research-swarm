# 案例结构：写作与发布段的文档集示例

用一个假想的课题说明每件产出大概长什么样、由哪个阶段产生。文件名和字段可按项目习惯调整，不必逐字照搬。

```
docs/
  phase_package_{{n}}.md           阶段执行包：状态账本、待裁决清单、任务与验收         → 每个阶段开场
  number_registry.csv + 生成脚本   结果登记册 + 冻结来源清单（门二交付，写作期只读）     → research-swarm 门二
  decision_tree.md / release_scope.md / venue_form.md   决策树、发布边界、期刊约束   → 研究方案 / P0（独立项目在 MS0 现建）
  red_lines.md / fact_trace.md     论文红线清单、事实溯源表（门二交付）                 → research-swarm 门二
  outline.md                       提纲/起稿（数字用 key 或占位符）                     → MS-1（按需）
  narrative_options.md             叙事备选与评审意见（数量/形式由主控定）             → MS0
  claim_map.md                     主张/证据表（含验收标准与读者任务）                  → MS0，委托人批准
  blueprint.md                     叙事意图/蓝图（不是固定章节模板）                   → MS0
  venue_decision.md                期刊决定与换刊记录                                   → MS0，委托人批准
  integrity_check.json             完整性检查最小配置（占位符/数字排除项）             → MS0 可选
  figures/ + figure_manifest.csv   图表，以及"值 → 登记册 key → 来源工件"清单          → MS1
  manuscript.md 或 manuscript.tex  正文                                                 → MS2
  reader_gate_report.md            目标期刊读者盲读体验报告（人数/问法由主控定）       → MS2-R
  references_check.csv             引用核验记录                                         → MS2–MS3
  verify_*.py                      跑所有格式的断言脚本                                 → MS2–MS4
  submission_checklist.md          投稿清单（按期刊要求）                               → MS4
release/                           从干净目录构建的发布树 + manifest                    → MS4
retrospective.md                   复盘 → playbook/changelog 提案                       → MS5
```

## 最小可用的一套

1. 一份阶段执行包（含待裁决清单）
2. 一张经人批准的主张/证据表，连同目标读者任务与验收标准
3. 一本结果登记册与冻结来源清单，以及它的生成脚本
4. 一份引用核验记录
5. 一套跑所有格式的断言脚本（可复用项目自己的 verify 脚本）
6. 一张图数据 manifest
7. 一份 MS2-R 读者盲读体验报告（结果冻结后写正文时）

模板、读者人数、评审方式、是否要 blueprint/reader_gate_report 的具体格式，都可由主控按项目决定；以上只是默认示例。
