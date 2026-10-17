# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

Coursework for DSAI 582 – Agentic AI (Boğaziçi University, Institute for Data Science &
Artificial Intelligence). The source for everything below is `CourseOutline DSAI 582.pdf`.
The outline says course materials will be updated during the semester. If a newer instructor
handout disagrees with the outline, the handout is the current requirement.

The course assumes Python, with PyTorch or TensorFlow for deep learning.

## Deliverables that produce work here

- **Assignments (3)** — 15% of the grade together. The outline gives no details; take
  requirements from each assignment's own handout.
- **Final project** — 30%, demonstrated in Week 14. Three parts, 10% each:
  1. **Agent system development** — a functional agentic AI system with a reasoning/planning
     pipeline, tool integration, and an execution and feedback loop.
  2. **Experimental evaluation** — quantitative or task-based, with a comparison against
     baseline systems.
  3. **Research paper (IEEE style)** — problem formulation, methodology, results and
     discussion.

Because parts 2 and 3 are graded, the agent has to be runnable against the baselines on the
same tasks, and the numbers it produces are what the paper's results section reports.
Application areas named in the outline: healthcare, automation, decision support.

## Course topics by week

Use this to match an assignment to the material it covers.

- Weeks 1–3: what defines an agent; transformer LLMs, prompting, in-context learning,
  reasoning with LLMs
- Weeks 4–7: tool use and external APIs, retrieval and grounding, reasoning and
  decision-making, memory and context management
- Weeks 8–9: multi-agent architectures (sequential, parallel, hierarchical), communication
  and coordination
- Weeks 10–11: task planning and decomposition, structured reasoning, workflows and
  orchestration
- Weeks 12–13: code-executing agents, multimodal agents, human-in-the-loop, evaluation
- Week 14: project demonstrations

Primary readings are recent papers from NeurIPS, ICML, ICLR and ACL on reasoning-action
frameworks, tool-augmented models, retrieval-augmented systems, and planning and multi-agent
systems.
