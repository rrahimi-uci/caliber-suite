---
audience:
  - developer
  - operator
  - decision-maker
doc_type: strategy
product_area: strategy
stability: beta
summary: Rolling alpha release notes for the main branch after 0.1.0a1 - how to get it, what is available by default, what needs configuration, what is preview, experimental or planned, and how each claim was checked.
prerequisites:
  - Read the 0.1.0a1 release notes for the baseline this page builds on
reviewed_on: 2026-12-10
version_applicability: main branch after the 0.1.0a1 tag (packages still report 0.1.0a1)
tags:
  - release-notes
  - alpha
  - autonomy
---

# CALIBER alpha: what you get today (main after `0.1.0a1`)

These notes describe what CALIBER can do **today on the `main` branch**, which is what the Docker quickstart runs. The
last published release is still the [`0.1.0a1` alpha](release-0.1.0a1-notes.md) (tag `caliber-v0.1.0a1`, a GitHub
prerelease published on 2026-10-23). There is no newer tag. The package versions on `main` still read `0.1.0a1`, and
the Beta release decision (#613) is still open. Treat everything here as alpha: nothing is stable, and nothing is on
PyPI.

| | |
| --- | --- |
| Checked against | `main` at `19458bd`, 2026-12-10 |
| How it was checked | code and configuration reading, the Docker stack started with `./start.sh` and driven through the web app and the REST API, and the repository's test suites cited below |
| Baseline | [0.1.0a1 release notes](release-0.1.0a1-notes.md) and [Alpha scope and limitations](../../start/alpha-scope.md) |
| Supported-profile claims | [Beta scope](../../start/beta-scope.md) is the authority for what the reference profile supports |

## Which code you are running

There are two quick ways to try CALIBER, and they install **different code**:

| Path | Command | What it installs |
| --- | --- | --- |
| Docker stack (recommended for the demo) | `git clone https://github.com/rrahimi-uci/caliber-suite.git && cd caliber-suite && cp .env.example .env && ./start.sh` | **`main`**: CALIBER, MLflow, PostgreSQL, MinIO, NATS and the MLflow AI Gateway, built from your clone |
| One-command native installer | `curl -fsSL https://raw.githubusercontent.com/rrahimi-uci/caliber-suite/main/scripts/install.sh \| bash`, then `caliber up` | the **`0.1.0a1` tag** wheels from the GitHub release, with SQLite and a local MLflow; `caliber down`, `status`, `logs`, `password` and `open` manage it |

Pin a commit or the tag if you need to reproduce a result. Put `OPENAI_API_KEY` (and optionally `ANTHROPIC_API_KEY`)
in `.env` before `./start.sh`: the stack then reports every AI component as `real`. Without a key the stack still
starts, everything that needs a model is labelled simulated, and evaluation is refused rather than faked. Check with
`GET /readiness` (`ai_components`, `all_ai_real`) or the summary `./start.sh` prints.

## Available by default

These work on a default `./start.sh` stack (development profile; `admin` holds the admin, approver and operator
roles; Aria on; the other three preview areas off; run queue, runtime approvals and checkpointing on).

| Capability | Where you find it | Since 0.1.0a1 |
| --- | --- | --- |
| The governed prompt loop: test sets, evaluation, calibration (Meta-Prompt, GEPA, DSPy), regression checks, review, an explicit **Apply** that moves a live MLflow alias, the release timeline and live board, rollback | Prompt lifecycle pages, `caliber-sdk`, `caliberctl` | unchanged core journey |
| Skills, tools (a bounded subprocess for trusted authors, not a container), workflows (Studio, queued runs, human-approval nodes, wait for event or time, deploy gates), knowledge bases, judges, the object store, observability, the LLM gateway page | Agent resources and Operate pages | unchanged |
| **Aria**, the copilot (preview, on by default): chat, plan and Design modes, drafts of tools, skills, prompts, workflows and MCP servers, the validate → test → approve → publish gates, plans, attachments, a message queue with steering, and the prompt-workspace helpers | **Ask Aria** in the top bar, the Plans page | unchanged in scope; hardened (below) |
| Aria's **Ask first** and **Approve for me** approval modes (and the legacy mode) | The approval selector in the Aria panel | unchanged |
| A per-adapter **support report**: `GET /ajax-api/2.0/mlflow/caliber/capabilities` returns `data.adapters` (each adapter is `supported`, `preview` or `unavailable`, with the setting that decides it) and `workflow_runs.lineage_required` | REST, and the **Support status** panel and support chips in the sidebar | new |
| Project-scoped traces: CALIBER's trace routes show a non-admin only the traces of experiments bound to an agent or workflow they can see. MLflow's own UI and API stay unscoped | Observability | new |
| Experiment-ownership claims and an admin view for claim conflicts | `GET /observability/experiment-claim-conflicts` and the resolve and migrate routes, SDK | new |
| Withdrawing a pending approval, and automatic settlement of proposals left behind by an ended run | `POST /workflow-runs/{run_id}/approvals/{approval_id}/withdraw`, SDK `withdraw_approval()` | new |
| Operator reconciliation of side effects whose outcome is unknown | `GET /system/effects`, `POST /system/effects/proposals/{id}/reconcile` and `…/attest-failure` | new |
| A run **evidence and replay** panel on every workflow run (it returns data for admitted runs; see below) | Workflow run page | new |
| A documented, tested upgrade from the `0.1.0a1` schema, and a restore rehearsal script | [Releasing → Upgrading from 0.1.0a1](../../operate/releasing.md#upgrading-from-010a1), `scripts/verify-restore.sh` | new |
| Aria hardening: published OpenAPI tools whose effect is `write` or `external_action` are never offered to the model, trace payloads Aria reads are redacted, and drafts cannot take a built-in tool's name | Aria | changed |

## Aria's autonomy levels

Aria's approval mode decides how far it may advance a **new draft** in Design mode through the
validate → test → approve → publish gates without a person clicking. In every mode the model itself can never call
approve or publish, chat and plan modes only get read tools, and "publish" registers the asset in CALIBER's registry; it
deploys nothing. All five modes were already in `0.1.0a1`; what is new here is that the notes now say exactly what each
one does.

| Mode (label in the panel) | Aria does by itself | A person still | Configuration |
| --- | --- | --- | --- |
| `manual` (**Ask first**, the default) | reads CALIBER state and drafts | validates, tests, approves and publishes | none |
| `auto_safe` (**Approve for me**) | also uses the safe tools (sandbox runs, draft validation and tests, quick evaluations) and validates and tests each new draft | approves and publishes. The mode approves nothing despite its label | none |
| `auto_all` (**Legacy auto**) | also uses the mutating tools (for example enqueue a workflow run, create a judge or a test set) | approves and publishes | none |
| `agent_review` (**Agent review**) | validates and tests; if the tests pass, a reviewer agent that gets no author conversation history and no mutation tools reviews the exact draft and records a decision bound to the draft's content hash. Approval needs confidence ≥ 0.8; editing the draft voids it; it expires after an hour | publishes. The server re-checks the review (decision, reviewer ≠ author, hash, expiry) at publish time | `CALIBER_ASSISTANT_REVIEWER_USER`, an identity distinct from the author and listed in `CALIBER_APPROVER_USERS` or `CALIBER_ADMIN_USERS` |
| `full_autonomy` (**Full autonomy**) | everything above, then a separate release identity publishes the approved draft | sets the identities, roles and mode, reads the audit log, where the publish records the reviewer as approver and the release identity as publisher | additionally `CALIBER_ASSISTANT_RELEASE_USER`, distinct from author and reviewer and listed in `CALIBER_OPERATOR_USERS` |

When the identities are not configured the two agent modes show **Not configured** in the selector, and a request that
names them anyway fails closed (`review_failed`, with the reason). Limits to know:

- The reviewer uses the **same engine and model** as Aria. It is a separate identity with separate scopes and no
  shared history, not an independent model.
- The Docker stack does not pass `CALIBER_ASSISTANT_REVIEWER_USER` or `CALIBER_ASSISTANT_RELEASE_USER` through to the
  container yet. To try the agent modes there, add them to the `caliber` service's `environment` in a Compose override
  file, add the identities to the approver and operator lists, and start the stack with `docker compose -f
  deploy/compose.yaml -f <your-override>.yaml …`.
- The agent modes are covered by service-level tests (`caliber/tests/test_assistant_approval.py`) with stub engines;
  there is no browser or real-model end-to-end test yet.
- Per-use-case autonomy levels (the L0–L5 ladder in ADR 0004, with promotion and automatic demotion) are **planned**,
  not implemented.

Aria **plans** have their own setting: `approve_plan` ("Review the plan, then run", the default) asks once and then
runs safe and mutating steps; `ask_each` ("Stop before each change") stops before every change. The `0.1.0a1` notes
said a plan asks before each step by default; that was only true of `ask_each`.

Workflow **human-approval nodes** are separate from Aria and on by default in the Docker stack: a node's
`required_role` decides who may approve, `approval_count` asks for a quorum of distinct approvers, and whoever started
the run cannot approve it (`CALIBER_APPROVAL_ALLOW_SELF_APPROVAL=false`). On a one-user stack, start the run as one
account and approve it as another.

## Available with configuration

Most of the work since `0.1.0a1` is the governed-execution foundation for the Beta. It is switched on by the
**reference profile**, `CALIBER_PROFILE=reference`, which refuses to start, and lists every violation, unless the
deployment uses PostgreSQL, CSRF, the egress policy, two-person Apply and the other rules on
[Reference profile](../../operate/reference-profile.md). [Beta scope](../../start/beta-scope.md) is the authority on
what it supports.

| Capability | What turns it on | Entry points |
| --- | --- | --- |
| Two-person Apply (the approver must differ from the person who applies) | `CALIBER_APPLY_REQUIRE_DISTINCT_APPROVER=true`, or the reference profile (always on) | `POST /jobs/{id}/apply` |
| Governed run admission: pinned versions, a grant, a policy decision and an immutable manifest per run | the reference profile, or `CALIBER_ADMISSION_ENABLED=true` | `GET /workflow-runs/{id}/admission-manifest`, SDK `admission_manifest()` |
| The effect dispatcher: a protected side effect becomes a proposal with an exact-intent approval (bound to its digest, with a TTL and supersession), is sent at most once, and settles on a verified receipt | the reference profile plus `CALIBER_AGENT_STEP_TOOL_BACKENDS` and `CALIBER_EFFECT_CALLBACK_CONNECTORS` or `CALIBER_EFFECT_HTTP_VERIFIERS` | `/workflow-runs/{id}/approval/{approve,reject}`, the approval panel on the run page, [Beta intervention guide](../../operate/intervention-guide.md) |
| Governed agent steps (OpenAI chat and Responses, the Agents SDK, Anthropic) with turn, tool-call, token and time ceilings | the reference profile and a mapped tool backend; `CALIBER_AGENT_STEP_MAX_*` | workflow agent nodes |
| Evidence package export with offline verification | an admitted, project-scoped run; retention `CALIBER_EVIDENCE_RETENTION_DAYS` (365) | `GET /workflow-runs/{id}/evidence`, SDK `evidence()`, `caliberctl workflow evidence` |
| Bounded historical replay, and causal links | an admitted run | `POST /workflow-runs/{id}/replay`, `caliberctl workflow run replay`, `GET /workflow-runs/{id}/causal-links` |
| Workspace release evaluation run by an owner-only evaluator | `CALIBER_FEATURE_RELEASE_CANDIDATES=true` and `CALIBER_WORKSPACE_RELEASE_EVALUATOR_ENABLED=true` | Releases |
| Cookbook lab 22, governed evidence review | the reference profile and the settings in its README | `docs-site/cookbooks/22-governed-evidence-review-lab/` |

In the default development profile, protected workflow nodes keep the alpha behaviour: they run inline behind the node's
own approval gate.

## Preview, experimental and planned

| Status | What |
| --- | --- |
| Preview, on by default | Aria and plans (`CALIBER_FEATURE_ARIA=false` turns them off) |
| Preview, off by default | MCP servers and OpenAPI integrations (`CALIBER_FEATURE_INTEGRATIONS`); the cookbook gallery (`CALIBER_FEATURE_COOKBOOKS`) |
| Record-only, off by default | release-candidate signoff and workspace releases (`CALIBER_FEATURE_RELEASE_CANDIDATES`): they record a decision and deploy nothing |
| Experimental | the counterfactual replay fork (server code only, no route) |
| Refused for now | protected registered-tool, OpenAPI and MCP effects in the reference profile (`no_authoritative_verifier`): nothing can read their result back yet |
| Planned | per-use-case autonomy levels (ADR 0004), trace-to-refinement automation, a container sandbox for tools, CSRF on by default, SSO and MFA, high availability, PyPI packages |

## Known limitations that changed since 0.1.0a1

- **Traces:** CALIBER's own trace routes are now project-scoped. MLflow's UI and API on port 5000 are still visible to
  anyone who can reach them.
- **Apply:** a second approver can now be required (opt-in; always on in the reference profile).
- **Release evaluations:** an opt-in evaluator now runs them (above).
- **Upgrades:** there is a tested upgrade path from the `0.1.0a1` schema, but still no upgrade guarantee.
- **Unchanged:** CSRF is off by default outside the reference profile, tools run in a process sandbox rather than a
  container, there is no HA, SSO or MFA, and the [0.1.0a1 known issues](release-0.1.0a1-notes.md#known-issues) still
  apply unless a section above says otherwise.

## Cookbooks

Twenty-one runnable labs (01–16 and 18–22) plus the standalone SDK script 17 are in
[`docs-site/cookbooks/`](../../../docs-site/cookbooks/README.md). Lab 22 needs the reference profile.

## Feedback

Open an issue at <https://github.com/rrahimi-uci/caliber-suite/issues/new/choose> with the commit you ran, how you ran it
(Docker or the installer), the `/readiness` output with secrets removed, and what you expected. Report security issues
through [`SECURITY.md`](../../../SECURITY.md).
