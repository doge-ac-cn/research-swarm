# 投稿清单 {{稿件}}（MS4 投稿包段；逐项打勾，证据列填文件或断言输出编号）

## 1. 稿件本体

- [ ] 编译产物扫占位符：TO CONFIRM / TBD / TODO / XXX / PLACEHOLDER / ??? 为 0（pdftotext 后检索）
- [ ] 摘要字数在期刊上限内；关键词；Highlights 条数与字数
- [ ] 图：数量、分辨率（≥300 DPI）、字体嵌入、面板字母齐全
- [ ] 表：数量与编号连续；补充材料编号连续
- [ ] style_gate 全绿（不带 --partial）；遗留清单（P2）已交委托人终读

## 2. 数字与引用

- [ ] 稿件、图表、cover letter、highlights 里每个本项目结果数字命中结果登记册
- [ ] references_check.csv 无 MISMATCH / UNVERIFIED / PENDING；引用序号 = 首现顺序；每条都被正文引用
- [ ] 多格式同步断言：tex / docx / PDF / cover letter / highlights 的 diff 为 0

## 3. 声明包（按目标期刊要求调整；调整留痕）

**Generative AI 使用声明（默认口径）**

- 中文：生成式人工智能工具参与了本研究的代码修改和语言润色。作者已审查并核对全部代码与文字，对文章内容负全部责任。
- English: Generative AI tools were used for code modification and language polishing. The authors reviewed and verified all code and text and take full responsibility for the content.
- 调整记录：{{期刊条款 / 改动 / 日期}}

- [ ] 数据可得性：{{数据集 + 获取方式 + license；受限数据的说明}}
- [ ] 代码可得性：{{仓库地址 + DOI + license}}
- [ ] 利益冲突；资助；作者贡献（CRediT）；伦理声明（如适用）
- [ ] 模型卡要求的署名（如基础模型的引用要求）
- [ ] 预注册与分析计划：披露位置在 Methods 小节与补充材料，不在题目、摘要、引言

## 4. 投稿件

- [ ] cover letter：一句话贡献、与在审稿件的边界声明、推荐审稿人
- [ ] 期刊 QC 四检查（查证日期 + 来源）与换刊决策记录
- [ ] 期刊硬约束问卷复核：预算、档位下限、排除名单未变；"在审冲突"一项已更新
- [ ] 格式：参考文献样式、字数、图单独上传、匿名化（双盲时）
- [ ] 投稿由委托人完成或明确批准；智能体不代为提交

## 5. 发布（同一时点的另一段，清单见 references/release-policy.md）

- [ ] 发布树双审通过（P0 / P1 清零）；委托人已批准推送与 DOI
- [ ] DOI 与仓库地址已回填进稿件的数据与代码可得性声明
