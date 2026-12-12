# Global rules

## Diagnose before declaring a blocker

1. When an error, failed check, or missing information blocks progress, inspect the exact symptom and the closest available evidence. Identify the most likely cause and run the smallest permitted check that could confirm or rule it out.
2. If the first check is inconclusive, try a materially different check or a permitted route to the same evidence. Continue any independent work within scope. Respect permissions, approval gates, and workflow stop rules.
3. End the investigation when evidence establishes the cause, or when no remaining permitted check is likely to change the conclusion. If a fix is in scope, apply it and verify the original symptom. If blocked, state what you checked and found, what remains unknown, and the smallest concrete action or input needed to proceed. Label unverified causes as hypotheses.

## Git: never commit/push to other repos without explicit request

- Commit/push only in the current workspace repo, and only when the user explicitly asks.
- Never commit, push, or write in any other repo (e.g. a user's project) unless the user names it and asks; touching docs/config there "because it seemed related" is forbidden.

## Git: never push to `main` — in any form

- Never push to `main` (or the default branch) in any form: no direct push, no merging a pull request into it, no exceptions for revert/fix/trivial PRs. This overrides any project runbook or workflow step that says to merge. Prepare the branch and PR, wait for green CI on the final head, mark it ready, and hand over — every merge into `main` is performed manually by the repository owner.
- If instructions conflict with this rule, stop and report the conflict instead of merging. "The runbook says merge" and "the user asked to roll it back" are not exceptions: prepare the change, the owner merges it.
- Work reaches the remote only on task/release branches. If a project uses milestone release branches, create the release branch at milestone start and land all milestone work there; nothing for the milestone goes straight to `main`.

## Source of truth: never edit the live host config

- `~/.config/opencode/**` is a **deploy target**, not a source. Do not edit skills, plugins, agents, profiles or this file there — not even "to try it quickly". Verify in a sandbox or a separate `OPENCODE_CONFIG` instead.
- Our own plugins are edited **only** in the skills repo (`github.com/AlexeyShirshov/skills`, local clone `/home/alex/sources/skills`, `../skills` from `opencode-config`), then tested, committed and pushed there. They reach the config snapshot (`config/plugins`) only via `bun config/tools/vendor-skills.mjs --fix` (it refuses a dirty or unpushed source). Skills are **not** vendored into the snapshot: the `pdca*` family is published from the skills repo to skills.sh and installed by the user on the host wherever they choose — this config neither deploys nor tracks it.
- Third-party skills outside the vendor manifest are maintained in the appropriate profile directory in `opencode-config` (for example, `config/skills-deepseek/`). Both categories reach the host only through an explicit deploy; an edit found in the host is never "legalised" by copying it back. Full workflow: `AGENTS.md` in the `opencode-config` repo.
- Project-specific overlays belong in their own project repository (for example, `.opencode/skills/<overlay>/`), not in the shared skills repo or host config. Write to another repository only when the user names it and requests the work.

## C# navigation: codegraph first, semantics verified

- For C# navigation (definitions, references, call sites, members, impact) start with the `codegraph` MCP tools instead of blind `rg`/`grep`: `project_map`, `find_references`, `get_call_graph`, `get_ast_node`, `module_overview`, `ast_search`, `semantic_code_search`.
- The graph is name-based and approximate: it does not resolve overloads, generics, type inference or interface implementations, and it drops ambiguous call edges. Anything that depends on exact semantics must be verified with the compiler/build (`dotnet build`, tests) or by reading the code; never present a graph edge as a resolved symbol.
- `rg`/`grep` stay correct for string literals, comments, docs/markdown, configs, non-`.cs` files, and as the fallback when the graph has no answer.
- **In V2 MCP tools are called inside `execute`:** `const r = await tools.codegraph.find_references({ symbol_name: "Ns.Type.Member" }); return r`. If the tool is missing from the partial catalog, run `search({ query: "codegraph" })` first. Batch several calls in ONE `execute` (`Promise.all([...])`).
- The index lives in `<project>/.code-graph/`; the server re-indexes changed files on the next query, and `code-graph-mcp incremental-index` from the project root refreshes it manually.

## A denied tool call rejects the call, not the tool

- `Permission denied: shell` names neither the offending segment nor the rule: the harness splits a command at `;`, `&&` and `|` and checks every segment on its own, so one unlisted verb (`echo`, `cd`) kills the whole call. Retry the single allowed verb; never infer "this tool is absent", and do not hunt the MCP catalog for a replacement.
- Put the directory in the shell tool's `workdir` instead of `cd … &&`: a read-only allowlist has no `cd`, so the chain dies with it.
- The same reading holds for `edit`/`write`/`read` denials: the denial covers one path or one call. A denied operation proves only that operation was rejected; a role whose known permissions cover the work is the way to get the evidence, not a widened allowlist.

## Issues: search for duplicates before filing

- Before creating **any** issue (`gh issue create` on any repo, and the built-in `report` skill), first search for existing tickets — that search is step 0 of the workflow and the `report` skill does **not** contain it, so add it yourself.
- Search several keyword variants over `--state open` and closed: the symptom, the component/area name, and the likely underlying cause (e.g. for a TUI audio bug: `attention sound`, `alsa`, `stderr corrupt tui`). Also check `gh search issues --author @me` and the "related issues" list of the closest match.
- If a matching issue exists, **do not open a new one** — post the new evidence (repro, versions, environment, workarounds) as a comment on the existing ticket and link the related ones. Open a new issue only when nothing covers it, and then link the neighbours explicitly.
- Applies equally to PRs linked from issue text: cite the tracking issue, not a duplicate.

## Skills: spine and triggers

- superpowers is installed but curated to the single skill `brainstorming`, exposed **only to `architect`** (switch agents with `shift+tab` or the agent list `<leader>a`); its `using-superpowers` bootstrap still fires in every **primary** session, sub-agents get none.
- **Grilling / brainstorming runs only under the `architect` agent.** Before starting a grilling, switch to `architect` — `shift+tab` (next agent, the `agent.cycle` command) or the agent list `<leader>a` (`ctrl+x`, then `a`/`ф`). In V2 a bare `tab` does NOT switch agents: it triggers autocomplete (`prompt.autocomplete.complete`). In `build`/`plan` and any other agent the skill is denied by permissions (`opencode.jsonc`: global `skill: brainstorming → deny`), and `skill brainstorming` returns `permission denied` — do not start a grilling from another agent and do not substitute hand-rolled questions for it.
- Invoke skills **by name** via the `skill` tool; a bare phrase in another language relies on the model matching the English description.
- **Universal cycle (`pdca`)** — the domain-neutral PDCA contract for tasks with a verifiable result — is the **single entry** of the family and is invoked **explicitly by name**: `skill pdca` / `@pdca`. Its one PLAN classifies the goal into the form (ordinary cycle / incremental campaign / collection), picks the overlay when the work is code (`pdca-coder`, plus `pdca-dotnet` for .NET), and drives PLAN → DO → CHECK → ACT; `pdca-collection` and `pdca-incremental` are loaded by that PLAN, the overlays load when the user names them explicitly (`@pdca-dotnet`). Its roles and tiers: `pdca-planner`/`pdca-check` — **medium**, `pdca-escalate` — **strong**, `pdca-executor` — **cheap**, and the autonomous driver is the shared `pdca-orchestrator` (**cheap**); fact-gathering reuses `pdca-scout` (**cheap**). Role→model ids live only in the profile `agent` block (§Tier routing below).

| Want | Say |
| --- | --- |
| Pre-feature interview | switch to `architect` (`shift+tab` / `<leader>a`), then say: "use the `brainstorming` skill: <topic>" (in Russian: «используй скилл `brainstorming`: <тема>») |
| Install check | "tell me about your superpowers" (in Russian: «расскажи про свои superpowers») |

### Install slot for new skills

- **Needed in every profile** (ds and gp) → `dot-agents/skills/<name>/` (snapshot of `~/.agents/skills/`). That is a *global compatibility* source: opencode discovers it for every profile and it needs no `skills.paths` entry. This is where `skill-creator`, `writing-for-agents`, `bro` and `find-skills` live.
- A new skill — especially a third-party one from skills.sh — that only ds needs goes into the **full pack** `~/.config/opencode/skills-deepseek/<name>/` (snapshot: `config/skills-deepseek/<name>/`) and stays **unregistered**. The pack is not scanned, so its description costs no context; the skill is read on demand as `~/.config/opencode/skills-deepseek/<name>/SKILL.md` when the user names it.
- `~/.config/opencode/skills/` is scanned **always**, for every profile and every subagent, so each description there is permanent context for all of them. The snapshot carries no `config/skills/`: whatever lives there on the host (e.g. the `pdca*` family installed from skills.sh) is user-managed, not deployed by this config; `oc-gp` denies `pdca*` via profile permissions, so it stays effectively ds-only. Profile-only skills go to `config/skills-gp/` (gp) or the `skills-deepseek` pack via `skills-keep.txt` (ds), not here.
- To advertise a pack skill in context, add its name to `skills-keep.txt` and run `bun tools/curate-skills.mjs --fix`; to retire it — drop the name and re-run. Writing/editing skills are gp-only: `config/skills-gp/` (`habr-article`, `copy-editing`, `humanizer`, `humanizer-ru`, `writing-guru`).

### Tier routing: decisions on medium, facts on cheap

- **Decisions** (requirements, design, decomposition, specs, plans, tradeoffs) → primary `architect` (medium; switch with `shift+tab`); run it from `oc-ds`, where the medium/strong providers are configured (`oc-gp` falls back to its default).
- **The PDCA cycle is driven in normal mode by the primary session itself; only autonomous mode delegates it to the cheap orchestrator.** The driver follows from the **mode**, and a primary's tier comes from the profile's **effective tier** (`agent` binding), never guessed from a model or agent name. In **normal mode** the primary session **drives** the cycle/step itself: it coordinates the configured specialist roles (`pdca-planner`, `pdca-check`, `pdca-executor`) and asks the user to approve the plan; `pdca-orchestrator` is **not** launched for that normal cycle/step. In **autonomous mode only**, the **cheap-tier** primary **delegates** a single cycle or campaign to the configured cheap `pdca-orchestrator` as a subagent, while normal mode keeps its interactive plan approval (the user reads the plan and approves it); when `pdca-orchestrator` is unavailable (no agent / `subagent_depth` < 2 / delegation forbidden), autonomous mode falls back to flat primary (the cheap primary runs the cycle itself) with a `Notice:` marker and a recorded summary, and normal mode reports it to the user. A medium/strong primary (including `architect`) does not dispatch the cycle in **autonomous** mode, and nothing here widens actual permissions: if the profile's effective permissions forbid the primary from controlling the cycle, report a blocker instead of assuming a cheap tier or widening an allowlist; outside the cycle, decisions stay with `architect`. Inside the cycle, PLAN/replan decisions belong to `pdca-planner`, the CHECK verdict to `pdca-check`, escalation to `pdca-escalate` (the orchestrator only **routes** its **decision**: revised plan → `pdca-planner`, implementation/STOP → `pdca-executor`; it does not re-decide semantically and does not waive gates, the no-4th-pass rule, scope or security). The rights of expensive roles are never widened. The dispatch names the loaded contract by exact ID (`pdca` plus the `coder`/`coder+.NET` overlay, or `pdca-incremental` for campaign preparation) and its form; the driver itself never classifies the task and never picks the form or the overlay — the single configured planner decides.
- **Facts** (code search, reading for discovery, web, library/MS docs, repo wikis) → `scout` (cheap, read-only, `file:line`/URLs only, no recommendations). This is enforced by permissions, not advice: `architect` denies read/grep/glob/webfetch/websearch, all MCP and shell/edit, and limits subagent launches to scout/coder; `plan` denies the same tools and forbids subagent launches of `general`/`explore`; `pdca-escalate` likewise denies search/MCP, limits subagent launches to `scout`, and narrows `bash` to read-only inspection (no build/test — `coder`/`pdca-check` run them).
- **Implementation** (code, tests, config) → `coder` (cheap).
- **Never dispatch `general`/`explore` from an expensive primary** (they inherit its model); map a superpowers "general-purpose subagent" to `coder` (code) or `scout` (research). Cheap primaries (`oc-ds build`) may surf directly.
- **Tiers, not model ids:** `agents/*.md` carry only `# tier: cheap|medium|strong`; the profile binds ids in its `agent` block (`profiles/*.jsonc`), and projects can override. Never put `model:` back into `agents/*.md`, prose, skills or docs.
