---
name: cwa-audit
description: >
  Audit any web repository against Alex Russell's Contemporary Web Architecture
  guidance (MPA-by-default, progressive enhancement, least client-side
  complexity, start-fast-stay-fast budgets, marginal device, critical-journey
  automation). Use whenever the user asks to check, audit, or review a repo or
  site's architecture against that guidance — or asks whether a project should
  be an SPA or MPA, whether React/Next/Angular/etc. is justified here, how much
  client JS is too much, or mentions progressive enhancement, bake-offs,
  performance budgets, "smaller than a screenshot", or the marginal user —
  even if they don't name the article or this skill.
---

# Contemporary Web Architecture Audit (`cwa-audit`)

Audit a repository against Alex Russell's *Contemporary Web Architecture
Guidance* (Part 1: New Projects, Dec 2026):
https://infrequently.org/2026/12/contemporary-web-architecture-guidance

Read `references/guidance.md` for the faithful distillation (the 11
recommendations, the manager checklist, and the footnotes that make the SPA
case conditional). Read `references/checklist.md` for per-area repo evidence
and Pass/Risk/Fail criteria. This file is the workflow; those files are the law.

**Scope honesty:** the source covers teams *starting fresh*. For legacy SPA
repos, grade direction of travel and quality of evidence, price migration
honestly, and do not claim the article mandates a rip-and-replace.

## Core stance (from the source, applied as judgment not slogans)

- Performance is evidence of mastery. The preferred fix is *less complexity to
  master*, not more tooling.
- Defaults carry the burden of proof: **MPA + progressive enhancement is the
  default; an SPA or SPA-premised framework must earn its place with evidence**
  (measured session depth, a bake-off, enforced budgets, journey automation on
  the marginal device). No artefact = the riskier choice fails, however
  competently built. See the conditionality section in `references/guidance.md`.
- HTML/CSS are compression formats for UI. Reimplementing platform behaviour
  in JS (navigation, menus, dialogs, forms) is a cost to justify, every time.
- Every KB of client JS is an IOU. Quantify shared cost and per-component cost
  separately: `latency = shared_costs + (per_component_cost × num_components)`.

## Workflow

Copy this checklist into your response/task tracking and work it in order:

```
CWA audit:
- [ ] 1. Scope: repo type, target audience/journeys if known, new vs legacy
- [ ] 2. Run scripts/audit_repo.py; record inventory JSON/MD paths
- [ ] 3. Read the load-bearing files the scanner flags (entry, routing, config)
- [ ] 4. Judge areas 1–15 (checklist.md) with evidence
- [ ] 5. Quantify: initial JS/CSS, shared baseline, screenshot test
- [ ] 6. Write the report in the template below
```

### 1. Scope

- Identify the target repo path (default: cwd). If it is not a web app/site
  (no HTML/templates/routing/manifests), say so plainly and stop — grade only
  what exists, usually N/A with reasons.
- Note new-project vs legacy if determinable (git history, docs). Record the
  HEAD commit and date, and whether build output is older/newer than source
  (mtimes) — an audit is a snapshot, and repos move. Note any
  user-supplied context: audience, session data, known constraints. User claims
  without artefacts are *claims*, recorded as such below.

### 2. Deterministic inventory

Run the bundled scanner (stdlib-only, read-only):

```bash
python3 <skill-dir>/scripts/audit_repo.py <repo> \
  --json /tmp/cwa-<repo-name>.json --md /tmp/cwa-<repo-name>.md
```

It inventories manifests/dependencies of note, browserslist, architecture and
platform signals, doc signals (bake-offs, journeys, budgets, targets…), build
output sizes, images/fonts, budget/lab hints, and entrypoint smells. It makes
**no verdicts**. If it reports truncation or a parse error, carry that into
the report's limits.

### 3. Verify by reading

Confirm every load-bearing scanner hit in the actual files, and check what the
scanner cannot:

- Entry point(s): single root div + client bundle, or real documents?
- Routing/rendering: server-rendered routes vs client router; where is
  hydration scoped (`'use client'`, `client:*`, islands) and how widely?
- Meta-framework config: SSR/prerender on, but what JS still ships per route?
- Critical-journey paths with JS disabled — trace one by reading templates/forms.
- Build config: budgets, chunking, compression, polyfill targets.

Framework *presence* is a signal, not a verdict — the same React app can be a
server-rendered MPA with islands or a full SPA. Judge the shipped architecture.

### 4. Judge (areas 1–15 in `references/checklist.md`)

Use exactly this vocabulary, one verdict per area, each backed by evidence
(file path + line/coordinate, byte count, or “searched X, absent”):

- **Pass** — evidence meets the guidance.
- **Risk** — works, but cost/complexity trend or missing guardrail will hurt.
- **Fail** — contradicts the guidance, *or* (for area 12 artefacts) the
  burden-of-proof evidence for a riskier choice is absent.
- **Unknown** — not determinable from the repo (culture, live RUM, unmeasured
  session depth). Never silently convert Unknown → Pass.
- **N/A** — area genuinely does not apply (e.g. no embedding surface), with reason.

Conditionality rules when judging an SPA / heavy framework:

1. Session depth: look for measured navigations-per-session in repo (docs,
   analytics configs, RUM queries). Break-even ≈ **10+ navigations**; below
   that, SPA presumptively unjustified. No data in repo → record it; do not
   assume long sessions. “Sticky/always-open app” claims need cohort/experiment
   data, per the article's footnote 11.
2. Bake-off: artefact rebuilding the workload slimmer, decided on pre-set
   speed/cost metrics? Absent → area 12 Fail for new projects.
3. Runtime diet: if reactive UI is justified, is it the smallest viable
   runtime, with the shared baseline measured and budgeted?
4. Enforcement: budgets + journey automation actually run (CI), on the
   marginal device/network profile — or merely configured?

Severity order in recommendations: (a) unjustified shared baseline /
client-complexity on critical journeys, (b) missing budgets/enforcement,
(c) missing journey automation & marginal target, (d) platform-native
substitutions, (e) documentation/policy gaps.

### 5. Quantify what the repo allows

- Initial-route JS/CSS bytes (build output if present; state raw vs gzipped,
  and that no build output = limited quantification).
- Shared baseline (largest/framework chunk) vs per-route JS → the
  start-fast-stay-fast decomposition, labelled heuristic.
- **Screenshot test:** compare initial payload to a screenshot-scale estimate
  for the page; flag if payload ≫ screenshot. Show the numbers, call it an estimate.
- Image/font inventory anomalies (hero PNG/JPG, many font weights, no
  `font-display`/preload where fonts block text).

Do **not** claim LCP/INP/CWV values from source alone. Those need lab/RUM —
if the repo has none, that's a finding (areas 9–11), and recommendations should
say how to get them (bench on marginal profile + RUM), not invent numbers.

### 6. Report (always this template)

```markdown
# Contemporary Web Architecture audit — <repo>

**Scope:** <new | legacy | unknown> · <app type> · scanned <date/files>
**Scanner:** <json/md artefact paths> · **Verdict:** <one line: e.g. "MPA/PE
defaults not followed; SPA unjustified on repo evidence; shared JS baseline
is the dominant cost">

## Verdict table
| # | Area | Verdict | Evidence (file:line / bytes / search) |
|---|------|---------|------------------------------------------|
(15 rows, checklist.md order)

## Quantification
- Initial JS/CSS: …, shared baseline: …, per-route heuristic: …
- Screenshot test: … (estimate, bases shown)

## What's missing (Unknown ≠ Pass)
- <evidence the guidance requires that the repo doesn't contain>

## Recommendations (prioritised)
1. <action, concrete file/config, expected effect on shared/per-component cost>
…

## Limits of this audit
- <repo-only: no live lab/RUM unless …; build output present/absent; scanner cap>
```

Tie every recommendation to area numbers. Prefer “remove/replace X with
native Y in <files>” over generic advice. For legacy SPAs, sequence
remediation (budget first, PE-ify critical journeys, shrink shared baseline,
then reassess framework) rather than demanding immediate migration.

## Stop rules

- No verdict without evidence; no evidence, no Pass.
- Don't invent numeric budgets and attribute them to the article — it gives
  the screenshot test and the ≈10-navigation break-even, not byte budgets.
  Derive budgets from the repo's marginal-device target and label them yours.
- Don't treat “React/Next present” alone as Fail, nor “SSR on” alone as Pass.
- Read-only by default: do not edit the audited repo unless asked.
- If a live URL (not just a repo) is in scope, repo findings still stand;
  live lab/RUM checks are a separate, labelled section — never blended.
