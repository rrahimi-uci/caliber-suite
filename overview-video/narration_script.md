# CALIBER overview video — narration script

**Runtime target:** 10–12 minutes (the render measures each scene's narration and prints the total)
**Voice:** `en-US-AndrewMultilingualNeural` through `edge-tts`, rate `-4%`
**Audience:** technical viewers on LinkedIn: ML and platform engineers, and the leads who approve what agents may do
**Captions:** generated from the narration's word timings; burned into the LinkedIn cut and shipped as `.srt`/`.vtt`

This file is the single source of truth for the narration, the scene order and what each scene shows.
[`generate_video.py`](generate_video.py) parses it:

- Each `## Scene N — Title · Ns` heading starts a scene. The seconds are a planning estimate; the render uses the
  measured narration.
- The blockquote is spoken and captioned.
- The `visual:` comment names the scene in [`scenes/scenes.html`](scenes/scenes.html) that is rendered under it.
- An optional `chapter:` comment starts a chapter in the site player's chapter list.
- An optional `hold:` comment keeps the picture on screen for that many extra seconds after the narration ends, so a
  viewer can finish reading it.

Scenes whose visual is a `footage-*` scene play real recordings of the product. [`capture_demo.py`](capture_demo.py)
makes them against a running stack seeded by [`seed_demo.py`](seed_demo.py).

**The story.** One team and one job, start to finish: Maya's support-automation team and the refund requests it
handles every day.

- The opening names three places their workflow breaks: a flaky upstream service, a stale policy answer, and changes
  nobody can trace.
- Each part of the video then fixes one of them in the product, on screen.
- The close comes back to the same three.

Write the narration with real product names and spellings ("CALIBER", "MLflow", "./start.sh"). `PRONUNCIATIONS` in
`generate_video.py` respells the few terms the voice gets wrong, for synthesis only. Captions and visual cues keep the
real spelling.

---

## Scene 1 — The problem · 42 s

> Meet Maya. Maya runs support automation at a software company, and refund requests arrive all day. The team's workflow validates each ticket, looks up the customer's account, checks the refund policy, and decides: approve it, or send it to a person. In production, it breaks in three places. When the account service has a bad minute, runs crash with an error nobody can read. The help center still says fourteen days, while the policy now says thirty. And when someone changes a step on Friday, nobody can say on Monday what is live, who approved it, or how to undo it.

<!-- visual: problem -->
<!-- chapter: The problem -->
<!-- hold: 1.2 -->

**On screen:**

- "Maya · support automation" and the refund pipeline: Ticket → Validate → Look up account → Check policy → Decide →
  Approve / Person.
- Three red break points land on it as they are named:
  - **503 from the account service → run crashes**
  - **FAQ: 14 days · Policy: 30 days**
  - **Friday change → who, what, how to undo?**

---

## Scene 2 — What CALIBER is · 24 s

> CALIBER is an open-source control plane for AI agents and workflows. It runs beside MLflow and governs what they are made of: prompts, tools, skills, workflows and knowledge bases. Each one moves through the same loop: author, test, evaluate, review, apply, and roll back. Let's fix Maya's three problems with it.

<!-- visual: intro -->
<!-- chapter: What CALIBER is -->

**On screen:**

- The CALIBER wordmark and "Open-source control plane for AI agents".
- Five asset chips.
- The loop **Author → Test → Evaluate → Review → Apply → Roll back** lights up step by step.

---

## Scene 3 — Build the workflow · 50 s

> Maya starts in Workflows. This is refund intake, opened in Workflow Studio. Each box is a node: start, validate the ticket, check the order reference, look up the account, decide, and the final output. Select a node, and the inspector shows exactly what it runs. The lookup is an HTTP request to the account service. Validate and decide are Python, sandboxed, with a timeout. The palette holds thirty-one node types, from agents and routers to human approvals, error boundaries and knowledge queries.

<!-- visual: footage-build -->
<!-- chapter: Build, run and inspect a workflow -->
<!-- hold: 1.0 -->

**On screen:** the real editor.

- The six-node graph.
- The `lookup` node selected, the inspector showing **API request · `GET http://127.0.0.1:8780/accounts`**.
- The `decide` node's Python.
- The component palette.

Label: **Build**.

---

## Scene 4 — Validate and publish · 22 s

> Before anything runs, Validate checks the whole graph: every connection, every input, every setting. This version is published, so it is read-only. Any change Maya makes becomes a new version, and the old one stays exactly as it was.

<!-- visual: footage-validate -->
<!-- hold: 1.0 -->

**On screen:**

- **Validate** → "Valid.", and the Problems panel reading **No problems**.
- The banner **"This version is published and read-only"** with **Restore as draft**.

Label: **Validate · publish**.

---

## Scene 5 — Run and inspect · 46 s

> Now run it. The Run Monitor takes a real ticket: a forty-eight dollar refund for an item that arrived damaged. A worker picks the run up from the queue, and it completes: approved, eligible for automatic approval. Open the execution debugger and every step is there, with its inputs, its outputs and how long it took. Here, the account lookup returned the customer's tier: premium. And every run leaves an MLflow trace, listed in Observability beside every other agent and workflow run.

<!-- visual: footage-run -->
<!-- hold: 1.2 -->

**On screen:**

- Run Monitor: ticket F01 pasted, **Run**, status **completed**, output `decision: approve · ELIGIBLE_AUTO_APPROVE`.
- The Execution Debugger's step list and the `lookup` step's response (`tier: premium`).
- **Operate → Observability** with the run's trace.

Label: **Run · inspect**.

---

## Scene 6 — A real failure · 46 s

> Then the account service has a bad minute. Same workflow, next ticket, and the run fails. CALIBER pins it down automatically. Recovery diagnostics names the node that failed, decide, and the error: a missing key called tier. But the debugger shows the real cause, one step earlier. The account lookup got a five oh three: service unavailable. The lookup node didn't fail. It passed the bad response on, and decide tripped over it.

<!-- visual: footage-fail -->
<!-- chapter: A self-healing loop -->
<!-- hold: 1.2 -->

**On screen:**

- Ticket F32 (account `A-9001`), **Run**, status **failed**.
- Recovery Diagnostics: current node `decide`, `KeyError: 'tier'`.
- Execution Debugger: the `lookup` step's response, **status 503**, `{"error": "account service unavailable"}`.

Label: **Detect · diagnose**.

---

## Scene 7 — A retry is not a fix · 24 s

> Retry is one click, and CALIBER links the attempts, so you can see attempt two of two. It fails the same way, because a retry runs the same code on the same input. Retries help with a transient fault. This one is a fault in the workflow itself.

<!-- visual: footage-retry -->
<!-- hold: 1.0 -->

**On screen:**

- **Retry**.
- Retry Lineage reads **Attempt 2 of 2**.
- The new run fails at the same node.

Label: **Retry · same code, same result**.

---

## Scene 8 — The fix, proven · 44 s

> So Maya writes the fix as version two. Compare versions shows exactly what changed: three nodes. Version two treats a failed lookup as data. When the account service is down, the ticket goes to manual review, with the upstream status attached. Run the same ticket on version two: completed, manual review, account lookup failed, upstream five oh three. From now on, an outage no longer crashes the run. It routes the ticket to a person.

<!-- visual: footage-fix -->
<!-- hold: 1.2 -->

**On screen:**

- Versions → **Compare versions** v1 → v2: three modified nodes.
- The run of F32 on v2: **completed**, `decision: manual_review · ACCOUNT_LOOKUP_FAILED · upstream_status 503`.

Label: **Fix · prove**.

---

## Scene 9 — What heals itself, and what needs you · 46 s

> So what does CALIBER handle by itself, and when do you step in? By itself, it pins every failure to a node and keeps the trace. It re-runs a node that has a retry policy. An error boundary returns a fallback instead of failing the run. If a worker dies mid-run, the run goes back on the queue, and an HTTP call that already went out is replayed from the ledger, never sent twice. A person writes the fix, publishes it, and decides any rollback. You see all of it in the Run Monitor, Observability, the recovery console and the audit log.

<!-- visual: heal -->
<!-- hold: 1.5 -->

**On screen:** three columns.

- **Automatic:**
  - pins the failure to a node and keeps the trace;
  - re-runs a node with a retry policy;
  - an error boundary returns a fallback;
  - a dead worker's run is requeued, and outbound HTTP is replayed from the ledger, never re-sent.
- **A person:**
  - writes and publishes the fix;
  - decides a rollback;
  - settles an effect nobody can vouch for.
- **Where you see it:** Run Monitor · Observability · Releases → Recovery console · Audit log.

---

## Scene 10 — Knowledge: retrieval with citations · 50 s

> Problem two is the policy. Maya's team loads eleven policy documents into a knowledge base. CALIBER chunks them, embeds them with a local model, and builds an entity graph, and the build shows every stage. Now ask what agents get asked every day: a customer charged on February twentieth asked for a refund on March tenth. Are they inside the window? In hybrid mode, keyword and vector search together, Claude answers only from the retrieved text: no. The charge came before March first, so the old fourteen-day window applies. And every claim cites its source.

<!-- visual: footage-kb -->
<!-- chapter: RAG, GraphRAG and the gateway -->
<!-- hold: 1.5 -->

**On screen:**

- Knowledge Bases → `support-policies`: 11 documents, 27 chunks.
- The build stepper: Queued → Extract → Chunk → Embed → Graph → Index → Ready.
- Explore → Query in **hybrid** mode.
- The answer (Claude) and its **Citations** `[1] refund-policy.md …`.

Label: **Standard retrieval · hybrid**.

---

## Scene 11 — GraphRAG · 42 s

> GraphRAG adds relationships. CALIBER extracts the entities in every chunk and links the ones that appear together, and you can inspect that graph. Graph retrieval expands from the question's entities to connected chunks. That pays off when an answer spans linked facts across documents, like every system, team and policy one incident touches. Ask the same refund question in graph hybrid mode, though, and the citations drift to data retention and remote work. On short policy text, generic entities connect everything.

<!-- visual: footage-graph -->
<!-- hold: 1.2 -->

**On screen:**

- Explore → Graph: the version's entity graph.
- Query in **graph_hybrid** mode with the same question: the citations now include `data-retention-policy.md` and
  `remote-work-policy.md`.

Label: **GraphRAG · graph hybrid**.

---

## Scene 12 — Choose by measurement · 38 s

> So don't choose by name. Measure. Calibrate runs forty-one questions with known sources against each mode. On this corpus, dense and hybrid both find the right document in the top three for every question, and hybrid ranks it highest. Graph hybrid recalls eighty-seven percent. So the support workflow uses hybrid, and a knowledge query node pins that choice into the workflow's version. Reach for graph retrieval when your questions follow relationships, and let calibration confirm it.

<!-- visual: kb-choose -->
<!-- hold: 1.5 -->

**On screen:**

- The calibration results on the recorded stack (41 questions, top 3):

  | Mode | Recall@3 | nDCG@3 |
  | --- | --- | --- |
  | Dense | 1.00 | 0.96 |
  | Hybrid | 1.00 | 0.98 |
  | Graph hybrid | 0.87 | 0.81 |

- A rule of thumb:
  - **Hybrid** for policy, FAQ and exact-term lookups;
  - **Graph retrieval** when questions follow relationships across documents;
  - **Calibrate** to decide.
- The workflow node `knowledge_query` with `retrieval_modes: [hybrid]`.

---

## Scene 13 — The gateway · 44 s

> Models change too. The LLM Gateway page shows the MLflow AI Gateway CALIBER is connected to. Each endpoint is a stable name, like chat anthropic, mapped to a provider and a model, here Claude Sonnet five point five. Routing is opt-in: point CALIBER's model calls at the gateway, and workflow agents call the name, so swapping the model behind it is a configuration change, not a code change, and provider keys stay in the gateway. Pricing turns tokens into cost: add a price for Claude Sonnet, and Usage reports requests, errors, latency, tokens and spend from CALIBER's traces.

<!-- visual: footage-gateway -->
<!-- hold: 1.2 -->

**On screen:**

- Integrations → LLM Gateway, status **Reachable**, CALIBER routing **Direct to provider** (routing is opt-in through
  `CALIBER_LLM_BASE_URL`).
- The Endpoints table: `chat-anthropic` → anthropic · `claude-sonnet-5-5`, `chat-openai`, ….
- Pricing: a row added for `claude-sonnet-5-5` ($0.002 / $0.01 per 1K tokens).
- Usage: requests, error rate, p50/p95, tokens, cost.

Label: **Gateway · pricing · usage**.

---

## Scene 14 — A new tool, from Aria · 30 s

> Problem three is change itself, and the fastest changes now come from AI. Maya's team needs a reusable refund-eligibility tool for its agents. Instead of writing it by hand, they ask Aria, CALIBER's built-in copilot, running here on Claude. At the first level, Ask first, Aria writes the code, the schema and the tests, and stops at a draft.

<!-- visual: footage-ask-first -->
<!-- chapter: Governed change: Aria and autonomy -->

**On screen:** the real web app.

- Ask Aria opens beside the Tools page (model chip: Sonnet 5.5) and the request is typed.
- Aria's real turn, with the model wait fast-forwarded and marked.
- The drafts list: the tool at **Draft**, with only **Validate** left.

Label: **1 · Ask first — you run every gate**.

---

## Scene 15 — Approve for me · 20 s

> Switch to Approve for me, and Aria validates the draft and runs its tests in a sandbox, a separate process with hard limits. It stops at tested. Approving and publishing still wait for a person.

<!-- visual: footage-approve-for-me -->

**On screen:**

- The draft reaches **Tested**, with **Approve** left for the person.
- Aria's step list reads Drafted · Validated · Tested.

Label: **2 · Approve for me — Aria validates and tests**.

---

## Scene 16 — Agent review · 22 s

> Agent review adds a second identity: a reviewer agent, with approver rights and none of Aria's conversation, checks the exact draft and its test results. Any edit voids its decision. A person still publishes.

<!-- visual: footage-agent-review -->

**On screen:** the draft reaches **Approved** by the reviewer agent, and **Publish** is still the person's.

Label: **3 · Agent review — an agent approves, you publish**.

---

## Scene 17 — Full autonomy · 26 s

> At Full autonomy, a separate release identity publishes. Author, reviewer and publisher are three identities, and the review and the publish each land in the audit log under their own name. Even here, the model can never call approve or publish itself. Autonomy is a dial, and the agent levels stay off until you name those identities.

<!-- visual: footage-full-autonomy -->
<!-- hold: 1.0 -->

**On screen:**

- The draft reaches **Published**.
- The audit log, filtered to Aria's drafts: `aria-reviewer` (`review_assistant_draft`) and `aria-release`
  (`publish_draft`) on separate rows.

Label: **4 · Full autonomy — distinct identities, full audit trail**.

---

## Scene 18 — The SDK and CLI · 40 s

> Everything you've seen in the UI is also an API. The CALIBER SDK is a typed Python client, with no server dependencies, for services and CI jobs. This script finds refund intake, submits the ticket that failed earlier to the newest version, and waits: completed, manual review. The SDK retries only safe reads, never a write, and run submission takes an idempotency key. caliberctl, the CLI built on it, makes exit codes the interface. Three means a person has to act. Four means a quality gate said no.

<!-- visual: sdk -->
<!-- chapter: The SDK and CLI -->
<!-- hold: 1.5 -->

**On screen:**

- `sdk_demo.py` (the real file) and its real output against the recorded stack: `WR-… v2 completed` and the
  manual-review JSON.
- A `caliberctl` card with exit codes **0 done · 3 a person has to act · 4 a quality gate said no · 5 still running**.

---

## Scene 19 — LangGraph and the OpenAI Agents SDK · 66 s

> How does this fit with LangGraph or the OpenAI Agents SDK? Both are open-source libraries for building agents. LangGraph gives you a stateful graph with checkpoints, interrupts and replay, so a failed run can resume. The Agents SDK gives you agents, tools, handoffs, guardrails, sessions and tracing, and can pause a run for a tool approval. They govern what happens inside a run. CALIBER works one layer up: it governs changes to the prompts, tools, workflows and knowledge an agent uses, with evaluation, approval, audit and rollback. LangChain covers that layer with LangSmith, its commercial platform. OpenAI shut down its hosted prompt objects and evals on November thirtieth, and now tells teams to version prompts in their own repo, with review and evals. So combine them. Keep your runtime, and let CALIBER decide which version of each asset goes live. CALIBER's own workflow runtime can already run agent steps on the Agents SDK.

<!-- visual: frameworks -->
<!-- chapter: Compared with LangGraph and the Agents SDK -->
<!-- hold: 1.5 -->

**On screen:** three columns.

- **LangGraph** (MIT): StateGraph, checkpointers, `interrupt()`, time travel. Governance: LangSmith, proprietary.
- **OpenAI Agents SDK** (MIT): agents, tools, handoffs, guardrails, sessions, tracing, `needs_approval`. Hosted
  prompt objects and evals shut down 30 Nov 2026.
- **CALIBER** (Apache 2.0): versioned assets, evaluation gates, approval levels, audit, rollback.

A band underneath: **Inside a run → the framework · Changes to what the run uses → CALIBER**. Then **Combine:** your
runtime plus CALIBER-governed assets; CALIBER's agent steps can run on the Agents SDK.

---

## Scene 20 — Back to Maya · 40 s

> Back to Maya. The account service still has bad minutes, but now a failed lookup becomes a manual review with the evidence attached, and every failure is pinned to a node, in a trace. Policy questions are answered from the current policy, with citations, using the retrieval mode the numbers chose. New tools arrive through Aria, at the level of autonomy the team picked. And every change is versioned, reviewed, audited, and one step from rollback. That's what Maya's team can now build, run, and recover with CALIBER.

<!-- visual: close -->
<!-- chapter: What Maya's team has now -->
<!-- hold: 1.5 -->

**On screen:**

- The opening pipeline again, its three red break points turning green one by one:
  - **503 → manual review, evidence attached**
  - **cited answer from the current policy**
  - **every change versioned, reviewed, audited, reversible**
- Then **Build · Run · Recover**.

---

## Scene 21 — Try the alpha · 22 s

> To try it, clone the repo, add a model key, and run ./start.sh. One script brings up the whole stack on your laptop, and the walkthrough and twenty-one hands-on labs, including the two this story came from, take it from there.

<!-- visual: cta -->
<!-- chapter: Try it -->
<!-- hold: 2.0 -->

**On screen:**

- `github.com/rrahimi-uci/caliber-suite` and `rrahimi-uci.github.io/caliber-suite`.
- The three commands: `git clone …`, `cp .env.example .env`, `./start.sh`.
- "Alpha · Apache 2.0".

---

## Claims and where they were checked

Every claim above was checked against `main` and a running stack on 2026-12-10/11. Keep this list in step with the
narration.

| Claim | Evidence |
| --- | --- |
| Open source, Apache 2.0, a standalone service beside MLflow (over HTTP, with its own database); prompts, tools, skills, workflows, knowledge bases; author → … → roll back | `LICENSE`; `README.md` "What CALIBER is"; `docs/start/alpha-scope.md`; `deploy/caliber/compose.yaml` |
| The refund workflow (validate, check_reference, lookup over HTTP, decide, output), the tickets and the stand-in account service | Cookbook lab 09 assets (`docs-site/cookbooks/09-workflow-debugger-self-healing-lab/`), seeded by `seed_demo.py`. The account service is a stand-in, not a real system |
| Workflow Studio inspector, Validate, published versions are read-only, 31 node types | `caliber-ui/src/pages/WorkflowEditor.tsx`; `api/workflowTypes.ts:30-61`; recorded footage |
| Run Monitor, queued runs picked up by a worker, Execution Debugger per-step inputs/outputs/duration, MLflow trace in Observability | `WorkflowRunDebugger.tsx`; `WorkflowRunTracePanel.tsx`; `pages/Observability.tsx`; recorded footage |
| F32 fails at `decide` with `KeyError: 'tier'` after the lookup got a 503; a retry (attempt 2 of 2) fails the same way | Lab 09 README steps 6–7; `caliber/tests/test_cookbook_09_self_healing.py`; recorded footage |
| Version 2 (three changed nodes) completes F32 as `manual_review`, `ACCOUNT_LOOKUP_FAILED`, `upstream_status 503` | Lab 09 `assets/workflow/patch/decide.py`; recorded footage; `sdk_demo.py` output |
| Automatic: node retry policy, error boundary fallback, dead-worker lease recovery, effect-ledger replay (never re-sent) | `workflows/manifest.py:227-234`; `workflows/runtime.py:9742-9889`, `8367-8450`; `orchestrator/workflow_run_worker.py:748-802`; `workflows/effect_ledger.py`; `docs-site/m-19-runbook.md:332` |
| A person: the fix, publish, rollback, resolving an indeterminate effect; visible in Run Monitor, Observability, Recovery console, audit log | `docs-site/m-19-runbook.md:22-23`; `m-65-recovery-runbook.md`; `pages/Releases.tsx:560-774` |
| Eleven policy documents (lab 06 `dataset/sources/`, 11 files). Knowledge base: chunk, embed locally (all-MiniLM-L6-v2), entity graph, build stages, hybrid = BM25 + vectors, citations | `knowledge/service.py`, `graph.py`, `embeddings.py`; `KnowledgeBases.tsx` stepper; recorded footage |
| The refund-window answer (14-day window for a charge before 1 March 2026) | `refund-policy.md` §2 (lab 06 corpus); the answer Claude gave on the recorded stack |
| Graph hybrid drifts to unrelated policies on this corpus; the graph links co-occurring heuristic/spaCy entities | `knowledge/graph.py:254-258`; lab 06 README ("graph_hybrid is worse here"); recorded footage |
| Calibration: Recall@3 dense 1.00, hybrid 1.00, graph hybrid 0.87; nDCG@3 0.96 / 0.98 / 0.81 | Calibration runs `KBTR-8b005292`, `KBTR-d38c5ebf`, `KBTR-17995467` on the recorded stack (41 lab 06 questions, top 3) |
| Gateway: external MLflow AI Gateway, stable endpoint names, routing opt-in via `CALIBER_LLM_BASE_URL`, keys stay in the gateway, pricing, usage from traces | `docs-site/m-10-gateways.md`; `caliber-ui/src/components/gateway/GatewayEndpointsTab.tsx`; `config.py`; `deploy/mlflow-gateway/gateway.yaml`; `routes/gateway.py:20-23`; recorded footage |
| Aria levels, sandbox, reviewer and release identities, audit rows, model never calls approve/publish | `assistant/models.py`, `service.py`, `reviewer.py`, `agent_tools.py`; recorded footage (needs PR #1249 for Claude) |
| SDK: typed client, only `httpx` + `typing-extensions`; retries idempotent methods only, never a POST; idempotency key; caliberctl exit codes 0/3/4/5 | `sdk/caliber-sdk/README.md`; `sdk/caliber-cli/README.md`; `overview-video/sdk_demo.py` (run against the stack) |
| CALIBER can run workflow agent steps on the OpenAI Agents SDK | `workflows/promoter.py` (`workflow_api == "agents_sdk"` → `OpenAIAgentsWorkflowExecutor`); `workflows/openai_agents_compat.py` |

## External references (checked 2026-12-10)

- **LangGraph:**
  - Overview, "low-level orchestration framework and runtime for long-running, stateful agents":
    <https://docs.langchain.com/oss/python/langgraph/overview>
  - Persistence and checkpointers: <https://docs.langchain.com/oss/python/langgraph/persistence>
  - Interrupts: <https://docs.langchain.com/oss/python/langgraph/interrupts>
  - Time travel: <https://docs.langchain.com/oss/python/langgraph/use-time-travel>
  - Licence MIT: <https://github.com/langchain-ai/langgraph>
- **LangSmith** is proprietary ("No. LangSmith is proprietary software"): <https://docs.langchain.com/langsmith/faq>.
  Prompt & Context Hub: <https://docs.langchain.com/langsmith/prompt-context-hub>
- **OpenAI Agents SDK:**
  - Agents, tools, handoffs, guardrails, sessions and tracing; MIT: <https://github.com/openai/openai-agents-python>,
    <https://openai.github.io/openai-agents-python/>
  - Human in the loop (`needs_approval`, `RunState`): <https://openai.github.io/openai-agents-python/human_in_the_loop/>
- **OpenAI hosted features shut down.** Reusable prompt objects shut down on 30 Nov 2026, and OpenAI says to "Move
  versioning to your repo using git commits, PR review, and tests or evals":
  <https://developers.openai.com/api/docs/guides/prompting/migrate-from-prompt-object>,
  <https://developers.openai.com/api/docs/deprecations>

**Claims deliberately not made:**

- that LangGraph or the Agents SDK lack governance features (LangSmith has many; the SDK leaves them to the
  application);
- that CALIBER repairs a workflow by itself;
- that a CALIBER gate is unbypassable;
- that knowledge-base answers or Aria go through the gateway (in this release they call the provider directly).
