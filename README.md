# research-swarm

**A multi-agent swarm pipeline that turns "a modality / an organ" into novelty-checked, ranked research proposals and executable experiment plans — built for medical imaging AI papers.** It follows the project through to frozen results (Gate 2); interpretation, writing, revision and release continue in the companion skill [`manuscript-swarm`](manuscript-swarm/).

Battle-tested through three full research rounds. Across those rounds the pipeline's built-in checks intercepted **8 data-fact errors, 1 citation hallucination, and 3 phantom datasets** — before any GPU time was spent.

[中文说明（README.zh-CN.md）](README.zh-CN.md)

![Two skills, one pipeline](assets/pipeline_overview.en.png)

## How to use

**Where it runs**: any agent environment that supports SKILL.md skill directories and can spawn sub-agents, with web access.
Verified on ZCode only. The scripts need nothing beyond the Python standard library (Pillow only to redraw the figure).

**Install** (`<skills-dir>` is whatever your agent uses, e.g. `~/.zcode/skills` on ZCode):

```
git clone https://github.com/doge-ac-cn/research-swarm.git <skills-dir>/research-swarm
ln -s research-swarm/manuscript-swarm <skills-dir>/manuscript-swarm
```

The second line makes the writing skill discoverable (it lives in a sub-directory, which is not scanned); from then on
`git pull` updates both skills. If symlinks are inconvenient, copy `manuscript-swarm/` into the skills directory instead
and re-copy it after updates.

**Use it**: open your agent in a new project folder and just say what you want —

- "find me a topic in X" / "survey the public datasets for X" / "turn this idea into a research proposal or an experiment plan" → research-swarm
- "write an outline or first draft" / "write this up as a paper" / "revise the draft" / "improve readability" / "check the references" / "get the repo ready for release" → manuscript-swarm

The agent first asks you to fill in a goal form (scope, target journals, compute and time constraints, journal constraints),
then runs the work in batches of sub-agents. The output is a set of documents (research proposal, experiment plan,
kick-off order, phase packages, …) written into your project folder.

**What you do**: six decisions are yours — four during the survey (which ideas to keep, continue / pivot / downgrade after
the novelty check, commit to a proposal, approve the kick-off order) and two during writing (pick the storyline and the
journal, approve the release). At each one the agent lays out the facts and options; expect at most 30 minutes each.
There is also one interview, part-way through the survey, about any private data you hold. Compute and data for the
experiments are your own.

**Cost**: one full run from survey to experiment plan spawns roughly twenty to thirty agents (5–6 in the first batch,
1–5 in each later batch). If your agent cannot spawn sub-agents, fill in the goal form and follow the minimal orchestration
plan in `references/orchestration.md` §8.5 batch by batch.

## The pipeline

```
P0 goal (human) → P1 literature sweep → P2 dataset inventory (+ falsification)
  → P2.5 private-data interview (6 structured questions)
  → P3 idea generation (gap cards → solution cards; 3 theme-cluster agents × 5 axes)
  → P4 validity gate + three-expert scoring → [human: pick Top-N]
  → P5 per-proposal novelty check (incl. structural-novelty verdict) → [human: continue / pivot / downgrade]
  → P6 paper-grade proposal → P7 scoop-window & competitor recon
  → experiment plan (milestones + gates) → [human: approve the kick-off order]
  → phase packages → Gate 1 (code review) → experiments + diagnostic battery → Gate 2 (result review) → the four Gate-2 artifacts ⇢ manuscript-swarm
```

| Stage | Parallelism | Output | Human gate |
|---|---|---|---|
| P0 goal definition | — | scope, venues, constraints | fill in |
| P1 literature sweep | 2-3 | paper tables + exclusion list + "recipe" summary | — |
| P2 dataset inventory | 3-4 | dataset cards + **falsification list** + leakage-chain map | — |
| P2.5 private-data interview | human dialogue | private-data cards + attribute→value mapping | the interview |
| P3 idea generation | **3+ (gap cards → solution cards)** | gap cards + idea catalog N≈12-16 | prune infeasible |
| P4 validity gate + expert scoring | gate 1 + **always 3 personas** | gate-passed candidates + ranked table | **pick Top-N** |
| P5 novelty check | **1 per proposal** | neighbor table + structural-novelty verdict + 3 intercepted-risk lists | **continue / pivot / downgrade** |
| P6 proposal expansion | 1 per proposal | paper-grade plan (freeze + decision layers) | **commit decision** |
| P7 window & recon | 1-3 | scoop window + monitoring list + pre-reg. tier | checked when approving the kick-off order |
| Experiment plan | 1 | milestones + gates · diagnostic battery · artifact contract; kick-off order with a diff table | **approve the kick-off order** |
| Execution | ≥2 agents per gate | frozen results + **the four Gate-2 artifacts** | milestone sign-off |
| Hand-off | — | the four Gate-2 artifacts + decision tree + release scope + venue constraints | pick the storyline (manuscript-swarm MS0) |

## Why a swarm, not one agent

- A single idea agent produces correlated ideas; three theme-cluster agents plus aggregation widen coverage.
- A single expert has systematic bias (one real case: clinical expert scored a proposal 4/10, methodologist scored its novelty 8/10) — the three-persona mean with explicit disagreement is far more trustworthy.
- Novelty checks are embarrassingly parallel: one self-contained agent per proposal, mechanically mergeable conclusions.

## The four iron rules

1. **Data-fact checking precedes mechanism design.** Claims must be bound to verified data fields; second-hand numbers are wrong until verified; citation hallucination is intolerable; phantom datasets get explicitly falsified.
2. **Parallel agent prompts must be self-contained.** Agents cannot see each other — paste context into every prompt; fix output schemas before fan-out; isolate writes (each agent owns its numbered file).
3. **Humans decide at aggregation gates.** Top-N selection, continue/pivot/downgrade after novelty checks, project commitment, approving the kick-off order (the start deadline is checked in its diff table) — agents exhaust the facts and options; these four decisions stay human. The two writing-stage decisions (storyline + venue, release) live in the companion skill `manuscript-swarm`.
4. **Execution iron law (two mandatory gates; violation = incident; no skipping, no simplification, no after-the-fact review — ever, for any deadline).**
   (a) Before running any batch training/eval code: after the smoke test, dispatch **≥2 agents to review the pipeline code**; fix per findings and re-submit for review until both reviewers report only minor issues (five-point checklist: input data / preprocessing & augmentation / official fine-tuning practice / metric correctness / leakage isolation).
   (b) After experiments: dispatch **≥2 agents to re-review all experiment results and code** (key numbers must be reproducible from logs); fix and re-run affected experiments as needed. Proposals additionally pass a "dual-expert proposal review gate" (two independent experts iterate until minor-only).

## Long-term memory (AGENTS.md)

The repo-root `AGENTS.md` is the **standard template** for the execution iron law (full text of both gates + anti-drift clause). At P0/first enablement the orchestrator copies or merges it into the client workspace's AGENTS.md; and the first action of every phase package is to check the AGENTS.md of each working repo root (survey folder, experiment repo, manuscript folder): copy it if missing, append missing clauses if present, never rewrite. Rules may enter the skill after a project has started; in-flight projects pick them up through this step, and skill updates never edit project repos directly. Every stage report must self-declare whether the two gates have been passed.

## Highlights: the private-data interview (P2.5)

Privately-held data usually surfaces mid-project and reshapes the whole portfolio. P2.5 makes it a mandatory stage: six structured questions (holding / annotation / ground-truth tier / acquisition protocols / governance / overlap risk) plus an **attribute → research-value mapping** (pathology gold standard → external validation & audit; paired protocols → protocol-invariance experiments; prospective approval → prospective arms; enriched labels → label-shift laboratory …) and integration gates (external-validation by default; training requires justification + interlocks).

## Repository layout

```
SKILL.md                       # skill entry (frontmatter + pipeline + iron rules)
AGENTS.md                      # execution iron-law standard template (merged into the client workspace at P0; checked by every phase package)
references/
  journal-policy.md            # journal quality control (indexing / warnings / tier / publisher checks)
  pipeline-prompts.md          # all stage prompts, P0-P7 + P2.5 ({{placeholders}})
  orchestration.md             # fan-out tables, shared-context block, aggregator prompt, minimal plan
  pitfalls.md                  # orchestration discipline & hard-won pitfalls
templates/
  proposal-template.md         # paper-grade proposal skeleton (freeze + decision layers)
  experiment-plan-template.md  # hand-off execution plan for a training team
  scoring-template.md          # three-persona scoring (rubric + schema + aggregation)
  novelty-check-template.md    # channel log / neighbor table / verdicts / risk lists
  kickoff-template.md          # executor kick-off instruction
  phase-package-template.md    # phase package: entry point of every phase, resumption capsule between sprints
  commission-order-template.md # commission order (writing side → experiments)
  change-order-template.md     # change order (impact analysis of a client instruction)
  number-registry-template.md  # number registry (Gate-2 artifact; single source of result numbers)
  gate2-deliverables-template.md  # the other three Gate-2 artifacts: frozen-source list, paper red lines, fact sources
  fact-card-template.md        # dataset fact card (P2 exit check)
examples/
  case-structure.md            # minimal 3-document structure of a real project (desanitized)
assets/
  pipeline_overview.{zh,en}.{png,svg}  # plain-language overview figure (the only copy)
  draw_overview.py            # figure generator (Pillow)
manuscript-swarm/            # companion skill: writing, revision and release — its own SKILL.md (install below)
  SKILL.md  references/  templates/  scripts/  examples/
```

## License

[MIT](LICENSE)
