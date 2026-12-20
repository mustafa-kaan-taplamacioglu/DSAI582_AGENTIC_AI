# Limitations and Further Improvements, in one place

Kaan, 2026-12-20 20:20: add a Limitations and Further Improvements part to the paper and the
related places, gathered in one place, with no repetition. Status: approved by Kaan on 2026-12-20:
placement 1 (before the Conclusion), with the NEW sentences.

## Goal

One section of the paper holds every limit of the study, each with the step that would address
it where one follows. Nothing of it stays repeated elsewhere in the paper: the Discussion keeps
its readings of the results and points to the section; the Conclusion drops its Future work
paragraph. The README gets a short section with the main items and a pointer, and no other copy.

## Placement (Kaan's choice; pick first)

| | Where | Numbers that change | For | Against |
|---|---|---|---|---|
| **1 (pick)** | New Section IX, after Reproducibility, before the Conclusion | Conclusion IX → X only | Fewest renumbers; the release notes' "Section VIII" stays right; the improvements lead into the Conclusion | Reproducibility sits between Discussion and it |
| 2 | New Section VIII, right after the Discussion | Reproducibility VIII → IX, Conclusion → X | Reads straight on from the Discussion | More numbers cited elsewhere change (release notes, `tests/support/platform.py`'s docstring) |
| 3 | A subsection inside the Discussion, in place of VII-D | Discussion's B–E letters | Matches PA-1's wording (threats inside the discussion) | Least visible; not a section of its own |

PA-1 (`spec/personalized-health-financing.md`) lists threats to validity inside the discussion.
Options 1 and 2 depart from that wording; the spec gets a one-line amendment naming the move.

## Inventory: where it sits now, and what happens to it

| Now | Content | Fate |
|---|---|---|
| VII-D Threats to validity | 14 items | Move, text kept, into the new section's groups |
| VII-B Re-planning the task graph | Planned, not built; why left out | Move, whole, into item D2 |
| IX Conclusion, *Future work* | 7 improvements | Remove; each joins the item of the limit it answers |
| VII-A, "Self-improvement did not reach the test set" | "Three things limit…" and "A loop that re-measures… we did not run one." | Move into item D3; the paragraph keeps its result and points to D3 |
| VII-A(a) | "No equivalence test was run: the interval…"; the untested reading of S's action labels | Stay (they read the results); items C1 and D1 point to them |
| VII-A, "What the parts of P are worth" | The feedback ablation also drops the re-solve | Stays; item C6 points to it |
| VII-A, Post-hoc sensitivity | An analysis | Stays; item D3 points to it |
| VII-E Ethics | "the dental prices follow a published tariff, apart from three implant items, and the other prices are ours" (said again in A1) | Drop that clause; keep "All cases in this study are synthetic" |
| IV "Limits" | Call caps, not limitations | Rename the heading "Caps per case", so it is not read as the limitations |
| IV, live runs | "whether the repair helped was not measured" | Stays (it describes the app) |
| `setup.tex:24`, `repro.tex:54` | `\ref{sec:discussion}` for the unseen phrasings and the adapter fix | Point to `\ref{sec:limits}` |
| VIII Reproducibility | Traces not published; the reference platform | Stay (operational) |

## The new section (`paper/sections/limitations.tex`, `\label{sec:limits}`)

One opening sentence: each item names a limit and, where one follows, the step that would address
it; Section VII gives our reading of the results. Items keep the bold run-in head of today's
list; an improvement starts with *Further improvement.* "moved" = text kept from today's paper;
"NEW" = a sentence written now, for Kaan to approve.

**A. The tasks and the patient**
- A1 Synthetic tasks and a rule-based patient: moved (threat) + improvement moved (Future work:
  real requests, a person in the patient's place, as the app's live mode allows).
- A2 Unseen phrasings: moved. NEW improvement: search words and R's patterns written from the
  seen phrasings alone would make the split a held-out test for them too.
- A3 Internal units reach the patient: moved. NEW improvement: naming the budgets in lira in
  Intake's prompt would test the likely cause.
- A4 One solver behind the yardstick: moved. NEW improvement: an oracle on an independent solver
  would remove the advantage.

**B. The prompts and the models**
- B1 One model for tuning: moved. NEW improvement: prompts tuned for each model would measure
  each at its best, which the study does not.
- B2 Tuning: moved. No improvement.
- B3 Translation: moved. NEW improvement: a tuning step in English would test whether Intake's
  habit comes from the translation.
- B4 Providers: moved. No improvement.
- B5 The local model: moved + improvement moved (Future work: the model's own tokenizer).

**C. Measurement and analysis**
- C1 Power: NEW item, one sentence pointing to VII-A(a), + improvement moved (Future work: harder
  tasks and an equivalence test).
- C2 Descriptive statistics: moved.
- C3 Metric definitions: moved.
- C4 Costs: moved.
- C5 Deviations during the study's runs: moved.
- C2 (placed second, after Power) The feedback ablation: NEW item pointing to VII-A ("the two parts are not separated here");
  NEW improvement: an ablation that drops only one of the two would separate them.

**D. The design**
- D1 Where the action is decided: NEW item pointing to VII-A(a)'s untested reading + improvement
  moved (Future work: an S that sets its action in code).
- D2 The task graph: VII-B moved whole + improvements moved (Future work: a fixed pipeline by
  default, a graph only where needed; re-planning, merged with VII-B's).
- D3 Self-improvement: the threat "The keep rule" + VII-A's three limits, moved and merged (the
  margin's ceiling at 47 of 50 appears once) + one improvement sentence from VII-A's last sentence
  and the Future work, merged (champion re-measured each round, more held-out tasks with a paired
  test in place of a fixed margin, a stronger model as editor) + a pointer to the post-hoc
  paragraph.

Every number stays a `\res` key; the NEW sentences carry no number.

## Other places

- **README:** `## Limitations and further improvements` after "How it is evaluated": one sentence
  pointing to the paper's Section IX, then six one-line items, each limit with its step: the
  synthetic tasks and patient; prompts tuned on Haiku 5.5 alone; little power in P against S;
  per-case graphs added nothing measurable and no re-planning; self-improvement's keep rule; the
  local model's token estimate. No numbers. The README's platform and trace notes stay where they
  are. "Paper (IEEE, 18 pages)" is updated if the count changes.
- **`docs/rubric.md`** (Discussion row): names `limitations.tex`.
- **`spec/personalized-health-financing.md`** PA-1: a one-line amendment (2026-12-20, Kaan) that
  the threats moved to their own section before the conclusion.
- **`tests/evaluation/test_latex.py`** `SECTIONS`: add `limitations` before `conclusion`.
- **The release notes:** a line for the new section, the new commit, the page count.
- **`.claude/updates.md`:** the decision and a Log entry.
- Not touched: the video and `tools/video/script.md` (frozen), `paper/proposal.tex`, old
  `plan/` and `spec/` files.

## Order of work

1. Add `limitations` to `SECTIONS`; run `uv run pytest tests/evaluation/test_latex.py -q` and see
   it fail on the missing section.
2. Write `limitations.tex`, add its `\input` to `main.tex`; remove the moved text from
   `discussion.tex` and `conclusion.tex`; re-point the two refs; trim Ethics; rename "Limits".
3. Build the PDF (tectonic): no overfull box, no undefined reference, no "??" in `pdftotext`;
   read the new section in the extracted text; note the page count.
4. A scratch check: every sentence removed from the Discussion and the Conclusion appears in the
   new section, or is listed here as merged; no sentence appears twice.
5. README, `docs/rubric.md`, the spec line.
6. A fresh-context reader (read-only) checks the diff against this plan: nothing lost, nothing
   repeated, numbers as `\res`, references right.
7. Gate `&&` push; CI green on `main`; move the tag `submission`; rebuild the PDF from a
   `git archive`; upload with `--clobber`; new release notes; read back signed out, compare
   sha256.
8. Log in `.claude/updates.md`.

## Risks

- **Time (riskiest):** about 1 to 1.5 hours to the read-back, on the deadline night. The current
  release stays valid until step 7; the tag moves only after CI is green, so nothing half-done
  ships.
- **A sentence lost or doubled in the move:** step 4 and the fresh reader.
- **"Section ??" in the PDF** after a label changes: step 3.
- **The section-order test** changes with the paper's structure; it is extended, not weakened,
  and seen failing first.
- **The NEW improvement sentences** are design suggestions with no result behind them; each says
  "would", none claims an effect.

## Proof

The failing, then passing, section test; the gate's four outputs; the build log; the extracted
text of the section; the scratch coverage check's output; CI on `main` and on the tag; the
signed-out sha256 of the release PDF matching the local build.

## Follow-up, not in scope

`tests/support/platform.py`'s docstring says "Section VII, Platform"; it is Section VIII today.
