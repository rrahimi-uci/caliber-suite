# CALIBER overview video — narration script

**Runtime target:** 5–7 minutes (the render measures each scene's narration and prints the total)
**Voice:** `en-US-AndrewMultilingualNeural` through `edge-tts`, rate `+0%`
**Audience:** technical viewers on LinkedIn: ML and platform engineers, and the leads who approve what agents may do
**Captions:** generated from the narration's word timings; burned into the LinkedIn cut and shipped as `.srt`/`.vtt`

This file is the single source of truth for the narration, the scene order and what each scene shows.
[`generate_video.py`](generate_video.py) parses it: each `## Scene N — Title · Ns` heading starts a scene (the
seconds are a planning estimate; the render uses the measured narration), the blockquote is spoken and captioned,
the `visual:` comment names the scene in [`scenes/scenes.html`](scenes/scenes.html) that is rendered under it, and
an optional `chapter:` comment starts a chapter in the site player's chapter list.
Scenes whose visual is a `footage-*` scene play real recordings of the product made by
[`capture_demo.py`](capture_demo.py) against a running stack.

Write the narration with real product names and spellings ("CALIBER", "MLflow", "./start.sh"). `PRONUNCIATIONS` in
`generate_video.py` respells the few terms the voice gets wrong only for synthesis; captions and the visual cues keep
the real spelling.

---

## Scene 1 — Hook · 19 s

> Friday at five, someone tweaks the prompt behind your support agent. By Monday, it's approving refunds it shouldn't. Who changed it? What did it score? How fast can you undo it? With CALIBER, every change is scored, approved by a person, and one click from rollback.

<!-- visual: hook -->
<!-- chapter: The problem -->

**On screen:** a prompt diff appears with a timestamp, a refund-accuracy figure drops in red, then three questions
stack up ("Who changed it?", "What did it score?", "How do I undo it?") and are answered by three green checks:
**Scored · Approved by a person · One click to roll back.**

---

## Scene 2 — What CALIBER is · 21 s

> CALIBER is an open-source control plane for AI agents. It runs beside MLflow and governs what an agent is made of: prompts, tools, skills, workflows and knowledge bases. Each one moves through the same loop: author, test, evaluate, review, apply, and roll back.

<!-- visual: intro -->
<!-- chapter: What CALIBER is -->

**On screen:** the CALIBER wordmark and "Open-source control plane for AI agents"; five asset chips; the loop
**Author → Test → Evaluate → Review → Apply → Roll back** lights up step by step.

---

## Scene 3 — One request · 17 s

> Let's follow one real request. Our support team needs a tool that decides whether a refund is allowed. Instead of writing it by hand, we ask Aria, CALIBER's built-in copilot, running here on Claude.

<!-- visual: footage-request -->
<!-- chapter: One request, four levels of autonomy -->

**On screen:** the real web app. Ask Aria opens beside the Tools page (model chip: Sonnet 5.5) and the request is typed into the panel.
Label: **The request**.

---

## Scene 4 — Level 1: Ask first · 21 s

> At the first level, Ask first, Aria writes the tool's code, its schema and its test cases, and stops at a draft. Every gate after that is yours: validate, test, approve and publish.

<!-- visual: footage-ask-first -->

**On screen:** Aria's real turn (the model wait is fast-forwarded and marked), then the drafts list: the tool with status **Draft** and only a **Validate** button, the first gate, left for the person.
Label: **1 · Ask first — you run every gate**.

---

## Scene 5 — Level 2: Approve for me · 22 s

> Switch to Approve for me, and Aria does the safe work itself. It validates the draft and runs its tests in a sandbox, a separate process with hard time, memory and output limits. Then it stops at tested. Approving and publishing still wait for you.

<!-- visual: footage-approve-for-me -->

**On screen:** the selector reads Approve for me; the draft reaches **Tested**, with an **Approve** button left for the person, and Aria's step list reads Drafted · Validated · Tested.
Label: **2 · Approve for me — Aria validates and tests**.

---

## Scene 6 — Level 3: Agent review · 24 s

> Agent review adds a second identity. A reviewer agent, with approver rights but none of Aria's conversation, checks the exact draft and its test results. Its decision is bound to the draft's content, so any edit voids it. A person still decides to publish.

<!-- visual: footage-agent-review -->

**On screen:** the draft reaches **Approved** (the reviewer agent approved it) and the green **Publish** button is still the
person's; the step list reads Drafted · Validated · Tested · Approved. Label: **3 · Agent review — an agent approves, you publish**.

---

## Scene 7 — Level 4: Full autonomy · 26 s

> At Full autonomy, a separate release identity publishes the approved draft. Three identities: author, reviewer and publisher, each with only the rights it needs, and the review and the publish each land in the audit log under their own name. Even here, the model can never call approve or publish itself.

<!-- visual: footage-full-autonomy -->

**On screen:** the draft reaches **Published**; then the audit log, filtered to Aria's drafts, shows `aria-reviewer`
(`review_assistant_draft`) and `aria-release` (`publish_draft`) on separate rows. Label: **4 · Full autonomy — distinct identities, full audit trail**.

---

## Scene 8 — Autonomy is a dial · 18 s

> So autonomy is a dial, not a leap of faith. You choose how far each draft may go, and the two agent levels stay switched off until you name the identities that make them safe.

<!-- visual: ladder -->

**On screen:** a four-step ladder (Ask first, Approve for me, Agent review, Full autonomy) with, for each, who acts and
what stays with a person; the two agent levels carry "needs reviewer / release identity".

---

## Scene 9 — The result, and the prompt loop · 31 s

> The result: a new tool in the registry, version one, owned by the release identity rather than by any person. Prompts get the strongest loop. Evaluate on a test set, let an optimizer such as GEPA or DSPy propose a better version, check it for regressions, and move the live MLflow alias only when a person clicks Apply. Rolling back is one more click.

<!-- visual: footage-result -->
<!-- chapter: The result and the prompt loop -->

**On screen:** the published tool in the Tools registry and its detail page (real footage), label **The result**;
then a diagram of the prompt loop, built step by step as it is named: Evaluate → Optimize (GEPA · DSPy · MetaPrompt)
→ Check → **Apply** → **Roll back**, the last two marked as the person's.

---

## Scene 10 — Architecture · 45 s

> Under the hood, CALIBER keeps two layers apart. The service layer is established open source: MLflow for the prompt registry, traces and evaluation, PostgreSQL for state, S3-compatible storage such as MinIO for files, NATS for run events, and the model providers you choose. CALIBER is the control plane on top: the registries, the run queue and workflow runtime, evaluation and calibration, approvals, roles and the audit trail, and Aria. It talks to MLflow only over HTTP and keeps its own database. So each layer has one owner and its own failure domain, you can upgrade or swap a component, and your data stays on infrastructure you run.

<!-- visual: architecture -->
<!-- chapter: Architecture -->

**On screen:** two stacked layers. Bottom, **Service layer (open source you already trust):** MLflow, PostgreSQL,
MinIO / S3, NATS, OpenAI · Anthropic. Top, **CALIBER control plane:** Registries · Run queue & workflow runtime ·
Evaluation & calibration · Approvals, roles & audit · Aria. Between them, "HTTP only · separate databases". Then
three benefits: **One owner per layer · Swap or upgrade parts · Your data stays home.**

---

## Scene 11 — Aria today · 31 s

> Beyond drafting, Aria works beside you across the app. In Chat it answers questions about your live registry and runs. In Plan it outlines a change before anything is written. It can read a run's trace and run quick evaluations, and every turn is bounded to eight tool steps, with each call it makes recorded.

<!-- visual: aria -->
<!-- chapter: Aria today -->

**On screen:** Aria's three modes (Chat · Plan · Design), its read/safe/mutate tool tiers with **approve & publish
never model-callable**, the eight-step bound, and a real Chat answer from the panel.

---

## Scene 12 — Where CALIBER stands out · 40 s

> How does this compare with tools you may know? Langfuse has prompt labels and evaluations, but its own guide says approval workflows for prompt promotion aren't built in, so teams wire CI and label permissions together. In CALIBER, that gate is built in: a regression check, then a person clicks Apply. LangSmith promotes a prompt to production from a confirm dialog; running an evaluation first is up to you, and self-hosting is an Enterprise add-on. CALIBER checks before anything is promoted, and it's Apache-licensed, so you can host it yourself, next to your MLflow, for free.

<!-- visual: compare -->
<!-- chapter: Compared with Langfuse and LangSmith -->

**On screen:** two rows, each pairing a verified competitor fact (with its source) with the CALIBER benefit:
**Langfuse — approval for promotion not built in → CALIBER — regression check, then a person clicks Apply.**
**LangSmith — promote from a confirm dialog; Enterprise add-on to self-host → CALIBER — checks before promotion;
Apache 2.0, self-host free.** Sources (checked 2026-12-10) are listed under "External references" below.

---

## Scene 13 — What's in the alpha today · 30 s

> Here's exactly what the alpha gives you today. On by default: the prompt loop, the tool, skill, workflow and knowledge registries, approvals with roles and an audit log, and Aria. With configuration: the two agent approval modes, two-person Apply, and a reference profile that adds governed runs, evidence export and replay. Still preview or planned: MCP and OpenAPI integrations, a container sandbox for tools, and single sign-on. The release notes list every item, and the setting that turns it on.

<!-- visual: alpha -->
<!-- chapter: What's in the alpha -->

**On screen:** three columns. **On by default:** prompt loop (eval → calibrate → Apply → roll back) · tools, skills,
workflows, knowledge bases · approvals, roles, audit log · Aria (Ask first, Approve for me). **With configuration:**
Agent review & Full autonomy · two-person Apply · reference profile: governed runs, evidence export, replay.
**Preview / planned:** MCP & OpenAPI integrations (flag) · container sandbox for tools · SSO. Footer: "Alpha
release notes: what you get today".

---

## Scene 14 — Try the alpha · 24 s

> To try it, clone the repo, add your OpenAI key, and run ./start.sh. One script brings up the whole stack on your laptop, and the walkthrough and twenty-one hands-on labs take it from there. Try it, break it, and tell us what you find.

<!-- visual: cta -->
<!-- chapter: Try it -->

**On screen:** `github.com/rrahimi-uci/caliber-suite` and `rrahimi-uci.github.io/caliber-suite`; the three commands
(`git clone …`, `cp .env.example .env`, `./start.sh`); "Alpha · Apache 2.0".

---

## Claims and where they were checked

Every claim above was checked against `main` and the running product on 2026-12-10. Keep this list in step with
the narration.

| Claim | Evidence |
| --- | --- |
| Open source, Apache 2.0, standalone service beside MLflow over HTTP with its own database | `LICENSE`; `docs/start/alpha-scope.md`; `deploy/caliber/compose.yaml` |
| Prompts, tools, skills, workflows, knowledge bases; author → test → evaluate → review → apply → roll back | `README.md` "What CALIBER is"; the Prompt lifecycle and Agent resources pages |
| Ask first: Aria drafts, a person validates, tests, approves, publishes | `caliber/src/caliber/assistant/models.py` (`manual`); `test_assistant_approval.py::test_manual_leaves_draft_untouched`; recorded footage |
| Approve for me: validates and tests; approval and publish wait for a person | `models.py` (`auto_safe`); `service.py` auto-advance; recorded footage |
| Tool sandbox: separate process with hard time, memory and output limits (not a container) | `docs/use/tools.md`; `CALIBER_TOOL_SANDBOX_*` settings |
| Agent review: approver-scoped reviewer identity, no author conversation, decision bound to the draft hash, edits void it, a person publishes | `assistant/reviewer.py`; `service.py` `_review_draft`, `_invalidate_draft_review`; recorded footage |
| Full autonomy: distinct release identity publishes; author, reviewer, publisher distinct; review and publish audit rows | `service.py` `_autonomy_configuration_error`, `_publish_reviewed_draft`; recorded audit log |
| The model can never call approve or publish | `assistant/agent_tools.py` (gated tools never offered) |
| Agent levels stay off until the identities are named | `routes/assistant.py` readiness; `ApprovalModeSelector.tsx` "Not configured" |
| Prompt loop: optimizers (Meta-Prompt, GEPA, DSPy), regression checks, Apply moves the live MLflow alias, rollback | `docs/use/calibration.md`; `docs/use/review-and-release-flows.md` (shown as a diagram, not footage) |
| Aria ran on Claude (Sonnet 5.5) for the footage; the published tool is owned by `aria-release` | footage model chip; Tools page owner field; needs the fixes in PR #1249 |
| Service layer: MLflow, PostgreSQL, MinIO, NATS, OpenAI/Anthropic | `deploy/compose.yaml` and `deploy/*/compose.yaml` |
| Aria: Chat/Plan/Design modes, reads run traces, quick evaluations, at most eight tool steps per turn, tool calls recorded | `assistant/models.py`; `agent_tools.py` (`get_workflow_run_trace`, `run_quick_eval`); `openai_engine.py` (8 iterations) |
| Alpha status and `./start.sh` quickstart; twenty-one labs | `README.md` Quickstart; `docs-site/cookbooks/` (01–16, 18–22) |
| What is on by default, with configuration, preview and planned | `docs/reports/alpha/alpha-main-release-notes.md` ("Available by default", "Available with configuration", "Preview, experimental and planned") |

## External references (checked 2026-12-10)

- Langfuse, *Prompt CI/CD* — "Approval workflows and traffic splitting are not built-in features":
  <https://langfuse.com/resources/engineering/prompt-cicd>
- LangSmith, *Manage prompts* — promotion to staging/production updates the environment pointer immediately after a
  confirmation: <https://docs.langchain.com/langsmith/manage-prompts>
- LangSmith, *Self-hosted* — "Self-hosted LangSmith is an add-on to the Enterprise plan":
  <https://docs.langchain.com/langsmith/self-hosted>

Claims deliberately not made: that competitors lack audit logs, RBAC, rollback, evaluation gates in CI, human
approval of agent actions or prompt optimization (each has some of these); that a CALIBER gate is unbypassable.
