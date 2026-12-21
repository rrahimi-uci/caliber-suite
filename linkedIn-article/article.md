# A book made the argument. CALIBER has to prove it.

*How my book on governed enterprise AI connects to CALIBER, the open-source control plane for AI agents: what it does today, what it does not do yet, and where it is going.*

![The model proposes. The system decides. The evidence proves.](images/01-cover.png)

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

![CALIBER: the control plane for AI agents](images/video-poster.jpg)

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

Every increase in autonomy is paid for with evidence. From there the roadmap follows the rest of the book: credential leases and signed promotion, a governed knowledge hub and memory, agent-to-agent federation, regional cells.

![Each release is a gate, not a date](images/06-road-ahead.png)

I am not putting dates on it. Each release is a gate that passes on evidence, and a missed gate moves the release, not the criteria.

## Run it, read it, break it

- **Run CALIBER.** Clone the repository, add a model key, run `./start.sh`: https://github.com/rrahimi-uci/caliber-suite
- **Watch the overview.** Twelve minutes, real footage: https://rrahimi-uci.github.io/caliber-suite/overview-video.html
- **Read the book.** Free to read: https://github.com/rrahimi-uci/building-enterprise-general-intelligence

If you build agents where mistakes have consequences, I would like to know where this breaks for you. Open an issue, or tell me in the comments which day of that week your team is living in right now.
