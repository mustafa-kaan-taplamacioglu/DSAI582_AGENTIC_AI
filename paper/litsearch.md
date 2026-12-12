# Recorded literature search: the research gap (W1 step 9)

Run 2026-10-18 by a read-only research agent. Claude checked the key citations the same day.

## The claim tested

> No published study tests a multi-agent LLM system that combines (a) preference elicitation,
> (b) a constraint solver for the plan and (c) code-enforced data partitions between agents,
> against single-agent and solver baselines, in a regulated, health-sensitive planning domain.

**Verdict: PARTLY CONFIRMED.** No study combining all of these was found. Each element has
prior art.

The evidence is weak in three ways:
- The search was a general web search, not direct queries of arXiv, OpenReview or Semantic
  Scholar.
- Many hits were seen only as snippets.
- Health-economics venues were not searched.

**Wording for the paper.** Do not write "first" or "no study has". Use:

> To our knowledge, prior work addresses these elements separately: LLM-plus-solver planning
> (Hao et al., 2025), preference elicitation (Zhao et al., 2025), and information-flow control
> for agents. We do not find a prior evaluation that combines them in a multi-agent system
> against single-agent and solver-only baselines on healthcare payment planning.

## How each citation was checked

The **Checked** column in the source table below uses these labels:

| Label | Meaning |
|---|---|
| **Claude** | I opened the page on 2026-10-18 and read the quoted text. |
| **Agent** | The agent opened the page. |
| **Snippet** | Seen only in search results. Unverified; do not cite a number from it. |

## Query log (all 2026-10-18, WebSearch)

| # | Exact query |
|---|---|
| 1 | TravelPlanner: A Benchmark for Real-World Planning with Language Agents Xie ICML 2024 final pass rate 0.6% |
| 2 | LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks Kambhampati ICML 2024 |
| 3 | Hao Large Language Models Can Solve Real-World Planning Rigorously with Formal Verification Tools NAACL 2025 SMT unsat core |
| 4 | Why Do Multi-Agent LLM Systems Fail? Cemri MAST venue |
| 5 | PrefEval Do LLMs Recognize Your Preferences? Evaluating Personalized Preference Following in LLMs |
| 6 | Tran Kiela 2026 single-agent LLM matches multi-agent equal thinking tokens |
| 7 | Kim error propagation multi-agent LLM systems without central verification amplification |
| 8 | LLM agents loan underwriting credit decision multi-agent |
| 9 | LLM agent medical billing patient payment plan healthcare financing |
| 10 | LLM planning constraint solver CP-SAT MILP feedback loop multi-agent |
| 11 | LLM agents preference elicitation hidden user preferences clarifying questions planning benchmark |
| 12 | multi-agent vs single-agent LLM equal budget blackboard architecture |
| 13 | information flow control access control partitioned memory between LLM agents data minimisation privacy |
| 14 | fairness counterfactual invariance testing LLM credit lending decisions |
| 15 | MASCA multi-agent credit assessment LLM arXiv |
| 16 | (extended) multi-agent LLM healthcare financing OR "payment plan" OR "medical debt" constraint solver preference elicitation privacy partition |
| 17 | Kim "Towards a Science of Scaling Agent Systems" error amplification independent agents centralized coordination |
| 18 | Kim 2025 multi-agent LLM errors propagate without verification "central" verifier independent agents amplify errors arXiv |

Each query returned about 9–10 titles. The agent also opened six pages:
- arxiv.org/abs/2402.01622
- arxiv.org/html/2402.01622v4
- sites.google.com/view/llm-rwplanning
- github.com/yih301/LLM_Formal_Travel_Planner
- arxiv.org/abs/2609.02092
- arxiv.org/abs/2512.08296

## Sources cited in the intent and the plan

| Work | Venue | URL | Checked | What it supports |
|---|---|---|---|---|
| Xie et al., *TravelPlanner* | ICML 2024, PMLR 235:54590–54613 | https://arxiv.org/abs/2402.01622 | Agent | The 0.6% final pass rate is GPT-4-Turbo with ReAct in the **two-stage** setting (Table 3: validation 0.6, test 0.6). Sole-planning Direct GPT-4-Turbo reaches 4.4%. |
| Hao, Chen, Zhang, Fan, *LLMs Can Solve Real-World Planning Rigorously with Formal Verification Tools* | NAACL 2025, Vol. 1 (Long Papers), pp. 3434–3483 | https://aclanthology.org/2025.naacl-long.176/ | Claude | The abstract has "sound and complete satisfiability solvers", 93.9% success, and o1-preview at 10%. The repo yih301/LLM_Formal_Travel_Planner has **no licence file** (agent opened), so H is re-implemented, not copied. |
| Kambhampati et al., *LLM-Modulo* position paper | ICML 2024, PMLR 235:22895–22907 | https://arxiv.org/abs/2402.01817 | Snippet | Generate-and-critique with external verifiers. |
| Cemri et al., *Why Do Multi-Agent LLM Systems Fail?* (MAST) | NeurIPS 2025 (venue from snippet) | https://arxiv.org/abs/2503.13657 | Snippet | 14 failure modes in 3 categories. Trace counts differ between versions, so cite a specific version. |
| Zhao et al., *Do LLMs Recognize Your Preferences?* (PrefEval) | ICLR 2025 (venue from snippet) | https://arxiv.org/abs/2502.09597 | Snippet | 3,000 preference–query pairs, 20 topics. |
| Kim et al., *Towards a Science of Scaling Agent Systems* | arXiv 2512.08296 (v1 9 Dec 2025, v3 8 Apr 2026), no venue | https://arxiv.org/abs/2512.08296 | Claude | Abstract: "architectures without centralized verification tend to propagate errors more than those with centralized coordination"; relative performance "ranges from +80.8% on decomposable financial reasoning to -70.0% on sequential planning". The "17.2× vs 4.4×" figures seen in snippets are **not** in the abstract; do not cite them. |
| Tran and Kiela, *Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets* | arXiv 2604.02460 (2 Apr 2026, v2 11 Apr 2026), no venue | https://arxiv.org/abs/2604.02460 | Claude | Abstract: "SAS consistently match or outperform MAS on multi-hop reasoning tasks when reasoning tokens are held constant." |

## Other related work found (not yet checked; snippets unless marked)

**Credit and finance**
- MASCA, multi-agent credit assessment, ACL REALM workshop: https://arxiv.org/abs/2507.22758
- MADeN, debt-collection negotiation: https://arxiv.org/abs/2502.18228

**Fairness**
- Process-aware fairness diagnosis for LLM multi-agent decision systems, hiring domain, no
  solver, elicitation or partitions (**agent opened**): https://arxiv.org/abs/2609.02092
- Gender-flip prompts on German Credit: https://arxiv.org/abs/2407.18454
- CAFFE: https://arxiv.org/abs/2512.16816

**Preference elicitation**
- ADAPT: https://arxiv.org/abs/2504.04040
- Latent preferences: https://arxiv.org/abs/2510.17132
- Clarifying questions for preference elicitation: https://arxiv.org/abs/2510.12015

**LLM plus solver**
- LLM-written CP-SAT versus PDDL: https://arxiv.org/pdf/2606.00981

**Information-flow control for agents**
- https://arxiv.org/abs/2505.23643
- https://arxiv.org/pdf/2609.14003
- APPA (NeurIPS 2026 listing): https://arxiv.org/abs/2607.24625
- https://arxiv.org/pdf/2608.01719

**Blackboard architectures**
- Salemi et al., not an equal-budget study: https://arxiv.org/abs/2510.01285

**Error propagation (alternatives to Kim)**
- https://arxiv.org/abs/2603.04474
- *Hallucination Snowball* (Singh & Pawar, ICML 2026)

**Vendor patient-billing agents** (Druid, Lorikeet, Collectly, Cedar): product pages, not
studies.

## Closest prior work, and what it does not do

1. **Hao et al. (2025).**
   - Does: the LLM translates the task into constraints, a solver plans, and unsat cores repair
     infeasible queries.
   - Does not: use multiple agents, interactive elicitation, data partitions, or a regulated
     domain. Its baselines are LLM-only.
2. **LLM-Modulo (2024).**
   - Does: argues for generate-and-critique loops with external verifiers.
   - Does not: run a domain study.
3. **MASCA.**
   - Does: multi-agent credit scoring with a bias analysis.
   - Does not: use a solver, elicitation or partitions (snippet).
4. **Kim et al. (2025) and Tran and Kiela (2026).**
   - Does: the single-agent versus multi-agent question.
   - Does not: involve a solver, elicitation, partitions or a regulated domain.
5. **Information-flow control for agents.**
   - Does: enforces information flow in code.
   - Does not: use a solver or elicitation, or evaluate on financing (snippets).

## Not yet checked: what would settle each point

| Point | What would settle it |
|---|---|
| Venues of MAST, PrefEval and LLM-Modulo | Open the proceedings pages. |
| Hao et al.'s solver (Z3?) | Read `requirements.txt` in the repo and the solver section of https://arxiv.org/pdf/2404.11891v3. |
| Direct database queries | arXiv: `all:"payment plan" AND all:LLM AND all:agent`; Semantic Scholar: "LLM agent medical billing constraint solver". |
| Health economics | PubMed or JAMIA: `"large language model" AND ("medical debt" OR "patient financial assistance")`. |
| Credit fairness under ECOA / Regulation B | Scholar: `"counterfactual" "LLM" ("ECOA" OR "Regulation B")`. |

Each must be re-opened before it is cited in the paper.

## Re-checked for the paper (Claude, 2026-10-19)

Each source the paper cites was opened again on 2026-10-19 before it was cited. The quotes are
from the abstract page.

| Key | Work and venue as the page shows it | What the paper uses |
|---|---|---|
| `travelplanner` | Xie et al., *TravelPlanner*; page comment "ICML 2024 (Spotlight)" | GPT-4 "only achieves a success rate of 0.6%". The page says success rate, not final pass rate. |
| `hao2025` | Hao, Chen, Zhang, Fan; NAACL 2025, Vol. 1, pp. 3434–3483 | "sound and complete satisfiability solvers"; 93.9% against o1-preview's 10% |
| `llmmodulo` | Kambhampati et al.; ICML 2024, PMLR 235 (journal reference on the page) | "combine the strengths of LLMs with external model-based verifiers" |
| `mast` | Cemri et al., *Why Do Multi-Agent LLM Systems Fail?*; arXiv 2503.13657 v3 (26 Oct 2025), **no venue on the page** | "14 unique modes, clustered into 3 categories" |
| `prefeval` | Zhao et al.; page comment "Accepted at ICLR 2025 as oral presentation" | 3,000 preference–query pairs over 20 topics; infer, memorise and adhere to preferences |
| `kim2025` | Y. Kim et al., *Towards a Science of Scaling Agent Systems*; arXiv 2512.08296 v3 (8 Apr 2026), no venue. The author count on the page is 19 or 20. | "architectures without centralized verification tend to propagate errors more than those with centralized coordination" |
| `trankiela2026` | Tran and Kiela; arXiv 2604.02460 v2 (11 Apr 2026), no venue | "SAS consistently match or outperform MAS on multi-hop reasoning tasks when reasoning tokens are held constant" |
| `fides` | Costa et al., *Securing AI Agents with Information-Flow Control*; arXiv 2505.23643 v2 (3 Sep 2025), no venue | it "tracks confidentiality and integrity labels, deterministically enforces security policies" |

Extra quotes the paper uses, read on the same pages on 2026-10-19:
- `hao2025`: "the best LLM OpenAI o1-preview can only find viable travel plans with a 10%
  success rate".
- `llmmodulo`: LLM-Modulo frameworks are described as a "tighter bi-directional interaction
  regime".
- `prefeval`: "infer, memorize and adhere to user preferences" in long-context conversations.
- `fides`: "tracks confidentiality and integrity labels, deterministically enforces security
  policies".

## References of §III–V (checked 2026-10-19)

| Key | Checked how |
|---|---|
| `react` | Yao et al., arXiv 2210.03629. The arXiv page says v3 (10 Mar 2023) is the "ICLR camera ready version". OpenReview and dblp blocked automated access, so the venue year is not checked; the entry cites the arXiv version. |
| `wilson1927` | Crossref, DOI 10.1080/01621459.1927.10502953: JASA 22(158):209–212, 1927 |
| `newcombe1998` | Crossref: Statistics in Medicine 17(22):2635–2650, 1998 |
| `mcnemar1947` | Crossref, DOI 10.1007/BF02295996: Psychometrika 12(2):153–157, 1947 |
| `holm1979` | Wikipedia's reference list: Scand. J. Statist. 6(2):65–70, 1979, JSTOR 4615733, MR 0538597. The JSTOR page did not load; the first name is not checked, so the entry gives "S. Holm". |
| `ortools` | OR-Tools 9.15.6755, the installed version, released on PyPI on 2026-01-14. The project gives no citation of its own. |
| `reg29363` | Regulation 29363, Annex 1, checked at the primary source in `data/rules/FACTCHECK.md` (2026-10-18) |

## Re-checked after the instructor's comment (2026-10-26)

The instructor asked us to verify the proposal's novelty sentence. That sentence read: "To our
knowledge, no prior evaluation combines these elements in a multi-agent system against
single-agent and solver-only baselines on healthcare payment planning." He asked for a Google
Scholar search, double-checked with GPT and Claude.

**How it was checked**
- **The search:** Kaan ran it in the Claude desktop app. Its queries are not recorded in this
  repository.
- **The opening:** Claude Code opened each work that the search's answer cited, on 2026-10-26,
  through its arXiv page or its Crossref record.
- **Not done here:**
  - Claude Code did not query Google Scholar itself.
  - Whether another work does both things stays scoped by the wording "We found".

| Key | Work, as the source shows it | Checked at | Does | Does not |
|---|---|---|---|---|
| `lawless2024` | Lawless et al., "I Want It That Way", ACM TiiS 14(3), 2024 | Crossref, DOI 10.1145/3685053 (pages 1–33, no article number in the record) | pairs LLMs with constraint programming to elicit preferences iteratively, for meeting scheduling | compare several agents with one; health or credit |
| `ceyhan2026` | Ceyhan, "ParetoChat", arXiv 2610.23062 v1, 16 Oct 2026 | arXiv abstract page | invokes an optimization system and iteratively elicits feedback; is itself a multi-agent architecture | compare with a single-agent baseline (it benchmarks against DESDEO interactive methods); health or financing |
| `ou2025` | Ou, Vaduguru, Fried, arXiv 2508.12981 v1, 18 Aug 2025 | arXiv abstract page | compares a multi-agent system with a single-agent baseline on TravelPlanner | use a solver; elicit preferences |
| `xu2026` | Xu et al., "Rethinking the Value of Multi-Agent Workflow", arXiv 2601.12307 v1, 18 Jan 2026 | arXiv abstract page | compares multi-agent workflows with one agent on seven benchmarks | use a solver; elicit preferences |

**Closest work:** ParetoChat. It shares three elements: several agents, an optimization solver,
and preference elicitation. It has no single-agent comparison and no healthcare or payment
domain.

**Wording now in the proposal (Section I):**

> We found studies that elicit preferences with a solver [lawless2024, ceyhan2026] or test
> several agents against one [ou2025, xu2026], but none that does both, and none on healthcare
> payment plans.

**Done 2026-12-12:** `sections/related.tex` now carries the same wording, with the same four
sources.

## Self-improving instructions (2026-12-12)

For the model study's related work. Each work was opened at its arXiv abstract page or its
repository on 2026-12-12 by a fetching agent of Claude Code; title and authors are copied as the
page shows them. No search was run: these are well-known works chosen by Claude, so the
paragraph makes no claim of novelty.

| Key | Work, as the source shows it | Checked at | What the paper says it does |
|---|---|---|---|
| `zhou2022` | Zhou, Muresanu, Han, Paster, Pitis, Chan, Ba, "Large Language Models Are Human-Level Prompt Engineers", arXiv 2211.01910 v2 (10 Mar 2023; v1 3 Nov 2022) | arXiv abstract page | an LLM proposes candidate instructions; the one with the best score is kept |
| `yang2023` | Yang, Wang, Lu, Liu, Le, Zhou, Chen, "Large Language Models as Optimizers", arXiv 2309.03409 v3 (15 Apr 2024); comments: ICLR 2024 | arXiv abstract page | the prompt holds earlier solutions with their values; the LLM proposes new ones |
| `fernando2023` | Fernando, Banarse, Michalewski, Osindero, Rocktäschel, "Promptbreeder: Self-Referential Self-Improvement Via Prompt Evolution", arXiv 2309.16797 v1 (28 Sep 2023) | arXiv abstract page | evolves task-prompts and "is also improving the mutation-prompts that improve these task-prompts" |
| `autoresearch` | Karpathy, autoresearch, GitHub README (quote dated March 2026) | the repository page | the agent edits only `train.py`, trains for a fixed 5 minutes, "keeps or discards" by `val_bpb`; `program.md` "is edited and iterated on by the human" |
