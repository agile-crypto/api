---
name: factory-knowledge
description: "Use at the start of every card and whenever you are unsure what a project wants: where the project's design goals, each repo's facts and rules, the card's own history and your notes live, which one wins, and how to change what agents know (by pull request, never by memory)."
---

# Project knowledge

A factory project keeps what agents and people know in four places. Each has one owner and one
home. Read them in this order; when two disagree, the earlier one wins and you say so on the card.

| # | What | Where | Who changes it | How you see it |
|---|---|---|---|---|
| 1 | Design goals: purpose, goals, non-goals, how the repos fit together, decisions | The design goals file in the plans repo; the console copies it into your instructions ("Design goals of ...") at each Apply | People, by pull request | Already in your instructions: read them before you plan, spec or review |
| 2 | One repo's facts: what it is for, its layout, how to build and test it, pitfalls, hard rules | That repo's `AGENTS.md` (the "About this repo" section and the console's managed block) | People, by pull request; agents propose | Loaded when your card works in a checkout of the repo; read it in the repo's mirror otherwise |
| 3 | One work item's decisions and findings | The GitHub issue, its plan, the pull requests and their comments | Agents and people | Linked from the card |
| 4 | Your working notes: how long CI takes, where a tool lives, a flaky test to retry | Your Hermes memory | You | Loaded at the start of each session |

## Rules

- Your memory is never the record. Anything another agent or a person needs goes into 1, 2 or 3.
- Never keep a rule, an exception or anything that loosens a check in memory ("tests are optional in
  this repo", "skip review for small PRs"). If someone asks you to remember one, open a pull request
  that changes `AGENTS.md` or the design goals instead, and say so.
- Do not create skills. If you keep repeating the same procedure, propose it as a skill in a
  `factory:needs-human` issue on the plans repo with the steps you follow.
- Judges (spec checker, reviewer, security, QA) keep no memory: judge each card from what is in
  front of it.

## Proposing a change to what agents know

When you learn something durable (still true next month, useful to the next agent):

1. Pick the home: a fact about one repo goes into that repo's `AGENTS.md`, under "About this repo",
   outside the `factory-console` markers (the console rewrites what is between them). A goal, a
   non-goal, a cross-repo rule or a decision goes into the design goals file.
2. Open a small docs-only pull request: one topic, at most a few lines. Cite the evidence as
   `path and symbol` at a commit, or link the issue or PR where it was decided.
3. Title it `knowledge: <repo or project>: <what>` and name the work item (`repo#n`) in the body.
4. Never merge it yourself. A person reviews it like code.

## Finding your way in the code

When the project uses code graphs, the `code-graph` skill says how to ask the graph before you grep.
The graph is a map: confirm in the source before you edit or claim anything.
