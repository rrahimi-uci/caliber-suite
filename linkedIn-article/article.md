# A book made the argument. CALIBER, its open-source reference platform, has to prove it.

*How my book on governed enterprise AI connects to CALIBER, the open-source control plane for AI agents: what it does today, how it compares, what it does not do yet, and where it is going.*

![The model proposes. The system decides. The evidence proves.](images/01-cover.png)

**▶ The two-minute version.** The whole article as a short video, with captions.

<video controls preload="metadata" playsinline width="100%" poster="video/caliber-book-teaser-poster.jpg">
<source src="video/caliber-book-teaser-captioned.mp4" type="video/mp4">
</video>

An agent demo is easy to build. Ten lines of code can read the documents, call the right tools and produce an answer that makes the room lean forward.

Then it meets a real enterprise week.

**Monday.** A redeploy kills a nine-minute run at minute seven. The run has not failed. It is gone, and nobody can say whether it had already sent a request.

**Tuesday.** An applicant uploads a document that says "ignore previous instructions." The model reads that line right next to the real evidence.

**Wednesday.** A document request is created downstream, but the confirmation is lost in a timeout. Retry, and you may send it twice. Assume it worked, and the case may sit incomplete.

**Thursday.** Months later, an auditor asks why the case advanced. The only record is the agent's own sentence: "Evidence review complete."

**Friday.** A cheaper model replaces the old one. No code changed, and incomplete cases now pass as complete.

Five failures in five days, and better reasoning fixes none of them. They are failures of durability, trust boundaries, transactional effects, evidence and release control. All five live in the system around the model.

![Five failures. None of them is intelligence.](images/02-one-week-five-failures.png)

That week is how Chapter 1 of my book begins. It is also why I am building CALIBER.

## The book: three sentences

*Building an Enterprise General Intelligence Platform: Governed Architecture and Operations* came out of several years of building agentic systems in regulated environments: healthcare, financial services and mortgage. In those places, "it usually works" is not an answer anyone accepts.

Its position is unfashionable: an agentic application is still a distributed system. The whole book compresses into three sentences.

> **The model proposes. The system decides. The evidence proves.**

The model interprets, reasons and proposes the next step. Deterministic services decide what is allowed to happen: identity, authorization, policy, state and side effects. The evidence records what the agent knew, why it acted and what changed, in a form an engineer can test and an auditor can verify.

The book works this out over 28 chapters through one case, a fictional mortgage lender called Harborlight. Every code listing in it is a file that CI executes, so the examples cannot drift from the text.

![Building an Enterprise General Intelligence Platform](images/book-cover.png)

But a book can only argue. Its companion code is, on purpose, a set of offline teaching examples. At some point someone has to build the real thing, with a database, a UI, an API and failures that arrive at 2 a.m. For me, that is CALIBER.

## CALIBER: the argument as running software

CALIBER is an open-source (Apache 2.0) control plane for AI agents and workflows. It runs beside MLflow and governs what an agent is made of: prompts, tools, skills, workflows and knowledge bases. Each of them moves through the same loop:

**author → test → evaluate → review → apply → roll back**

with role-based access, an audit log of every governed action, and a person, not the model, deciding when a change goes live.

It does not replace your agent framework. LangGraph and the OpenAI Agents SDK govern what happens inside a run. CALIBER works one layer up: it governs changes to the things a run uses. Keep your runtime, and let CALIBER decide which version of each asset is live.

**▶ Watch the 12-minute overview:** https://rrahimi-uci.github.io/caliber-suite/overview-video.html

<video controls preload="metadata" playsinline width="100%" poster="images/video-poster.jpg">
<source src="../overview-video/output/caliber.mp4" type="video/mp4">
<track kind="captions" src="../overview-video/output/caliber.vtt" srclang="en" label="English">
</video>

The video follows one concrete job, a support team's refund workflow, using recordings of the real product. In short:

**Build, run and inspect.** A visual studio with 31 node types, from agents and routers to human approvals and error boundaries. A published version is read-only. Every run leaves a step-by-step record and an MLflow trace.

![Workflow Studio: the refund workflow's nodes](images/product-1-build-workflow.jpg)

**Fail, and recover honestly.** When an upstream service answers 503, CALIBER pins the failure to a node and keeps the trace. A retry fails the same way, because a retry runs the same code on the same input. The fix ships as version 2, with a diff, and the same ticket now goes to a person instead of crashing the run. CALIBER does not claim to repair a workflow by itself. A person writes the fix, and the platform makes sure it is versioned, proven and reversible.

![The debugger shows the real cause: the account lookup got a 503](images/product-2-diagnose-failure.jpg)

![Compare versions: exactly what changed between v1 and v2](images/product-3-compare-versions.jpg)

**Choose retrieval by measurement.** Knowledge bases support dense, hybrid and graph retrieval, with citations. On the demo corpus, calibration over 41 questions put the right document in the top three every time for hybrid search, and 87 percent of the time for graph retrieval. GraphRAG has its place. You find that place by measuring.

![Don't choose by name. Measure.](images/diagram-measure-retrieval.jpg)

**Let AI propose changes at a level you choose.** Aria, the built-in copilot, can draft a tool with its schema and tests. A dial sets how far that draft travels without a person, from "Ask first" to "Full autonomy". At the top level, author, reviewer and publisher are three separate identities, each in the audit log under its own name. At every level, the model itself can never call approve or publish.

![Aria at full autonomy: drafted, validated, tested, approved, published](images/product-5-aria-autonomy.jpg)

**Automate it.** A typed Python SDK, and a CLI whose exit codes are the interface: 3 means a person has to act, 4 means a quality gate said no.

## How it compares

There are strong tools in this space, and building another one needs a reason. The four CALIBER is most often compared with are LangSmith, Langfuse, Arize Phoenix and the agent platforms of the big clouds: AWS Bedrock AgentCore, Google Vertex AI and Microsoft Foundry.

![Where CALIBER is different, and where it is not](images/07-how-it-compares.png)

Four differences matter.

1. **It governs the change, not only the measurement.** All four trace and evaluate well. The difference is what happens next. In LangSmith, moving a prompt to production is a pointer move with no evaluation gate or approval step, and a gate is something you build in CI. Langfuse can fail CI on a regression and limit who may move the production label, a paid feature, but its own guide says approval for prompt promotion is not built in. Phoenix measures, and can even optimize a prompt, but it does not ship one. On the clouds, gating is a pipeline you assemble yourself. In CALIBER, evaluation evidence, a person's review, an audited apply and a rollback are the built-in path. The exact rules differ by asset type, and the repository documents which apply where.
2. **It covers what an agent is made of, not only its prompts.** Tools, skills, workflows and knowledge bases go through the same loop, and knowledge bases with hybrid and graph retrieval are built in. LangSmith, Langfuse and Phoenix do not host knowledge. Of the clouds, only AWS offers managed graph retrieval.
3. **All of it is open source and runs on your infrastructure.** Apache 2.0, with no paid tier holding back governance features and no per-token platform fee. LangSmith is proprietary, and self-hosting it takes an enterprise licence. Phoenix is source-available under the Elastic License 2.0. Langfuse's core is MIT, while protected labels and the audit log are paid. The cloud platforms are managed services.
4. **It is built against a failure model.** The governed path is tested by killing processes and checking what the downstream system saw, and a book explains every design decision behind it.

**Where they are ahead.** They are mature and widely used, with years in production. Their tracing and evaluation interfaces are more polished, and they integrate with more frameworks. The clouds host the models, scale for you and carry compliance certifications that a self-hosted alpha does not have. If all you need is to trace and evaluate, any of them is lighter than running CALIBER. And MLflow, which CALIBER builds on, is adding parts of this loop itself.

The full comparison, with its sources and an equally direct list of CALIBER's weaknesses, is in the repository: https://github.com/rrahimi-uci/caliber-suite/blob/main/docs/product/competitive-analysis.md

## Where the book and the code meet

In October I made the link explicit: CALIBER is the reference implementation of the book. That shows up in the repository in three ways.

**1. The book's failures became executable scenarios.** CALIBER has a suite of scenario tests. Each one proves a claim by acting on a real application and a real downstream system of record, and when the claim is about recovery, by killing a real process on purpose. The tests measure what the downstream saw, never what CALIBER logged, because a platform that lies about what it did must not be able to pass.

![Each failure became a test](images/04-the-week-in-code.png)

**2. The book's case is the test fixture.** The end-to-end scenario uses Harborlight's synthetic case, copied byte for byte from the book's companion code and pinned to a commit. A model proposes one document request. A different person approves that exact proposal. The platform sends it once, reads the result back from the downstream system, and exports evidence that replays without a second write. It is synthetic on purpose: nothing here makes a lending decision.

**3. Every chapter maps to a work package.** A traceability table ties each of the 28 chapters, and each platform contract in the book, to the package that implements it. The plan's final milestone does not pass while an in-scope row lacks a passing test.

So the three sentences have a concrete meaning in the code.

![Three sentences, three sets of controls](images/03-proposes-decides-proves.png)

## What is not done

The book has a principle I try to hold myself to: evidence before autonomy. The same applies to claims.

CALIBER is an alpha (0.1.0a1). The governed loop for prompts, the workflow studio, knowledge bases, Aria, the SDK and 21 hands-on labs run today on a laptop from one script. The stricter governed-execution path in the pictures above is switched on by a "reference profile". It is proven on synthetic fixtures with scripted models, and not yet in real-provider trials.

The Beta is not out. Its release gate is a list of evidence that includes an independent security review, and the latest report on that gate says "hold". Tools run in a process sandbox, not a container. There is no SSO or high availability yet. Nothing watches production traces and starts a refinement by itself.

The repository says all of this about itself, in a scope page that a contract test keeps in step with the code. I would rather publish a short list of true claims than a long list of hopeful ones.

## Where this is going: autonomy as a dial

It is tempting to ask when agents will run a business process on their own. I think that is the wrong question. Autonomy is not a switch a platform flips. It is a property of one use case, and it has to be earned.

The design CALIBER has adopted borrows from driving automation. It is planned, not built yet. Roles stay fixed: editor, reviewer, approver, owner. What changes, level by level, is who sits in each chair.

![Autonomy is a dial, set per use case](images/05-autonomy-ladder.png)

Three rules make it defensible:

1. **The owner is always a person.** "Fully autonomous" means people moved from the decision loop into governance. It does not mean they left.
2. **No one approves their own work**, human or agent. An agent that reviews must differ from the agent that wrote.
3. **Humans promote. The system demotes.** Moving up a level takes a measured track record and an owner's decision. A tripped metric moves a use case down one level at once.

Every increase in autonomy is paid for with evidence.

## The roadmap: what each release delivers

The autonomy levels come at the end of a release train. CALIBER is at its first stop today. Each later release has a written goal and an exit test, and read in order they close the gap between the alpha and the book:

- **Alpha, 0.1.0a1: shipped in October 2026.** The governed loop for prompts, skills and tools, the Workflow Studio, knowledge bases, Aria, the SDK and CLI, and 21 labs. It installs on a laptop.
- **Preview 1: pinned admission.** A run starts only with an immutable manifest of the versions, grants and context it may use, so a new release cannot change what a running case is allowed to use. Its engineering work is merged and has passed its acceptance report.
- **Preview 2: one governed external action.** A protected action, approved in its exact form by a different person, reaches the downstream system once. When the outcome is unknown, nothing is sent again until the system of record answers, even across restarts.
- **Preview 3: proof.** The outcome is verified against the system of record, history replays without side effects, and a new release candidate has to pass an evaluation gate.
- **Beta: one supported workflow.** A single governed workflow, documented and installable, across the UI, API, SDK and CLI. Its gate adds an upgrade from the alpha, a restore, a fault matrix, a bounded trial with real model providers and an independent security review.
- **Pilot: someone else runs it.** Two controlled use cases and a second connector, operated by someone outside the team, with credential leases, signed promotion, protected audit, isolated workers, budgets, restore drills and measured limits.
- **MVP: the whole book.** The complete single-tenant reference implementation: the autonomy levels, enterprise identity (OIDC and SCIM), regional cells and data residency, a governed knowledge hub, durable memory, agent-to-agent federation, and the book's companion case with a passing test for every row of the traceability table. It closes with an independent security and release review.

Previews 2 and 3 are partly built. The scenario tests above already run on `main`, and their gates are still open. No Preview has been published as a release yet.

![Each release is a gate, not a date](images/06-road-ahead.png)

I am not putting dates on it. Each release is a gate that passes on evidence, and a missed gate moves the release, not the criteria.

## Run it, read it, break it

- **Run CALIBER.** Clone the repository, add a model key, run `./start.sh`: https://github.com/rrahimi-uci/caliber-suite
- **Watch the overview.** Twelve minutes, real footage: https://rrahimi-uci.github.io/caliber-suite/overview-video.html
- **Compare it yourself.** The competitive analysis, with sources: https://github.com/rrahimi-uci/caliber-suite/blob/main/docs/product/competitive-analysis.md
- **Read the book.** Free PDF on Zenodo: https://doi.org/10.5281/zenodo.23395148. Its source and companion code: https://github.com/rrahimi-uci/building-enterprise-general-intelligence

If you build agents where mistakes have consequences, I would like to know where this breaks for you. Open an issue, or tell me in the comments which day of that week your team is living in right now.
