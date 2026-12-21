# Claims and their evidence

Every factual statement in [article.md](article.md), the six figures and the feed posts, with where it comes from.
Checked on 2026-12-21 against `main` and the book at v1.0.0. The teaser video has its own table in
[video/teaser_script.md](video/teaser_script.md).

Re-check the rows marked **moves** before publishing: they describe status, and status changes.

Book paths are in the book's repository, `rrahimi-uci/building-enterprise-general-intelligence`.

## The book

| Claim | Evidence |
| --- | --- |
| The five-day week: a nine-minute run redeployed at minute seven, the "ignore previous instructions" upload, the lost confirmation, the auditor and "Evidence review complete", the cheaper model with no code change | Book, Chapter 1, "a real enterprise week" (Monday to Friday). The Closing Perspective repeats the week as a table that names the control for each day |
| The five categories: durability, trust boundaries, transactional effects, evidence, release control | The same passage's day headings |
| "An agentic application is still a distributed system", called unfashionable | Book, preface |
| Written from several years in healthcare and financial services, including mortgage | Book, preface |
| "The model proposes. The system decides. The evidence proves." | Book, title page motto and README |
| 28 chapters; one case, the fictional lender Harborlight | Book README ("28 chapters in eight parts"); preface |
| Every code listing is a file that CI executes | Book README, companion code section |
| Free to read | Book README: CC BY-NC-ND 4.0, public repository |
| "Evidence before autonomy" is one of the book's principles | Book, the ten principles, number 8 |

## CALIBER today

| Claim | Evidence |
| --- | --- |
| Open source, Apache 2.0 | [LICENSE](../LICENSE); the repository is public |
| Runs beside MLflow; governs prompts, tools, skills, workflows and knowledge bases | [README.md](../README.md); [ARCHITECTURE.md](../ARCHITECTURE.md) |
| The loop author → test → evaluate → review → apply → roll back, with role-based access and an audit log, and a person deciding when a change goes live | [README.md](../README.md); [docs/start/alpha-scope.md](../docs/start/alpha-scope.md) |
| Does not replace an agent framework; works one layer up from LangGraph and the OpenAI Agents SDK | [overview-video/narration_script.md](../overview-video/narration_script.md), the frameworks scene and its evidence table |
| 31 workflow node types | [ARCHITECTURE.md](../ARCHITECTURE.md) ("31 built-in node types") |
| A published version is read-only; each run leaves a step record and an MLflow trace | [overview-video/narration_script.md](../overview-video/narration_script.md), evidence table |
| The 503 failure, the identical retry, the version 2 fix with a diff, the ticket routed to a person | The same script, the fail and fix scenes; recorded on a running stack |
| CALIBER does not repair a workflow by itself | [README.md](../README.md) and [docs/start/alpha-scope.md](../docs/start/alpha-scope.md): no trace-to-refinement automation |
| Dense, hybrid and graph retrieval with citations; 41 questions, top 3: hybrid recall 1.00, graph hybrid 0.87 | [overview-video/narration_script.md](../overview-video/narration_script.md): calibration runs `KBTR-8b005292`, `KBTR-d38c5ebf`, `KBTR-17995467` on the demo corpus. Dense also scored 1.00 |
| Aria's dial from "Ask first" to "Full autonomy"; three identities at the top level; the model can never call approve or publish | The same script's evidence table; [docs-site/cookbooks/ARIA-AUTONOMY.md](../docs-site/cookbooks/ARIA-AUTONOMY.md) |
| Typed Python SDK; CLI exit code 3 means a person has to act, 4 means a quality gate said no | [sdk/caliber-sdk/README.md](../sdk/caliber-sdk/README.md); [sdk/caliber-cli/README.md](../sdk/caliber-cli/README.md) |
| 21 hands-on labs | [docs-site/cookbooks/README.md](../docs-site/cookbooks/README.md) |
| Runs on a laptop from one script | [README.md](../README.md): `./start.sh` |

## Where the book and the code meet

| Claim | Evidence |
| --- | --- |
| "In October I made the link explicit": CALIBER is the book's reference implementation | [docs/planning/archive/CALIBER_EGI_DELIVERY_PLAN.md](../docs/planning/archive/CALIBER_EGI_DELIVERY_PLAN.md), owner decision of 2026-10-24 |
| Scenario tests act on a real application and a real downstream system, kill real processes for recovery claims, and measure what the downstream saw | [caliber/tests/egi_scenarios/README.md](../caliber/tests/egi_scenarios/README.md) |
| Monday → V07 | [test_v07_restart_exactly_once.py](../caliber/tests/egi_scenarios/test_v07_restart_exactly_once.py) |
| Tuesday → V03 | [test_v03_context_injection.py](../caliber/tests/egi_scenarios/test_v03_context_injection.py) |
| Wednesday → V08 | [test_v08_timeout_retry.py](../caliber/tests/egi_scenarios/test_v08_timeout_retry.py) |
| Thursday → V01, V12 | [test_v01_governed_effect.py](../caliber/tests/egi_scenarios/test_v01_governed_effect.py); [test_v12_offline_replay.py](../caliber/tests/egi_scenarios/test_v12_offline_replay.py) |
| Friday → V10, V13 | [test_v10_pins_unchanged.py](../caliber/tests/egi_scenarios/test_v10_pins_unchanged.py); [test_v13_release_evaluation.py](../caliber/tests/egi_scenarios/test_v13_release_evaluation.py) |
| The fixture is Harborlight's synthetic case, copied byte for byte and pinned to a commit | [caliber/tests/fixtures/egi/SOURCE.md](../caliber/tests/fixtures/egi/SOURCE.md): `MORT-2026-000184` at book commit `dacedba` |
| A model proposes one document request, a different person approves that exact proposal, it is sent once, the result is read back, and the evidence replays without a second write | [test_v01_governed_effect.py](../caliber/tests/egi_scenarios/test_v01_governed_effect.py); [lab 22](../docs-site/cookbooks/22-governed-evidence-review-lab/README.md) |
| A traceability table maps the chapters and the book's contracts to packages; the final milestone does not pass while an in-scope row lacks a passing test | [docs/planning/archive/CALIBER_EGI_DELIVERY_PLAN.md](../docs/planning/archive/CALIBER_EGI_DELIVERY_PLAN.md), "Book traceability". The tests per row are package M26, issue #607, still open |
| The three columns of figure 3 (ceilings, proposals, admission pins, distinct approver, at-most-once dispatch, receipts, audit log, evidence package) | [docs/start/beta-scope.md](../docs/start/beta-scope.md); [docs/operate/reference-profile.md](../docs/operate/reference-profile.md) |

## Status (moves)

| Claim | Evidence |
| --- | --- |
| Alpha `0.1.0a1` is the current release | Tag `caliber-v0.1.0a1`, GitHub prerelease of 2026-10-23 |
| The governed-execution path is switched on by the reference profile and proven on synthetic fixtures with scripted models, not in real-provider trials | [docs/start/beta-scope.md](../docs/start/beta-scope.md); [docs/reports/egi/D5-acceptance.md](../docs/reports/egi/D5-acceptance.md) |
| The Beta is not out; its gate needs an independent security review; the latest report says "hold" | Issue #613 is open; [docs/reports/egi/D5-acceptance.md](../docs/reports/egi/D5-acceptance.md): "Decision: HOLD" |
| Process sandbox, not a container; no SSO or high availability; nothing watches production traces | [README.md](../README.md), known limits; [docs/start/alpha-scope.md](../docs/start/alpha-scope.md) |
| A scope page that a contract test keeps in step with the code | [docs/start/beta-scope.md](../docs/start/beta-scope.md); [caliber/tests/test_beta_scope_contract.py](../caliber/tests/test_beta_scope_contract.py) |
| Roadmap section and figure: Alpha shipped; Previews in progress; Beta gate on hold; Pilot and MVP planned, with what each delivers | [docs/planning/PREVIEW_TO_MVP_RELEASE_TRAIN.md](../docs/planning/PREVIEW_TO_MVP_RELEASE_TRAIN.md). The control issues for the Previews, #609 to #612, are open and no Preview has been published |

## The future (planned, and said to be planned)

| Claim | Evidence |
| --- | --- |
| Levels L0 to L5; fixed roles editor, reviewer, approver, owner; the owner is human at every level | [docs/architecture/adr/0004-autonomy-levels.md](../docs/architecture/adr/0004-autonomy-levels.md), accepted 2026-10-26 |
| No one approves their own work; an agent reviewer must differ from the agent author | The same ADR |
| Humans promote on a measured record; a tripped metric demotes one level at once | The same ADR |
| "Planned, not built yet" | Package M27, issue #632, is open |
| Credential leases, signed promotion, knowledge hub, governed memory, federation, regional cells | [docs/planning/PREVIEW_TO_MVP_RELEASE_TRAIN.md](../docs/planning/PREVIEW_TO_MVP_RELEASE_TRAIN.md), rows D6 to D14 |

## The roadmap, release by release (moves)

All from the "Release schedule and outcomes" table of
[docs/planning/PREVIEW_TO_MVP_RELEASE_TRAIN.md](../docs/planning/PREVIEW_TO_MVP_RELEASE_TRAIN.md), unless noted.

| Claim | Evidence |
| --- | --- |
| Alpha 0.1.0a1 shipped in October 2026, with the listed contents | Tag `caliber-v0.1.0a1`, prerelease of 2026-10-23; [docs/start/alpha-scope.md](../docs/start/alpha-scope.md) |
| Preview 1: immutable manifest, exact grants and authorized context at admission | Preview 1 row ("pinned admission and authority foundations") |
| Preview 1's engineering work is merged and passed its acceptance report | [docs/reports/egi/D2-acceptance.md](../docs/reports/egi/D2-acceptance.md): "PASS for engineering acceptance, with the scope exceptions listed"; B02 #517 and B03 #518 closed. Control issues #609 and #610 are still open |
| Preview 2: exact approval by a different person, delivered once, nothing re-sent while the outcome is unknown, across restarts | Preview 2 row ("no unapproved or duplicate downstream mutation across restart/lease handoff") |
| Preview 3: verified outcome, side-effect-free replay, evaluation gate for a release candidate | Preview 3 row |
| Previews 2 and 3 are partly built and their gates are open; no Preview published | Epics B04 #520, B05 #522, B06 #523, B09 #527, B10 #528, B14 #538 open; control issues #611 and #612 open; `gh release list` shows only the alpha |
| Beta: one governed workflow across UI, API, SDK and CLI; upgrade, restore, fault matrix, bounded real-provider trial, independent security review | Beta row |
| Pilot: two use cases, a second connector, an independent operator; credential leases, signed promotion, protected audit, isolation, budgets, restore drills, measured limits | Pilot row and the D6 to D9 epics |
| MVP: autonomy levels, OIDC and SCIM, regional cells and residency, knowledge hub, durable memory, federation, companion case with a test per traceability row, final independent review | MVP row and the D10 to D15 epics |

## How it compares (moves)

Source: [docs/product/competitive-analysis.md](../docs/product/competitive-analysis.md), reviewed 2026-12-10, which
cites a primary source for each competitor claim in its references section. Products in this market change quickly,
so re-read the relevant section before publishing.

| Claim | Evidence in the competitive analysis |
| --- | --- |
| LangSmith, Langfuse, Arize Phoenix and the cloud platforms are among the tools CALIBER is most often compared with | Scope note; sections 6C and 6E |
| All four trace and evaluate well | Section 4, capability matrix, tracing and evaluation columns |
| LangSmith: promotion is a pointer move with no evaluation gate or approval step; gates are built in CI; proprietary; self-hosting needs an enterprise licence | Section 6C, LangSmith; section 4 |
| Langfuse: a CI action can fail on a regression; protected labels are paid; its guide says prompt-promotion approval is not built in; MIT core; the audit log is an enterprise feature | Section 6C, Langfuse; section 4 governance column |
| Phoenix: evaluates and can optimize a prompt, but has no gated promotion; Elastic License 2.0 | Section 6C, Arize Phoenix |
| The clouds: gating is assembled in pipelines; managed services | Section 6E; section 4 |
| Langfuse and Phoenix do not host knowledge | Section 6C ("no knowledge bases") |
| LangSmith does not host knowledge | Not in the analysis. Checked 2026-12-21: LangChain's [MongoDB partnership announcement](https://www.langchain.com/blog/announcing-the-langchain-mongodb-partnership-the-ai-agent-stack-that-runs-on-the-database-you-already-trust) (March 2026) and its [knowledge-base tutorial](https://docs.langchain.com/oss/python/langchain/knowledge-base.md) have the vectors in an external store, with LangSmith tracing and evaluating retrieval |
| Of the clouds, only AWS offers managed graph retrieval | Section 9 ("only AWS offers managed graph-RAG"); section 4 |
| CALIBER: Apache 2.0, no per-token platform fee; tools, skills, workflows and knowledge bases governed; graph retrieval built in; promotion rules differ by asset type | Section 7, strengths 3, 5, 7 and 8; section 4 CALIBER row |
| Where they are ahead: maturity, polish, integrations, managed hosting, compliance certifications; MLflow is adding parts of the loop | Section 8, weaknesses 1, 2, 5 and 9; section 6C, "They win" |

## The book's readers (feed posts)

| Claim | Evidence |
| --- | --- |
| The book "came out in October" and "has been downloaded more than 170 times" | Zenodo record [23395149](https://doi.org/10.5281/zenodo.23395148), v1.0.0, published 2026-10-15. Its public statistics on 2026-12-21: 179 downloads (139 unique), 109 views (82 unique). Zenodo counts downloads, not readers |
| "Many readers have asked" whether a platform works the way the book describes | The author's statement |
| The book link | The concept DOI `10.5281/zenodo.23395148`, which always resolves to the newest version; the record page has the PDF |
| The source and companion code link | The book's GitHub repository |

## Claims deliberately not made

- That CALIBER is production-ready, or a Beta. It is an alpha.
- That CALIBER heals or repairs anything by itself. A person writes the fix.
- That the autonomy levels exist in the product. They are an accepted design.
- That the governed path has run against real model providers or a real lender. The fixture is synthetic, and
  nothing in it makes a lending decision.
- That GraphRAG is worse in general. The numbers are for one demo corpus of 41 questions.
- Any release date. The release train has week targets, and it says the later stages need a reforecast.
- Any customer, user count or benchmark against another product.
- That CALIBER beats the other tools overall. The comparison names where each one is ahead.
