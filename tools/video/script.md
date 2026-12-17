# The project video: scenes and narration

`build.py` reads this file. Each scene is a `## <number> <name> | <seconds>` heading followed by
its narration. `{spoken|shown}` gives the speech one spelling and the captions another.
HTML entities in a shown spelling are decoded for the captions. HTML comments name the source of each number and are neither spoken nor shown. The seconds add
up to 299, so the video lasts 4:59.

voice: Samantha

## 1 title | 12
Medivade: a multi-agent planner that turns a patient's request into a healthcare payment plan,
keeps the consumer-credit rules, and never lets health data reach the credit decision. I am
{Mustafa Kaan Tahplamah-juh-oh-loo|Mustafa Kaan Taplamac&#305;o&#287;lu}, and this is my final project for
{D S A I five eighty-two|DSAI 582}, Agentic AI, at {Boh-ah-zee-chee|Boğaziçi} University.

## 2 problem | 29
Clinics in Turkey let patients pay for dental work, physiotherapy, therapy, aesthetics and some
medicines in instalments. The clinic has to turn a short request into a plan that fits the
patient's budget, the clinic's financing products and the consumer-credit regulation, with its
taxes and limits. The catch: patients rarely say everything. Some preferences surface only when a
plan breaks them, and a health note must never reach the credit decision. So the task needs
language understanding, questions to the patient, a constrained plan, rule checks, and feedback
to act on: exactly what agentic systems promise. A plan counts as a success only if it keeps
every stated and unstated preference, breaks no rule, and costs no more than the best plan an
oracle can find.

## 3 architecture | 35
This is the system, P. An Orchestrator, a language model, plans each case as a task graph in
JSON, and a plain Python dispatcher runs it, with guards in code. Four language-model agents and
two code agents do the work, through typed tools. Intake reads the request, searches the
catalog, and asks the patient what is missing. Clinical, the only agent that ever sees the health
note, builds the treatment pathway, or escalates a red flag. Credit is code: it scores the
applicant's form, which has no health field, and returns the credit envelope. The Planner prices
the pathway and calls a {C P SAT|CP-SAT} solver, which returns a plan, or the preferences
that conflict. Compliance, also code, checks every plan against the financing rules,
and the Explainer writes to the patient. Violations, counters and rejections feed back to the
Planner, for up to four rounds.

## 4 live | 63
Now a live case in the app, running on Claude Haiku 5.5. I fill in an example, a rehabilitation
request with a monthly limit, a down payment and a due day, together with the applicant's form,
and send it to P. Intake matches the request to a treatment in the catalog, Credit computes the
envelope without ever seeing health data, and the Planner prices the pathway and calls the
solver. The two budgets cannot both hold, so the solver's infeasibility core names the two
that conflict, and P asks me, the patient, which one matters less. I answer in plain words.
P softens the monthly limit and keeps the down payment, offers that plan, and I accept it. The
decision is still a counter-offer, because the plan breaks a wish I stated, and the explanation
names that trade-off. Every number in it is checked against the tools, and the instalment table
comes entirely from tools: the down payment, the financed amount, the term, the monthly rate and
the instalment, priced with the consumer-credit taxes. No amount here was written by a language
model, and no agent but Clinical can read a health note. The run's trace then opens step by
step: the task graph the Orchestrator emitted, every agent's tool calls, and each round of the
feedback loop, with what triggered it. This run cost about half a cent, from a budget file whose
guard refuses any call past its cap.

## 5 replay | 25
Any run can be replayed from its trace, with no model call. Test case five is a negotiation in
an unseen phrasing: the patient hides two budgets and reveals each only in a counter. Round one
puts everything up front, and the patient asks for at most two thousand lira up front. Round two
meets that, but the monthly amount is too high, so the patient counters again. Round three keeps
two thousand down and stays under one thousand a month, and the patient accepts, at exactly the
oracle's cost. The paper walks through this case, with each round's trigger, plan and outcome.

## 6 evaluation | 42
<!-- runs/results/test-v2/report.json via paper/generated/numbers.tex: P.success 88.0, S.success
91.0, S.p 0.418, P-feedback.diffabs 17.5, P-solver.diffabs 55.0, P-plan.diffabs 3.0, R.of 126/200,
R-gold.of 200/200, P.faithful 98.9, S.faithful 85.0, P.kind.negotiation 14/15, S 9/15. -->
The evaluation was pre-registered, and its code frozen with a git tag, before any test run. On
two hundred synthetic test tasks, scored by an oracle and an independent checker, P solved 88
percent, and S, a single ReAct agent with the same tools, 91 percent. The difference is not
significant: the McNemar p is 0.418. But their failures differ: S often submits a correct plan
under the wrong action, which P decides in code. The ablations are clear. Without the feedback
loop, P loses 17.5 points; without the solver, 55 points, both significant after Holm's
correction. A fixed pipeline in place of per-case task graphs comes within 3 points. A rule-based
reader solves 126 of 200; given the hidden truth, the same rules solve all 200, so reading the
request is the hard part. P's explanations were faithful to the tools in 98.9 percent of cases,
against 85 for S, and P solved 14 of 15 negotiations, against 9. A health-blind check added an unrelated health
note to twenty cases, and no credit envelope computed twice ever changed.

## 7 models | 60
<!-- runs/results/models/summary.md; paper/generated/table-loops.tex. -->
Then two questions: does this hold on other models, and can the agents improve their own
instructions? A second pre-registration ran the same evaluation on seven models: Haiku, GPT-6
Luna, DeepSeek, {Mee-mo|MiMo}, Qwen 3.8, {G L M|GLM}, and a small Qwen model of about four and a
half billion parameters, running locally through Ollama. With the original instructions, S
solved as many tasks as P or more on most models, and significantly more on Qwen 3.8 and on the
local model. P was significantly better on none. For self-improvement, an Improver agent on the
same model reads the failures on fifty training tasks and edits one instruction file per round.
An edit is kept only if it solves at least four more of fifty held-out tasks, and twice the
Improver rewrites its own instructions, which makes the loop recursive. {Mee-mo|MiMo} and
{G L M|GLM} kept an edit in both loops, and Qwen 3.8 in one; {G L M's|GLM's} single agent went from
42 to 50 of 50 held-out tasks. Haiku, GPT-6 Luna and DeepSeek kept none: four of their loops started at 47 or more,
where a gain of four is impossible. On the test set, no kept edit made a significant difference.
The local model solved far fewer tasks, its loops kept no edit, and many of its requests were
refused as too large, by the harness's conservative token estimate rather than by the model itself. Every model ran
under a spending cap approved in advance, and the six remote models cost about fifty-five
dollars in all.

## 8 review | 19
Finally, a person stays in the loop. Every case that escalates, for a red flag or for no
feasible plan, waits in a review queue, where a person approves the escalation or overrides it
with a note. The decision is recorded beside the run, and the scorer never reads it. The same app lets a
person take the patient's place in a live run, as you saw, run P on sample cases with the
simulated patient, and replay any run step by step.

## 9 close | 14
Everything is reproducible: code frozen by tags, two pre-registrations with every deviation
listed, and every result in the paper generated from the traces and checked by a test. The paper also states
the limits: synthetic tasks, a rule-based patient, prompts tuned on one model, and fifty
held-out tasks per loop. The code and the paper are in the repository. Thank you.
