# 引用政策（引用登记册与批量核验）

> 背景：实战中出现过成批的引用实错——标识符写错指向另一篇论文，数据集规模来自二手转述而
> 原文里没有。问题不在"没核对"，而在核得太晚：全部到写作后期才暴露。所以核验要随写作增量
> 发生，并且元数据和主张分开核。

## 两条原则

1. **引用幻觉零容忍**：每条引用须可核验 DOI / arXiv ID / PMID；无法核实 = 查无此文，不得伪装。
2. **主张与元数据分开核**：一条引用的作者、标题、年卷页全对，它所在句子的陈述仍可能是错的。
   "文献说 X" 这类数字性或结论性陈述必须回原文核对，单独记录判定。

## references_check.csv

项目文件名统一为 `references_check.csv`，模板在 `templates/references_check-template.csv`。
列以一个实战项目验证过的 16 列为基线，加三列：

| 列 | 含义 |
|---|---|
| `no` | 稿件中的引用序号 |
| `bibkey` | bibitem 键或 md 中的标识 |
| `authors` `title` `journal` `year` `volume` `pages` | 稿件里写的元数据 |
| `doi_or_arxiv` | 标识符 |
| `authors_check` `venue_check` `yearvolpage_check` | 三项逐字段核验结论（一致 / 不一致 + 说明） |
| `status` | PENDING / VERIFIED / MISMATCH / UNVERIFIED |
| `source_url` | 核验时的来源网址 |
| `note` | 差异说明、修正动作 |
| `cited_at` | 在稿件里的位置（节号 + 句子关键词）；首次插入时即填 |
| `claim_check` | 正文主张抽查：支持 / 部分支持 / 不支持 + 原文短引 |
| `checked_by` `checked_on` | 核验的智能体或人、日期 |

## 流程

1. **首次插入即登记**：引用进入稿件的那一刻就加一行，`status=PENDING`，`cited_at` 写清位置。
2. **每节写完批量核验该节新增行**：
   - DOI → Crossref REST API（`https://api.crossref.org/works/{doi}`）
   - arXiv → `http://export.arxiv.org/api/query?id_list={id}`
   - PubMed / 欧洲PMC → `https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=…`
   - 逐字段比对作者（含人数与顺序）、标题、年、卷、页、载体；任一不符 → `MISMATCH`，`note` 写差异
3. **主张抽查**：对每条引用所在句子的陈述，打开原文或摘要核对；外部数据集的规模、患者数、划分
   必须回数据论文全文核。写 `claim_check`。
4. **投稿前全量重跑**（MS3），再由 ≥2 个智能体各抽查 30%。`PENDING`、`MISMATCH`、`UNVERIFIED` 行数均为 0 才过 MS4。

## 与事实溯源表的分工

经过 research-swarm 的项目带着一份**事实溯源表**（门二交付）：方案与实验期引用的外部数字性陈述 →
原文出处。写作期新增的外部数字性陈述不回写它，登记在本表的 `claim_check` 列。MS3 对两处合并抽查，
两处对同一陈述不一致 → P0。

## 渠道纪律

- Semantic Scholar 高频 429，作补充；主力用 Crossref、Europe PMC、OpenAlex
- 每个渠道记录检索式与返回规模；不可达或限流时如实声明并换路，不得把"没查到"写成"已核实"
- 数据集引用与登记工件、补充材料联动：一处勘误要同步到稿件、补充材料、事实卡三处

## 高发错误（核对时优先看）

- 标题与原题有出入（少词、词序）
- arXiv ID 或 DOI 写错，指向另一篇论文
- 作者漏人或"et al." 用错（原文只有两位作者）
- 数据集规模来自二手转述，原文没有这个数
- 会议与期刊载体混淆
