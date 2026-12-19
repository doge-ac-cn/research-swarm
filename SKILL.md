---
name: research-swarm
description: "Research topic discovery and experiment planning pipeline for medical imaging AI papers, executed by multi-agent swarms. Use when the user asks to survey literature for a modality/organ/task, inventory public datasets, generate research ideas, score/rank proposals with multiple expert personas, run novelty or scoop checks, expand a proposal into a paper-grade plan, produce an executable experiment plan for a training team, integrate privately-held datasets (私有数据/自有数据访谈与接入), or ground clinical endpoints in top clinical journals (Radiology / Lancet Digital Health / Nature Medicine / Modern Pathology 等). Trigger words: 找课题、开题、调研、文献盘点、数据集盘点、评分排序、查新、实验计划、研究方案、自有数据、私有队列、临床期刊、临床顶刊、临床证据、临床终点、专科旗舰. Scope ends at Gate 2 of the execution phase, which delivers frozen results and a number registry; manuscript interpretation, writing, revision, release and retrospective are handled by the companion skill `manuscript-swarm`."
---

# research-swarm — 课题发现与实验规划蜂群

一套经过三轮完整实践验证的流水线：把"某个模态/器官"变成"已查新、已排序、可开工的实验计划"，并跟到实验结果冻结（门二，交付结果登记册等四件：登记册 / 冻结来源清单 / 论文红线清单 / 事实溯源表）。写作、修改、发布由姊妹 skill `manuscript-swarm` 接续。全程多智能体蜂群执行（阶段间串行、阶段内扇出），人在 6 个裁决点做决定（本 skill 4 个，姊妹 skill 2 个）；执行包批准与里程碑放行见下文"推进方式"。

## 何时使用

- "帮我找 X 方向能做的课题" / "调研 X 模态的公开数据集"
- "对这几个思路评分排序" / "查一下这个想法有没有人做过"
- "把这个思路写成实验计划/研究方案"

## 流水线总览

```
P0 目标定义(人工) → P1 三轨文献检索(A 方法配方 / B 临床证据与终点 / C 数据论文) → P2 数据集盘点(含证伪) → P2.5 私有数据访谈(六问) → P3 思路生成(缺口卡→方案卡；同域缺口+跨域机制迁移；3簇×5轴)
  → P4 有效性门+三专家评分 → [人工:选TopN] → P5 逐案查重(含结构性新颖性判定) → [人工:继续/转向/降级]
  → P6 方案展开 → P7 窗口与竞对侦察 → 实验计划(里程碑+门) → [人工:批准开工指令]
  → 阶段执行包 → 门一(代码审查) → 实验+诊断实验组 → 门二(结果复审) → 门二四件 ⇢ manuscript-swarm
```

| 阶段 | 提示词位置 | 并行度 | 产出物 | 人工门 |
|---|---|---|---|---|
| P0 | `references/pipeline-prompts.md` §P0 | — | 目标定义 | 填写 |
| P1 | 同上 §P1 | 2-3（按轨拆，见 orchestration §8.5） | 三轨详析表+配方归纳+**临床终点清单**+院内依赖区地图 | 旗舰池 30 秒确认 |
| P2 | 同上 §P2 | 3-4 | 数据集卡片墙+证伪清单+泄漏链图 | — |
| P2.5 | 同上 §P2.5 | 主控↔委托人六问 | 私有数据卡片+属性→价值映射+接入 gate | **访谈本身** |
| P3 | 同上 §P3 | **3 起步（缺口卡→方案卡，按主题簇×5 轴）** | 缺口卡 + 思路总目录 N≈12-16 | 筛明显不可行 |
| P4 | 同上 §P4（有效性门 + 3 个 persona） | 有效性门 1 + **恒 3** | 评分汇总（均值/共识/分歧） | **选 TopN** |
| P5 | 同上 §P5 | **每案 1 个** | 逐案查重+三类拦截风险清单 | **继续/转向/降级** |
| P6 | 同上 §P6 | 每案 1 个 | 论文级方案（冻结层 + 决策层） | **立项裁决** |
| P7 | 同上 §P7 | 1-3 | 占坑窗口+监测清单+预注册档位 | —（最晚启动日随「批准开工」的差异表核对） |
| 实验计划 | `templates/experiment-plan-template.md` + `kickoff-template.md` + 首份 `phase-package-template.md` | 1 | 里程碑+门 · 诊断实验组 · 产物契约；开工指令（附方案承诺差异表） | **批准开工** |
| 执行 | `templates/phase-package-template.md` | 门一/门二各 ≥2 | 冻结结果 + **门二四件** | 里程碑放行；轮数到顶未收敛时裁决 |
| 终 | 交接 manuscript-swarm | — | 门二四件 + 方案决策树 + 发布物边界表 + 期刊硬约束问卷 | 选主线与期刊（姊妹 skill MS0） |

## 文件导航

- `AGENTS.md` — 执行铁律标准模板（P0/首次启用时复制或合并进委托人工作区；开工第一动作核对各仓根目录的在位情况）
- `references/pipeline-prompts.md` — P0-P7 全部阶段提示词（{{占位符}} 替换即用）
- `references/orchestration.md` — 蜂群编排：各阶段扇出表、共享上下文块、聚合器提示词、最小编排方案
- `references/pitfalls.md` — 编排纪律与常见坑（**开工前必读**）
- `references/journal-policy.md` — 期刊质量控制（四道检查 + 排除/谨慎清单；P1/P5/P6 的期刊纪律）
- `templates/` — 四大产出物的通用骨架（方案/实验计划/评分/查新）+ 执行端开工指令 + 阶段执行包 / 委托单 / 变更单 / 结果登记册 / 门二交付物 / 事实卡
- `templates/phase-package-template.md` — 阶段执行包（每个阶段的入口，也是冲刺之间的恢复胶囊）
- `templates/commission-order-template.md` — 委托单（写作端 → 实验端的补实验工单）
- `templates/change-order-template.md` — 变更单（委托人指令的影响分析，禁止只做字符串替换）
- `templates/number-registry-template.md` — 结果登记册（门二交付物，结果数字的唯一来源）
- `templates/gate2-deliverables-template.md` — 门二其余三件：冻结来源清单、论文红线清单、事实溯源表
- `templates/fact-card-template.md` — 事实卡（P2 出口硬检查）
- `assets/pipeline_overview.{zh,en}.{png,svg}` — 两个 skill 的全流程图
- `manuscript-swarm/` — 姊妹 skill（写稿、改稿、发布）的完整目录，有自己的 SKILL.md；作为独立 skill 使用时在 skills 根目录建符号链接指向它（安装见 README）
- `examples/case-structure.md` — 一个真实课题的三件套文档结构范例（脱敏）

## 快速开始（照抄即可跑一轮）

照 `references/orchestration.md` §8.5 的最小编排方案执行（执行阶段受第四条执行铁律约束，见 templates/experiment-plan-template.md §5b）：
第 1 批并行 5–6（数据集×3 + 文献 Track A×1 + Track B×1–2）→ 聚合 → 第 2 批并行 3（思路按主题簇）→ 聚合+人工筛 →
第 3 批并行 3（三专家评分）→ 聚合+人工选 Top5 → 第 4 批并行 5（逐案查重）→ 聚合+人工裁决 →
第 5 批方案展开 → 第 6 批窗口侦察 → 实验计划 + 开工指令（附差异表）→ [人工:批准开工] → 执行段按"推进方式"一节循环。

## 推进方式：阶段执行包（每个阶段的入口）

真实项目的节奏是冲刺：每次会话冷启动，靠编号文档恢复状态。所以执行段（实验计划起）不排周历，每个阶段都以一份
**阶段执行包**开场（templates/phase-package-template.md）：状态账本 / 决策日志 / 冻结产物清单 /
未决项与期限 / 待委托人裁决清单 / 任务与验收 / 铁律逐字继承。主控起草 → ≥2 智能体评审 →
委托人批准 → 执行端按里程碑执行 → 过门 → 更新包。首份执行包与开工指令同批送批，算同一个裁决点。
**放行规则**：执行包批准与里程碑门是"停下汇报、等放行"，不是裁决点——待裁决清单为空且委托人
已预授权时视为放行；清单非空时必须真人裁决。写作端需要补实验时用**委托单**
（templates/commission-order-template.md）；委托人的叙事或范围指令先走**变更单**
（templates/change-order-template.md）做影响分析。

## 四条铁律（违反任何一条，整轮产出不可信；第四条违反=执行事故，立即停下报告）

1. **数据事实核查先于机制设计**：卖点必须绑定已核实存在的数据字段；二手口径必错；
   引用幻觉零容忍；幻影数据集要显式证伪。
2. **并行智能体提示词必须自包含**：互相看不见，"见上一阶段文档"要换成把内容粘进提示词；
   输出 schema 在扇出前统一；写隔离（子智能体只写自己的编号文件）。
3. **人在聚合点裁决**：TopN 选择、查重后继续/转向/降级、立项、批准开工指令（"方案承诺 ↔ 开工指令差异表"逐条勾选；最晚启动日在此核对）——
   智能体负责把事实和选项做穷尽，这四个决定永远由人做。写作期的两个裁决（选主线与期刊、批准发布）在姊妹 skill manuscript-swarm。
4. **执行铁律（批量训练/评测的两道强制门，任何执行端、任何理由——含赶死线——不得跳过、
   简化或事后补审；执行计划与开工指令必须逐字继承本条）**：
   ①批量代码运行前——冒烟测试通过后，派出 **≥2 个智能体复查代码**；按审查结果修正，
   修正后**继续送审**，循环至两位评审本轮意见均只剩**小修**，才允许开跑
   （五项清单：输入数据/预处理与增强/官方微调方法/指标计算/泄漏隔离）；
   ②实验完成后——派 ≥2 个智能体复查**本项目所有实验结果与代码**（关键数字能否从日志复算）；
   有错必修，必要时重跑受影响实验。
   实践教训：长会话中执行端会随上下文漂移淡忘此条——因此它必须以"铁律"身份写进
   每份执行计划与开工指令，且每次阶段汇报都要自检"两道门是否走完"。

## 长期记忆传播（AGENTS.md，强制——否则别人用本 skill 仍需手写记忆文件）

执行铁律（第四条）必须进入**委托人工作区**的长期记忆，才能扛住长会话漂移：
- P0/首次启用时，主控检查工作区根目录的 AGENTS.md：**不存在 → 从本 skill 根目录复制；
  已存在 → 把"执行铁律"两条合并追加（不覆盖既有内容）**；
- 合并动作登记进 LOG/目标定义；每份阶段执行包的冻结产物清单含一项"AGENTS.md 已含执行铁律"；
- 本仓库根目录的 AGENTS.md 即标准模板（通用版），使用本 skill 的人无需手写（文件导航：见下方 AGENTS.md 条目）。
- **实验项目落点（关键）**：调研夹、实验仓、稿件目录往往不是同一个（发布仓是干净构建的产物，不放入内部纪律文件）。因此每份阶段执行包的
  "第一动作"固定为：**核对各仓根目录的 AGENTS.md——不在位则自 skill 模板复制，在位则补齐缺款
  （只追加、不改写；skill 不可得时按执行计划 §5b/§5c 的文本写入）**——记忆随方案走，
  换文件夹 / 换机器 / 交他人执行均自动生效；每次阶段汇报自检该动作已做。
- **回补触发**：规则可能在项目开工后才进 skill，在途项目不会自动获得——靠上面的"补齐缺款"回补；
  skill 更新不直接改写项目仓。
