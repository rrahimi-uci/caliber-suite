# Teaser video — narration script

**Runtime target:** about 2 minutes (the render measures each scene's narration and prints the total)
**Voice:** `en-US-AndrewMultilingualNeural` through `edge-tts`, rate `-4%` (the overview video's voice)
**Audience:** people scrolling a LinkedIn feed: engineers, architects and technical leaders who build AI agents
**Use:** uploaded with the feed post that announces the article; the captioned cut is for feeds that autoplay muted

This file is the single source of truth for the teaser's narration and scene order.
[`render_teaser.py`](render_teaser.py) parses it with the overview video's own pipeline
([`overview-video/generate_video.py`](../../overview-video/generate_video.py)), so the format is the same:

- Each `## Scene N — Title · Ns` heading starts a scene. The seconds are a planning estimate.
- The blockquote is spoken and captioned.
- The `visual:` comment names the scene in [`scenes/teaser.html`](scenes/teaser.html).
- An optional `hold:` comment keeps the picture up for that many extra seconds.

Scenes 4 and 5 play the overview video's recordings of the real product (`overview-video/footage/`). Everything else
is drawn, and is never dressed up as the product.

---

## Scene 1 — The week · 24 s

> An agent demo is easy. Then it meets a real week. Monday: a redeploy erases a running case. Tuesday: an uploaded document carries a hidden instruction. Wednesday: a request commits, but its confirmation is lost. Thursday: an auditor asks why. Friday: a cheaper model ships, with no code change. Five failures, and none of them is intelligence.

<!-- visual: t-week -->
<!-- hold: 0.5 -->

**On screen:** the five days appear as they are named, each with the property it breaks (durability, trust boundaries,
transactional effects, evidence, release control). The headline ends as "Five failures. None of them is intelligence."

---

## Scene 2 — The book · 14 s

> That week opens a book: Building an Enterprise General Intelligence Platform. Its argument is three sentences long. The model proposes. The system decides. The evidence proves.

<!-- visual: t-book -->
<!-- hold: 1.0 -->

**On screen:** the book's cover, its title and author, then the three sentences one at a time.

---

## Scene 3 — What CALIBER is · 15 s

> A book can only argue. CALIBER is the open-source software that has to prove it. It runs beside MLflow, and governs what an agent is made of: prompts, tools, skills, workflows and knowledge bases.

<!-- visual: t-caliber -->
<!-- hold: 0.5 -->

**On screen:** the CALIBER wordmark, "Open-source control plane for AI agents", "runs beside MLflow", five asset chips.

---

## Scene 4 — A failure, pinned · 13 s

> When a run fails, CALIBER pins the failure to a step and keeps the trace. Here, an account lookup got a five oh three, and the next step tripped over it.

<!-- visual: t-footage-fail -->
<!-- hold: 1.0 -->

**On screen:** the real product. A failed run, Recovery Diagnostics, then the Execution Debugger showing the lookup
step's `503`. Label: **Detect · diagnose**.

---

## Scene 5 — Autonomy with an audit trail · 15 s

> And when an AI assistant drafts the change, autonomy is a dial. Even at full autonomy, the author, the reviewer and the publisher are three identities, and each one lands in the audit log.

<!-- visual: t-footage-aria -->
<!-- hold: 1.2 -->

**On screen:** the real product. Aria's draft reaching **Published** at Full autonomy, then the audit log with
`aria-reviewer` and `aria-release` on separate rows. Label: **Aria · full autonomy**.

---

## Scene 6 — Where this is going · 20 s

> Where is this going? Autonomy per use case, in six levels. Agents take the editor's chair first, then the reviewer's, then the approver's. The owner is always a person. Humans promote, and the system demotes. This part is designed, and not built yet.

<!-- visual: t-ladder -->
<!-- hold: 1.2 -->

**On screen:** the L0 to L5 ladder (editor, reviewer, approver, owner; human or agent in each chair), then
"The owner is always a person", "Humans promote, the system demotes" and an amber **Designed · not built yet** stamp.

---

## Scene 7 — Read and run · 9 s

> CALIBER is in alpha, and open source. The book is free to read. Both links are in the article.

<!-- visual: t-cta -->
<!-- hold: 1.5 -->

**On screen:** `github.com/rrahimi-uci/caliber-suite` (alpha, Apache 2.0) and
`github.com/rrahimi-uci/building-enterprise-general-intelligence` (the book), then "Links in the article".

---

## Claims and where they were checked

Checked against `main` and the book repository on 2026-12-21. The article's own list is in
[`../claims.md`](../claims.md); the rows below are the ones the teaser speaks or shows.

| Claim | Evidence |
| --- | --- |
| The five-day week (redeploy, injected instruction, lost confirmation, auditor, cheaper model) and "none of them is intelligence" | The book, Chapter 1 ("Start with a demo that genuinely works") and the Closing Perspective table |
| "The model proposes. The system decides. The evidence proves." | The book's README and front matter |
| CALIBER is open source, runs beside MLflow, governs prompts, tools, skills, workflows and knowledge bases | `LICENSE`; `README.md` "What CALIBER is" |
| A failed run is pinned to a node with a trace; the lookup got a 503 and `decide` failed on it | `overview-video/narration_script.md` scene 6 and its claims table; the recorded footage |
| At Full autonomy, author, reviewer and publisher are three identities and the review and the publish are separate audit rows | `docs/reports/alpha/alpha-main-release-notes.md` "Aria's autonomy levels"; the recorded footage |
| Six autonomy levels per use case; the owner is always human; humans promote and the system demotes; planned, not implemented | `docs/architecture/adr/0004-autonomy-levels.md`; the release notes' "Planned" row |
| CALIBER is an alpha; the book is free to read | `README.md`; the book repository's licence (CC BY-NC-ND 4.0) and its `dist/` editions |

**Claims deliberately not made:** that CALIBER repairs a workflow by itself, that the autonomy ladder exists today,
that a Beta is out, or that the book's companion code is CALIBER.
