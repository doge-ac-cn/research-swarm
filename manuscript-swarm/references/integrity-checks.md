# 机械完整性检查（integrity checks）

> 可读性由目标期刊读者门（MS2-R）判定；本文件与脚本只做**确定性/机械性**核对，不判可读性、不做风格打分。
> 旧 `style-gate.md` 的固定阈值（摘要数字预算、小数位分级、`keep_labels` 配额、破折号密度等）已退役：它们把写作选择变成规则命中，且会被换词绕过。脚本仍叫 `style_gate.py` 的旧命令可用，但只是 `integrity_check.py` 的兼容壳。

## 用法

```
python3 scripts/integrity_check.py 稿件.md [--supp 补充材料.md]... \
        [--registry 结果登记册.csv] [--config integrity_check.json] \
        [--outline] [--diagnostics] [--json]
```

- 在 skill 根目录运行；在别处运行时用完整路径
  （例如 ZCode：`~/.zcode/skills/manuscript-swarm/scripts/integrity_check.py`）。
- 退出码 0 = 没有 FAIL，1 = 至少一个 FAIL，2 = 用法/IO/配置错误。
- `--supp` 可重复（`--supp a.md --supp b.md`）；文件不存在会报错而不是静默跳过。
- 预筛稿件支持 Markdown 与 LaTeX：LaTeX 会先去掉 `%` 注释；图表/题注检查只对 Markdown 做（LaTeX 结构由 agent/评审核对）。
- `--outline`：提纲/起稿期使用，允许占位符和未登记数字，跳过数字与图表检查。
- `--diagnostics`：只输出提示性统计（数字密度、句长、重复句等），级别 INFO，不参与通过判定；可用可不用。

## 检查项

| 检查项 | 含义 | 级别 |
|---|---|---|
| `placeholders` | 未替换的占位符（TO CONFIRM / TBD / TODO / XXX / PLACEHOLDER / ??? / DRAFT STATUS…） | FAIL（`--outline` 时跳过） |
| `registry` | 带小数的数字能否由结果登记册的原始值舍入得到（含百分比换算） | WARN（需 `--registry`；是给人的线索，不是判决） |
| `figure_refs` | Markdown 图表题注/引用的一致性（引用无题注、题注未被引用、重复题注、首引顺序；支持中文图/表及 Supplementary 编号） | WARN（best-effort；LaTeX 结构由 agent/评审核对） |
| `diagnostics` | 仅 `--diagnostics` 时的参考统计 | INFO |

## 不该由机器判的

- 可读性、叙事主线、是否像内部报告、是否像预注册腔、术语是否过载、数字是否堆砌——这些由目标期刊读者门（见 `SKILL.md` / `references/writing-prompts.md` §MS2-R）和独立评审判断。
- 不要因为本脚本没有 FAIL 就认为可读性通过；也不要把本脚本的 WARN 当成必须清零的规则。
- 需要核对的事实：引用元数据与主张（见 `references/citation-policy.md`）；登记册数字由登记册生成脚本保证唯一来源。

## 配置

`templates/integrity_check.json` 是最小默认配置，只有：

- `placeholders`：占位符词表；
- `number_exclusions`：不计入数字核对的上下文（DOI/arXiv/版本号/章节引用等），只能在默认排除项上追加。

旧项目若仍传 `--config style_gate.json`，脚本会接受参数但只使用上述最小配置；旧阈值/词表不再作为门。

## 与读者门的关系

1. 写作期随时可跑本脚本，核对确定性事实；
2. 稿件完成后派 MS2-R 目标期刊读者盲读（读者只看正文，不看本脚本输出）；
3. 读者门不过时按“减法优先”重写（见 `SKILL.md` 原则 5），不要用加定义/加限定词解决；
4. 最终投稿前引用核验与 `placeholders` 清零是硬要求；风格类建议只作参考。
