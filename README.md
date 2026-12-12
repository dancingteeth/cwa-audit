# cwa-audit

An agent skill that audits a web repository against Alex Russell's
**Contemporary Web Architecture Guidance**.

**Source:** [Contemporary Web Architecture Guidance (Part 1: New Projects)](https://infrequently.org/2026/12/contemporary-web-architecture-guidance) · [the series](https://infrequently.org/series/contemporary-web-architecture/)

This is an independent distillation, not affiliated with the author. The
guidance is his; the distillation, checklist mapping, scanner, and verdict
vocabulary are this repo's interpretation. The source covers teams starting
fresh (Part 1); a legacy-remediation follow-up was announced but not published
at the time of writing.

## What it does

Ask your agent things like:

- "Audit this repo against contemporary web architecture guidance."
- "Should this project be an SPA or an MPA?"
- "Is React/Next/Angular justified here?"
- "How much client JS is too much for this site?"

The skill follows a fixed workflow:

1. **Deterministic inventory** — `scripts/audit_repo.py` (stdlib-only,
   read-only) records manifests, dependencies of note, `browserslist`, client
   vs server rendering signals, platform affordances (view transitions,
   speculation rules, service workers, `content-visibility`), documentation
   signals (bake-offs, budgets, device targets), build-output byte sizes,
   images and fonts. It makes **no verdicts**.
2. **Verification by reading** — the agent confirms load-bearing hits in the
   actual files; framework presence is a signal, not a verdict.
3. **Judgment** against 15 areas, one of **Pass / Risk / Fail / Unknown / N/A**
   each, with cited evidence.
4. **Quantification** where the repo allows it: initial JS/CSS bytes, shared
   baseline vs per-component cost, and the "smaller than a screenshot" test.
5. **Report** in a fixed template: verdict table, quantification, what's
   missing, prioritised recommendations, limits.

## The rules it encodes

- **MPA + progressive enhancement is the default.** An SPA or SPA-premised
  framework must earn its place with evidence: measured session depth
  (break-even is roughly ten or more navigations per session), a bake-off on
  objective metrics, enforced budgets, and journey automation on the marginal
  device. Missing evidence is a finding, not a pass.
- **Least client-side complexity.** HTML/CSS are compression formats for UI;
  reimplementing platform behaviour in JS is a cost to justify.
- **Start fast, stay fast.** `latency = shared_costs + (per_component_cost × n)`;
  shared framework/vendor weight is the usual culprit.
- **Evidence over checkbox.** No verdict without evidence; Unknown never
  silently becomes Pass; no invented LCP/INP numbers from source alone.

## Install

This is an agent skill folder (`SKILL.md` + bundled resources). Copy or
symlink it into a skills directory your agent reads:

```bash
# shared agent skills dir, e.g.
ln -s "$PWD" ~/.agents/skills/cwa-audit
# Claude Code
ln -s "$PWD" ~/.claude/skills/cwa-audit
```

Or copy the folder instead of symlinking.

## Standalone scanner

The inventory script also works on its own, no agent required:

```bash
python3 scripts/audit_repo.py <repo> --json out.json --md out.md
```

Exit code is 0 even when findings are bad; 2 on bad input.

## Repo layout

```
SKILL.md                 # workflow, verdict rules, report template
references/guidance.md    # faithful distillation of the source article
references/checklist.md   # 15 auditable areas with Pass/Risk/Fail criteria
scripts/audit_repo.py     # deterministic inventory scanner (stdlib only)
evals/                   # documented test prompts for iterating the skill
```

## Scope & limits

- Repo evidence only: live lab/RUM data, culture, and session depth are
  usually **Unknown** unless the repo documents them.
- Byte quantification needs build output; without it the report says the
  quantification is limited instead of inventing numbers.
- The article gives no byte budgets (only the screenshot test and the
  ≈10-navigation break-even). Budgets proposed in audits are derived from the
  repo's own target and labelled as such.

## License

MIT (see `LICENSE`). The linked article is © Alex Russell; this repo
summarises and cites it with attribution.
