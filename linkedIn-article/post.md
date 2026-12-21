# Feed posts

The article is long-form. These are the short posts that send people to it. LinkedIn shows about the first 210
characters of a post before "see more", so each one opens with the hook.

Attach the teaser video to the launch post, uploaded as a file, not pasted as a link:
`video/caliber-book-teaser.mp4` with `video/caliber-book-teaser.srt` as its captions, or
`video/caliber-book-teaser-captioned.mp4` if the caption upload is not offered (it is on desktop only).

## 1. Launch post (with the teaser video)

```text
An agent demo is easy. Then it meets a real week.

Monday: a redeploy erases a running case.
Tuesday: an uploaded document carries a hidden instruction.
Wednesday: a request commits, but its confirmation is lost.
Thursday: an auditor asks why.
Friday: a cheaper model ships, with no code change.

Five failures, and better reasoning fixes none of them. They all live in the system around the model.

That week opens my book, Building an Enterprise General Intelligence Platform. Its argument is three sentences long:

The model proposes.
The system decides.
The evidence proves.

Since the book came out in October, it has been downloaded more than 170 times, and many readers have asked me the same question: is there a platform that works the way the book describes?

This is my answer. A book can only argue, so I am building the software that has to prove it: CALIBER, the book's open-source reference platform for AI agents. It runs beside MLflow and governs what an agent is made of (prompts, tools, skills, workflows and knowledge bases) through one loop: author, test, evaluate, review, apply, roll back.

I wrote up how the two connect:

→ how each day of that week became an executable test
→ what works today and what does not yet. It is an alpha, and the Beta gate currently says "hold"
→ how it compares with LangSmith, Langfuse, Arize Phoenix and the cloud agent platforms, including where they are ahead
→ the roadmap, release by release, from the alpha to the whole book
→ where it is going: autonomy as a dial, set per use case, with a person as the owner at every level

Download the book, free PDF: https://doi.org/10.5281/zenodo.23395148
Run CALIBER, Apache 2.0: https://github.com/rrahimi-uci/caliber-suite
The full article is in the first comment.

Which day of that week is your team living in right now?

#AIAgents #AIGovernance #MLOps #OpenSource #EnterpriseAI
```

First comment, posted right after:

```text
Article: <paste the article's LinkedIn URL once it is published>
CALIBER (Apache 2.0, alpha): https://github.com/rrahimi-uci/caliber-suite
12-minute overview video: https://rrahimi-uci.github.io/caliber-suite/overview-video.html
The book (free PDF on Zenodo): https://doi.org/10.5281/zenodo.23395148
The book's source and companion code: https://github.com/rrahimi-uci/building-enterprise-general-intelligence
```

## 2. Short version (with `images/01-cover.png`)

```text
The model proposes. The system decides. The evidence proves.

Those three sentences are my book on governed enterprise AI. Since October it has been downloaded more than 170 times, and many readers have asked whether there is a platform that works the way it describes.

A book can only argue, so I am building the software that has to prove it: CALIBER, the book's open-source reference platform for AI agents.

New article: how the book's five failure modes became executable tests, what the alpha does today, what it does not do yet, and why I think autonomy is a dial and not a switch.

Download the book, free PDF: https://doi.org/10.5281/zenodo.23395148
Run CALIBER, Apache 2.0: https://github.com/rrahimi-uci/caliber-suite
The article is in the first comment.

#AIAgents #AIGovernance #OpenSource
```

## 3. Follow-ups, one image each

Space these a few days apart. Each stands alone and links back to the article in its first comment.

**The week** (`images/02-one-week-five-failures.png`)

```text
Five ways an agent fails in production, and none of them is intelligence.

Durability. Trust boundaries. Transactional effects. Evidence. Release control.

A better model fixes none of the five. The system around the model has to.

Which one has bitten your team?
```

**The week in code** (`images/04-the-week-in-code.png`)

```text
"Our platform handles failures" is a sentence. A test that kills the worker mid-send is evidence.

In CALIBER, each failure from the book's first chapter became a scenario test. The tests measure what the downstream system saw, never what the platform logged, because a platform that lies about what it did must not be able to pass.
```

**The autonomy ladder** (`images/05-autonomy-ladder.png`)

```text
"When will agents run this on their own?" is the wrong question.

Autonomy is a property of one use case, and it is earned. The roles stay fixed: editor, reviewer, approver, owner. What changes is who sits in each chair.

Three rules:
1. The owner is always a person.
2. No one approves their own work, human or agent.
3. Humans promote. The system demotes.

This is CALIBER's design for it. It is planned, and not built yet.
```

**How it compares** (`images/07-how-it-compares.png`)

```text
LangSmith, Langfuse, Arize Phoenix and the cloud agent platforms all trace and evaluate AI agents well. So why build CALIBER?

Because measuring a change is not the same as governing it. In CALIBER, evaluation evidence, a person's review, an audited apply and a rollback are the built-in path, for tools, skills, workflows and knowledge bases as well as prompts. It is all Apache 2.0, and it runs on your infrastructure.

Where they are ahead, and they are: maturity, polish, integrations and managed hosting. CALIBER is a young alpha.

The full comparison, with sources and CALIBER's weaknesses, is linked in the first comment.
```

**The roadmap** (`images/06-road-ahead.png`)

```text
Alpha → Preview 1 → Preview 2 → Preview 3 → Beta → Pilot → MVP.

Each release has a written goal and an exit test, and none has a date. Pinned admission. One approved external action. Proof and replay. One supported workflow. Someone else runs it. Then the whole book.

A missed gate moves the release, not the criteria.
```

## Notes

- [article.html](article.html) shows each post with a copy button and a character count. After editing this
  file, rebuild it with `python3 linkedIn-article/src/build_html.py`.
- Every statement in these posts is in the article, and [claims.md](claims.md) lists the evidence for each.
- The launch post and the short version carry the book and CALIBER links in the post itself, as asked. LinkedIn
  tends to show posts with outside links to fewer people; if reach matters more than convenience, move those two
  lines to the first comment, which already has them.
- "Downloaded more than 170 times" is Zenodo's count; "many readers have asked" is the author's statement. See
  claims.md.
- Do not claim more than the article does. In particular: CALIBER does not repair workflows by itself, the
  autonomy levels are not implemented, and the Beta is not released.
- LinkedIn limits a post to 3,000 characters. The launch post is about 1,700.
