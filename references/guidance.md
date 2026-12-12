# Source distillation — Contemporary Web Architecture Guidance

Source: Alex Russell, “Contemporary Web Architecture Guidance” (Part 1: New Projects),
8 Dec 2026, updated 9 Dec 2026.
https://infrequently.org/2026/12/contemporary-web-architecture-guidance

Scope note: this is Part 1, written for teams starting fresh. A follow-up on legacy
React/SPA remediation was announced but not published at the time of writing.
For legacy repos, apply its defaults as direction of travel; do not present a
rip-and-replace as entailed by this source alone.

## Thesis

- Performance, security, reliability, and accessibility are not features. They are
  evidence of how a system was built — products with poor performance are, in a real
  sense, not in control of their systems.
- Mastery comes from raising management capacity (requisite variety) *or* reducing
  system complexity to fit existing capacity. The latter is almost always faster,
  cheaper, and more sustainable.
- The shortcut: reach for simpler tools first, leaving less complexity to master.
  In practice: efficient HTML and CSS over JavaScript frameworks.

## The 11 recommendations (new projects)

1. **Default to MPA architecture.** Most sessions are much shorter than designers
   hope. The SPA bet — send JS up front to speed later interactions — only pays if
   sessions are long *and* local optimistic UI reliably beats server round-trips.
   Leads must demonstrate with evidence, for the specific product/audience, that an
   SPA will deliver superior results. Footnote data point: break-even for soft-
   navigation SPAs is roughly **ten or more navigations per session**; below that,
   MPAs generally win on both first load and follow-on interactions, even for long
   sessions. “People launch once and never close it” is not evidence — it needs
   experiment/cohort data (e.g. a 30+ day experiment with 3+ months of
   post-experiment behaviour analysis, among consumers rather than enterprise
   users), not assertion.
2. **Rule of Least Client-Side Complexity; default to Progressive Enhancement.**
   Client code runs in an environment outside the developer’s control, so send/run
   as little as possible. HTML/CSS are compression formats for UI. Adopt/adapt the
   UK Government Digital Service progressive-enhancement policy and enforce it;
   breaching it needs escalation. “App-like” feel without an SPA: cross-document
   view transitions, speculation rules (prefetch/prerender on likely navigation),
   service workers for flaky-network resilience.
3. **Run bake-offs.** Rebuild the same workload in multiple styles; decide on
   objective criteria (speed, cost) set in advance. This reprices client-side work
   for management and proves the team *can* build in multiple ways. Directionally
   useful even at toy scale.
4. **Assume contemporary browsers and worst-case hardware.** All contemporary
   browsers auto-update. Legacy-engine handling, apart from PE itself, is: warn
   users and recommend updating. Work *with* the grain of the platform — prefer
   HTML/CSS-native solutions over JS-centric ones — for ongoing dividends in
   usability, reliability, accessibility, security, and performance.
5. **“Start fast, stay fast.”** Model client latency as
   `latency = shared_costs + (per_component_cost × num_components)`.
   Shared weight = frameworks, CSS resets, auth libraries, fonts, etc. Per-component
   = average transfer/compile/execute. SPA/JS-heavy sites burn the budget on shared
   (“vendor”) costs, leaving no room for fallibility on individual pages/components.
   Be ruthless about both terms.
6. **Ask “would an imagemap be smaller?”** The gut-check: if the LCP payload is
   larger than a screenshot of the page (average screen, last-generation image
   format), something is very wrong. Rationale: native markup compresses intent —
   e.g. ~50 bytes of `<a href>` buys URL parsing, formatting, visited state,
   click/tap/keyboard/context-menu handling, navigation, focus, and screen-reader
   support that would take orders of magnitude more JS/TypeScript to reimplement.
7. **Enumerate critical user journeys, then automate.** Everyone should be able to
   name the most common user tasks. Automate repeatable bench tests of those flows
   against the marginal user’s environment (WebPageTest-style automation on
   emulated marginal configurations); nightly at minimum, PR validation for
   sophisticated teams. First step is agreement on the journeys themselves.
8. **Identify the marginal device and network.** Decision-makers use top-end
   hardware/networks; the other 90%+ do not. Derive targets from the team’s own
   research (mind survivorship bias) or adopt conservative/global-baseline targets;
   derive performance budgets and bench configs from them. Give leaders low-spec
   devices — slow hardware makes tech-choice consequences real.
9. **Budget for embedding.** Widgets/embeds/chat components are junior partners:
   they must load in a fraction of a standalone app’s time/memory/CPU. Enumerate
   embed limits in design phase and work them into development processes.
10. **Quality requires a learning culture.** Open forums, management support for
    questioning frameworkist prescriptions, guardrails/early warnings, adaptable
    processes. (“Latency councils”, IOU mechanisms for JS debt, custom metrics.)
    Repo-auditable only in traces (docs, budgets, council/ADR notes) — see checklist.
11. **Hire for platform knowledge.** Interview for web-platform expertise, not
    popular-tool familiarity. Engineers who replace 10 KB of script with HTML/CSS
    are MVPs; deriding platform-native solutions as “hacks”/“not idiomatic” is the
    bias to flip. Repo-auditable only weakly (onboarding, interview rubrics in repo).

## Manager checklist (verbatim substance)

Teams are set up to fail until these are in place:

- MPA + Progressive Enhancement as default architecture, *codified in official policy*.
- Tone-at-the-top commitment to evidence over politics/framework thinking.
- Latency goals for LCP/INP *stricter* than Google’s site-wide P75 “good” — focus
  management review on P90/P95. First cut: treat Google’s “good” P75 thresholds as
  your **P95** target. Better: find your site’s performance plateau experimentally.
- Explicit network + device target (own data, or the global baseline from the
  Performance Inequality Gap series if none).
- Bench automation on (emulated) marginal devices; lab vs targets.
- Real-world metrics (RUM) triangulating lab data.
- Documented critical user journeys, regularly bench-tested end-to-end across full
  sessions, latency characterised across the session.
- Official policy encouraging bake-offs with objective win metrics.
- Regular senior-management-sponsored performance reviews.
- Regular “smaller than a screenshot” test on wire-size targets for page load and
  follow-on interactions.
- Hiring/promotion explicitly tied to end-user experience for the marginal user.

## Conditionality — when an SPA can be justified

The article is categorical about defaults, conditional about exceptions. An SPA (or
SPA-premised framework) needs *all* of, in evidence form:

- Measured session depth for this product/audience (break-even ≈10+ navigations),
  not assumed stickiness;
- A bake-off against a slimmer MPA/PE build on objective metrics;
- The smallest viable runtime if reactive UI is truly needed (footnotes name
  Preact, Lit, Svelte, Vue, Solid, LWC, FAST Element as smaller/faster candidates
  vs React/Angular baselines);
- Budgets enforced on both shared and per-component costs;
- Journey automation proving the bet pays on the marginal device/network.

Footnotes 4/5/9 are deliberately harsh, with a nuance worth keeping: footnote 9
says teams lacking basic metric fluency (LCP/INP) should start from a
markup-based, server-rendered MPA with minimal JS and explicit PE, and that
“React, Angular, Vue, and other SPA-premised frameworks must be forbidden until
you have achieved mastery over the simpler stack and know your users deeply.”
Footnote 4 is the *post-mastery* case: if an SPA is genuinely justified, pick one
of the smaller reactive options (it lists Preact, Lit, Svelte, Vue, Solid, LWC,
FAST Element) and aggressively shrink the baseline. Footnote 5 directs “abject
terror” at the JS-heavy defaults of Next.js, Nuxt, and TanStack. Read together:
pre-mastery the framework is banned; post-mastery, if you still build an SPA,
choose the smallest runtime. Treat every KB of client JS as an IOU /
high-interest loan.

## Platform affordances the article endorses (PE-compatible)

- Cross-document view transitions; speculation rules; service workers.
- `content-visibility`, `contain`, Shadow DOM — platform help to make work
  proportional to what is on screen, vs userland virtualisation.
- Semantic HTML elements (the `<a>` example) — accessibility/behaviour included.
- CSS/HTML-native UI patterns generally (dialogs, popovers, `:has()`, etc. —
  inventory what the repo actually uses rather than assuming).

## What this source does *not* give you

- No numeric JS/CSS byte budgets (except the screenshot/imagemap test and the
  10-navigations break-even). Do not invent precise budgets and attribute them here;
  derive budgets from the repo’s marginal-device target and say so.
- No legacy-migration playbook (Part 2 pending). For legacy SPAs, grade direction
  and evidence, and price migration honestly.
- No claim that any single framework banned-by-name guarantees performance;
  the argument is about defaults, baselines, and evidence burden.
