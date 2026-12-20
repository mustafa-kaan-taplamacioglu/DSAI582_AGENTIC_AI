# The project video: scenes and narration

`build.py` reads this file. Each scene is a `## <number> <name> | <seconds>` heading followed by
its narration. `{spoken|shown}` gives the speech one spelling and the captions another.
HTML entities in a shown spelling are decoded for the captions. HTML comments name the source of each number and are neither spoken nor shown. The seconds add
up to 299, so the video lasts 4:59.

voice: Samantha

## 1 title | 11
Medivade: a multi-agent planner that turns a patient's request into a healthcare payment plan,
keeps the consumer-credit rules, and never lets health data reach the credit decision. I am
{Mustafa Kaan Tahplamah-juh-oh-loo|Mustafa Kaan Taplamac&#305;o&#287;lu}, and this is my final project for
{D S A I five eighty-two|DSAI 582}, Agentic AI, at {Boh-ah-zee-chee|Boğaziçi} University.

## 2 problem | 24
Clinics in Turkey let patients pay for dental work, physiotherapy, therapy, aesthetics and some
medicines in instalments. The clinic has to turn a short request into a plan that fits the
patient's budget, its four financing products and the consumer-credit regulation, with its taxes
and limits. The catch: patients rarely say everything. Some preferences surface only when a plan
breaks them, and a health note must never reach the credit decision. A plan counts as a success
only if it keeps every stated and unstated preference, breaks no rule, and costs no more than the
plan an oracle computes from the hidden truth.

## 3 architecture | 33
This is the system, P. An Orchestrator, a language model, plans each case as a task graph in
JSON, and a plain Python dispatcher runs it, with guards in code. Four language-model agents and
two code agents do the work, through typed tools. Intake reads the request, searches the
catalog, and asks the patient what is missing. Clinical, the only agent that ever sees the health
note, builds the treatment pathway, or escalates a red flag. Credit is code: it scores the
applicant's form, which has no health field. The Planner prices the pathway and calls a
{C P SAT|CP-SAT} solver, which returns a plan, or the preferences that conflict. Compliance, also
code, checks every plan against the financing rules, and the Explainer writes to the patient.
Violations and counters feed back to the Planner, for up to four rounds.

## 4 start | 13
The app has seven pages. Start here is a guide for a first visit: it checks what this computer
has, each provider's key, set or not, never its value, Ollama for the local model, and the traces
to replay, and says how to add what is missing. Reproducing the paper's results needs no key at
all.

## 5 live | 55
Now a live case. On the New case page I pick the model, here Claude Haiku 5.5, the model of the
main evaluation, and P's own task graph; the fixed pipeline is the other choice. I fill in an
example, a rehabilitation request with a monthly limit, a down payment and a due day, together
with the applicant's form, and send it to P. Intake matches the request to a treatment in the
catalog, Credit computes the envelope without ever seeing health data, and the Planner prices the
pathway and calls the solver. The two budgets cannot both hold, so the solver's infeasibility
core names the two that conflict, and P asks me, the patient, which one matters less. I answer in
plain words. P softens the monthly limit and keeps the down payment, offers that plan, and I
accept it. The decision is a counter-offer, because the plan breaks a wish I stated, and the
explanation names that trade-off. Every amount, the down payment, the term, the rate and each
instalment with its taxes, comes from the tools; no language model wrote a number. The trace then
opens step by step: the task graph the Orchestrator emitted, every agent's tool calls, and each
round of the feedback loop, with what triggered it. The run cost about half a cent, from a budget
whose guard refuses any call past its cap.

## 6 replay | 23
Any run can be replayed from its trace, with no model call. Test case five is a negotiation in
an unseen phrasing: the patient hides two budgets and reveals each only in a counter. Round one
puts everything up front, and the patient asks for at most two thousand lira up front. Round two
meets that, but the monthly amount is too high, so the patient counters again. Round three keeps
two thousand down and stays under one thousand a month, and the patient accepts, at exactly the
oracle's cost. The paper walks through this case round by round.

## 7 evaluation | 50
<!-- runs/results/test-v2/report.json via paper/generated/numbers.tex: P.success 88.0, S.success
91.0, P-feedback.diffabs 17.5, P-solver.diffabs 55.0, P-plan.diffabs 3.0, R.of 126/200,
R-gold.of 200/200, P.faithful 98.9, S.faithful 85.0. -->
The evaluation was pre-registered, and its code frozen with a git tag, before any of its test
runs. Eight systems, the rows of every table, ran on two hundred synthetic test tasks. P is
Medivade. S is a single ReAct agent: one model that reasons, calls the same tools as P, solver
included, and decides the action itself. Three ablations each remove one part of P: P-plan
replaces the per-case task graph with one fixed pipeline, P-feedback plans once with no feedback
loop, and P-solver lets the Planner choose the plan's terms with no solver. NoTools is one model
with no tools, which computes every amount itself. R reads the request with hand-written rules
and no model, and R-gold is R given the hidden truth, an upper bound. P solved 88 percent and S
91; the difference is not significant, but S often submits a correct plan under the wrong
action, which P decides in code. Without the feedback loop and its re-solve, P loses 17.5 points;
without the solver, 55, both significant after Holm's correction; the fixed pipeline comes within
3. R solves 126 of 200, and R-gold all 200, so reading the request is the hard part. P's
explanations matched the tools in 98.9 percent of cases, against 85 for S.

## 8 models | 53
<!-- runs/results/models/summary.md; paper/generated/table-loops.tex, table-engines.tex;
numbers-models.tex: models spend 55.29. -->
Two more questions: does this hold on other models, and can the agents improve their own
instructions? A second pre-registration ran the same evaluation on seven models: Haiku, GPT-6
Luna, DeepSeek, {Mee-mo|MiMo}, Qwen 3.8, {G L M|GLM}, and a small Qwen model, four and a half
billion parameters in Ollama's default four-bit build, run locally with thinking off. This table
gives each model's host and price; DeepSeek ran on a third-party host, since OpenRouter's
no-data-collection rule excluded its maker's. With the original instructions, S solved as many
tasks as P or more on most models, significantly more on Qwen 3.8 and the local model; P led
significantly on none. Self-improvement changes only the prompt files, never a model: each round,
an Improver on the same model reads the failures on fifty training tasks and rewrites one file;
the edit is kept only if it solves at least four more of fifty held-out tasks it never sees, and
twice it rewrites its own instructions, which makes the loop recursive. Five of fourteen loops
kept an edit, on {Mee-mo|MiMo}, Qwen 3.8 and {G L M|GLM}; none changed test success
significantly. Four loops started at 47 or more, where a gain of four is impossible. The local
model solved far fewer tasks, and the harness's cautious token estimate refused many of its
requests. The six remote models cost about fifty-five dollars.

## 9 limits | 13
The paper gathers its limits in one section, each with the step that would address it: synthetic
tasks and a rule-based patient, prompts tuned on Haiku alone, little power to tell P from S, a
task graph written once, and a keep rule measured once. Next come real requests, an equivalence
test, re-planning and a re-measured champion.

## 10 review | 13
A person stays in the loop. Every case that escalates, for a red flag or for no feasible plan,
waits in the review queue, where a person approves the escalation or overrides it with a note;
the scorer never reads it. A person can also take the patient's place in any live run.

## 11 close | 11
The results rebuild offline, with no key: code frozen by tags, two pre-registrations with every
deviation listed, and every number in the paper generated from the result files and checked by a
test. The code, the paper and this video are in the repository. Thank you.
