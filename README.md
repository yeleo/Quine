# Quine

> **No belief is immune to revision.**

AI now writes much of our code. Along the way it quietly makes decisions — which platforms to support, which library to use, what "done" means — and every one of them rests on assumptions about the world.

Then the world moves. A requirement changes. A version reaches end of life. A test proves an assumption wrong. And nobody can say which decisions were standing on it.

So you explain things to the AI again. It re-proposes what you already rejected. You review, re-check and re-decide. The human becomes the bottleneck — not because the AI is slow, but because **keeping everything consistent costs attention, and attention is the one thing that doesn't scale.**

## What Quine does

Quine is a shared notebook for you and your AI that remembers *why*.

- **Facts, goals, hunches, decisions and open questions are kept apart — and linked.** What is true, what you want, what you only suspect, what you chose, and what you don't know yet.
- **Confidence comes from evidence, not from sounding sure.** A fact counts as verified only after reproducible evidence and an honest search for counter-arguments. Someone's say-so — a human's or an AI's — counts, but only so far.
- **When something changes, you are told what it touches.** Refute a fact and Quine lists every decision that rested on it. Beliefs registered as contradicting each other are flagged as an error.
- **You talk; the AI does the bookkeeping.** You supply the facts and make the calls only you can make. The AI re-derives, cross-checks, and brings back only what needs your judgment, in small steps. *(Early — see Status.)*
- **Nothing is sacred.** There are no iron laws. Every conjecture states what would disprove it.

## A small example

Our own project keeps its decisions in Quine. One fact: *Python 3.10 is end of life.* One decision that rests on it: *require Python 3.12 or newer.* If someone later disproves the fact, the decision is marked as resting on a refuted premise, and everything downstream of it shows up in the impact report.

## Five-minute quickstart

1. **Install & verify environment:** [`docs/en/install.md`](docs/en/install.md) (`venv`, `pip install .`, and `quine --json doctor`).
2. **Write your first operations file (`quine-ops/1`):** Start from `quine ops-example` (starter workflow or single op) and `quine ops-schema` (envelope, `source.confirmation` fields, and all 20 operations), then preview before `--commit --expect-digest`.
3. **See realistic AI–human dialogues:** [`docs/en/dialogue-examples.md`](docs/en/dialogue-examples.md).
4. **Look up CLI commands & checks:** [`docs/en/cli.md`](docs/en/cli.md).

## Who it is for

Anyone building with AI coding agents who is tired of re-explaining, re-checking and re-deciding — solo builders, small teams, and anyone whose AI "forgets" last week's conclusions.

## What it is not

Not a chat-log archive. Not a replacement for tests. Not an oracle: it won't decide for you, and it cannot tell whether a person's statement is true — it only tracks how well supported it is.

## Status

Early and experimental (v0.4). Available now — an append-only event log; evidence-driven confidence; impact analysis; conflict detection; branching decisions with options; needs-review tracking; a write path (`quine apply`) that previews before it commits; fact-grounding rules (read-back confirmation, hedged claims become conjectures, unknowns become open questions); a dialogue protocol; and adapter files for Antigravity, Claude Code, Codex and DeepSeek Harness, written from their official docs but not yet tested inside those hosts. Still to come — trying it in real projects and measuring whether it helps (see [`docs/en/evaluation-plan.md`](docs/en/evaluation-plan.md)). Install: [`docs/en/install.md`](docs/en/install.md). Technical details live in [`docs/`](docs/).

## Why "Quine"?

After the philosopher W. V. Quine, who pictured knowledge as a web of belief in which no strand is exempt from revision — and after the programs that reproduce themselves, because this project is meant to be maintained with itself.

## Acknowledgments

Quine stands on a lot of earlier thinking.

**Ideas we build on**

- W. V. Quine, *Two Dogmas of Empiricism* (1951), and Quine & Ullian, *The Web of Belief* (1970) — the name and the stance.
- Karl Popper, *The Logic of Scientific Discovery* — falsifiability: a conjecture must say what would refute it.
- Jon Doyle, "A Truth Maintenance System" (*Artificial Intelligence*, 1979) — recording the reasons for beliefs and retracting what depended on them.
- Johan de Kleer, "An Assumption-based TMS" (*Artificial Intelligence*, 1986) — keeping alternative assumption contexts side by side.
- C. Alchourrón, P. Gärdenfors and D. Makinson, the AGM theory of belief revision (1985) — change as little as necessary.
- Robin Bloomfield and John Rushby, *Assurance 2.0* — confidence viewed from several perspectives, and actively hunting for defeaters.

**Related projects we have studied and will keep learning from**

[foghorn](https://pypi.org/project/foghorn-ai/), [Crux](https://github.com/ardey26/crux), [Hypotree](https://github.com/tygryso/hypotree), [MnemeBrain Lite](https://github.com/mnemebrain/mnemebrain-lite), [aelfrice](https://github.com/robotrocketscience/aelfrice), [ftl-beliefs](https://pypi.org/project/ftl-beliefs/), [dent8](https://github.com/xyzzylabs/dent8), and [Doorstop](https://doorstop-dev.github.io/doorstop/REQ.html) (whose suspect links inspired an early iteration of this project). See [`docs/en/related-work.md`](docs/en/related-work.md) for how Quine differs. When we adopt a design from any of them, we will credit it here.

If your work shaped ours and we missed it, please open an issue.

## Built with AI

Much of this code was written with AI assistance, directed and reviewed by the author. Commits carry `Assisted-by` trailers; see [CONTRIBUTING](CONTRIBUTING.md).

## License

Apache-2.0. Contributions are accepted under the Developer Certificate of Origin (`Signed-off-by`).
