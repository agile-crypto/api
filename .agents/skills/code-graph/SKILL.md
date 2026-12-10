---
name: code-graph
description: "Use before grepping or reading many files in a repo: build or refresh the repo's graphify knowledge graph and ask it where something is defined, who calls it, what a change affects and how a flow runs; then read only what it points to."
---

# Navigating code with graphify

A graphify graph indexes a repo's files, types, functions, calls and imports. One query answers
"where is X", "who calls X" or "what breaks if X changes" in a small result, instead of many greps
and whole-file reads. Ask the graph first, then read only the ranges it names.

## Where the graphs are

- In the factory, the supervisor keeps a read-only mirror of every project repo (your instructions
  name the folder, usually `/opt/data/repos/<org>/<repo>`) and rebuilds its graph within minutes of a
  push to the default branch: `<mirror>/graphify-out/graph.json`. Questions about the code as merged:
  run from the mirror, or pass `--graph <mirror>/graphify-out/graph.json`.
- Across repos ("who implements core's interface", "which SDKs use this message"): the merged graph
  your instructions name, usually `/opt/data/repos/_merged/<project>/graph.json`, with `--graph`.
- Your card's worktree (`<mirror>/.worktrees/<card>`): after you change code, run `graphify update .`
  there to see your own changes (incremental, code only, no model calls). It writes `graphify-out/`,
  which git ignores in these checkouts.
- Never edit a mirror or run `graphify update` in one: the supervisor owns them.
- Outside the factory (a person's own checkout): `graphify update .` from the repo root builds it.
- `graphify` missing from the PATH: say so on the card and fall back to `git grep` and reading files.
  Do not install tools yourself. `graphify-out/` is never committed or put in a pull request.

## Questions

```bash
graphify query "how does <feature> work"                  # broad context (BFS)
graphify query "trace <entry> to <storage>" --dfs         # one path (DFS)
graphify query "..." --budget 3000                        # raise when the answer says TRUNCATED
graphify explain "<Symbol>()"                             # a node and its neighbours
graphify affected "<Symbol>()" --depth 2                  # who depends on it: impact of a change
graphify path "<A>()" "<B>()"                             # shortest path between two symbols
graphify god-nodes --top 15                               # the hubs: start here in a new repo
```

Labels: functions end in `()`, methods start with `.` (`.Sign()`), types are bare. An "ambiguous"
match means the name exists in several packages: use a more specific label.

## Using the answer

1. Note the `src=` file and `loc=` line of the nodes that matter.
2. Read just those ranges. The graph is a map, not the ground truth: confirm in the source.
3. Fall back to grep or the language server when the call goes through an interface or a function
   value (the graph cannot resolve those), when you need every textual occurrence (strings, error
   messages), or when the file type is not indexed (protos, Markdown, YAML).
4. Say on the card which questions you asked the graph, so a reviewer can repeat them.

## Keeping the repo's map in AGENTS.md current

When the graph shows that the repo's layout no longer matches the "About this repo" section of its
`AGENTS.md` (a package moved, a new top-level folder, a hub that changed), propose the fix by a
docs-only pull request as the `factory-knowledge` skill describes.
