---
audience:
  - developer
  - system-user
  - operator
doc_type: tutorial
product_area: docs
stability: ga
prerequisites:
  - Either a local repository checkout or a reachable CALIBER deployment
reviewed_on: 2026-10-15
version_applicability: current main branch docs contract
tags:
  - quickstart
  - onboarding
  - setup
---

# 5-minute quickstart

Use this page when you want the shortest path to a real CALIBER success before
you decide which deeper guide you need.

## At a glance

| Goal | Start here | Then go to |
| --- | --- | --- |
| Install the alpha without Docker (`scripts/install.sh` installs the published `0.1.0a1` wheels; you can also download them from the `caliber-v0.1.0a1` release) | [Alpha install](alpha-install.md) | [Local bring-up](../operate/local-bring-up.md) |
| Run CALIBER locally | `make setup`, `make start` | [Local bring-up](../operate/local-bring-up.md) |
| Verify a shared deployment | open the UI and check readiness | [Choose your CALIBER path](../start/choose-your-path.md) |
| Make the first Python call | [SDK guide](../sdk/guide.md) | [Auth and project scoping](../build/auth-and-project-scoping.md) |
| Tour the product before integrating | [Guided walkthrough](../../docs-site/walkthrough.html) (its Aria, MCP and cookbook steps need those areas enabled; see [Feature flags](alpha-scope.md#feature-flags)) | [Trust and governance](../use/trust-and-governance.md) |

## 1. If you have a local checkout

Bring up the default local stack:

```bash
make setup
make start
```

Then verify:

- CALIBER UI loads at `http://127.0.0.1:5001/caliber/`
- the readiness surface responds (`/ajax-api/2.0/mlflow/caliber/readiness`); a database that is unmigrated or out of date reports as not ready
- you can log in and reach the product shell

`make setup` needs Python 3.10 to 3.12, Node and npm. `make start` needs Docker: it brings up the suite's
containers (MinIO, PostgreSQL, MLflow, the MLflow AI Gateway and CALIBER), and the CALIBER container runs
`alembic upgrade head` before it serves, so you do not migrate by hand. If you run CALIBER natively instead, run
`caliber-migrate` before `uvicorn` (see [Alpha install](alpha-install.md)).

Use [Local bring-up](../operate/local-bring-up.md) if you need the operator path
instead of the shortest happy-path summary.

The product shell you reach this way ships most preview areas **off**: MCP servers, OpenAPI integrations,
cookbooks, and release-candidate signoff are off by default (Aria and Plans is the exception and is already
on). The shortest success is the core journey (prompt, test set, calibration, review, Apply), which needs none
of them. To try one of the others, enable it with `CALIBER_FEATURE_INTEGRATIONS`, `CALIBER_FEATURE_COOKBOOKS`
or `CALIBER_FEATURE_RELEASE_CANDIDATES` set to `true`, as described in
[Enabling preview areas](alpha-install.md#enabling-preview-areas).

## 2. If CALIBER is already running somewhere

Do not start with architecture. Start by answering one practical question:
what are you here to do?

Use one of these next pages:

- [Choose your CALIBER path](../start/choose-your-path.md)
- [SDK guide](../sdk/guide.md)
- [Trust and governance](../use/trust-and-governance.md)
- [Guided walkthrough](../../docs-site/walkthrough.html)

## 3. Verify that the system is usable

For operators, the meaningful check is readiness rather than simple process
health. Readiness probes the database and its schema, MLflow when an HTTP tracking server is configured, and the
object store, event bus and workflow queue when they are configured. Simulated providers and unset
code-execution allowlists are reported but do not fail it.

Use:

- [Health and readiness](../operate/health-and-readiness.md)
- [Local bring-up](../operate/local-bring-up.md)

## 4. Pick the right next track

| If you are... | Read this next |
| --- | --- |
| Integrating from Python | [SDK guide](../sdk/guide.md) |
| Working at the raw HTTP layer | [REST API overview](../api/overview.md) |
| Operating the stack | [Configuration and provider setup](../operate/configuration-and-provider-setup.md) |
| Using CALIBER features | [Prompts](../use/prompts.md), [Workflows](../use/workflows.md), [Knowledge bases](../use/knowledge-bases.md) |
| Reviewing trust and release posture | [Trust and governance](../use/trust-and-governance.md) |
