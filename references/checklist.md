# Repo evidence checklist

How to judge each guidance area from a repository alone. Verdict vocabulary is
defined in SKILL.md: **Pass / Risk / Fail / Unknown / N/A**.
Rule of thumb: absence of evidence is **Unknown** for organisational practices,
but **Fail** where the article places the burden of proof on the riskier choice
(SPA/heavy framework with no justification artefact).

Scanner (`scripts/audit_repo.py`) supplies most *inventory* below. Always confirm
load-bearing claims by reading the cited files — config can lie (e.g. SSR enabled
in a framework that still ships a full client runtime for every route).

| # | Area | Look for in repo | Pass | Risk / Fail |
|---|------|------------------|------|-------------|
| 1 | Architecture default (MPA vs SPA) | Routing model; server rendering templates vs single root div + client router; `ssr`/`prerender` config; multiple HTML documents/entries | Server-rendered multi-page or per-route documents; JS-free default path works | **Fail** (new project): SPA-only with no justification artefact (see #12). Risk: hybrid where most routes still ship full runtime |
| 2 | Progressive enhancement | Forms with real `action`/`method`; `<a href>` navigation; content in HTML; `noscript` fallbacks; features degrade without JS | Critical journeys completable with JS disabled | **Fail**: blank page / non-functional UI with JS off; buttons+handlers reimplementing links ❌ |
| 3 | Least client-side complexity | Client JS per initial route; `client:` directives / `'use client'` scope; hydration-islands count; inline handlers | Little/no JS on first load; islands scoped to interactive fragments | Risk→Fail scaled by shared/per-component cost (#5) |
| 4 | Platform-native over JS reimplementation | Native `<dialog>`, `<details>`, popover, `<form>` validation, anchor navigation, CSS-only toggles/menus vs JS libs | Native element used | Risk: JS reimplementation of platform behaviour (custom dropdowns/menus/modals without ARIA/native basis) |
| 5 | Start fast, stay fast (budgets) | Budgets for JS/CSS/images/fonts (bundlesize, size-limit, Lighthouse budgets, build config); CI enforcement; shared deps list | Numeric budgets, enforced in CI, trending understood | **Fail**: no budget at all on a framework-heavy app. Risk: budgets exist but not enforced/never failed |
| 6 | Shared vs per-component cost | Framework/runtime baseline size vs per-route chunks (build output); shared vendor chunk size | Small shared baseline; per-route cost visible and bounded | Risk: shared cost alone exceeds typical page budget; Fail: shared cost > screenshot test (#7) |
| 7 | “Smaller than a screenshot” | Build output wire sizes for initial route (JS+CSS+critical assets); large hero images (format/dimensions) | Initial payload plausibly < screenshot of same page at average viewport | **Fail**: initial JS+CSS alone ≫ screenshot-scale (~hundreds of KB). Quote actual bytes; label estimates |
| 8 | Contemporary browsers assumed | `browserslist`, Babel `targets`/`useBuiltIns`, `core-js`/polyfill deps, legacy-browser shims, UA sniffing | Modern evergreen targets; no broad polyfill payload; outdated-browser warning instead | Risk: IE/old-Safari-era targets dragging polyfills; Fail: checking in large polyfill/runtime shims for dead engines |
| 9 | Critical journeys enumerated + automated | Docs listing journeys; Playwright/Puppeteer/WebPageTest/Lighthouse configs exercising them; CI schedules (nightly/PR) | Named journeys, automated, run in CI with perf assertions | Unknown if docs only; **Fail** if neither journeys nor any journey tests exist on a content/product site |
| 10 | Marginal device + network target | Throttling config (CPU/network), device emulation, documented target hardware/network, lab configs | Explicit target (e.g. defined Moto-G-class + slow-4G profile) used in bench | Risk: bench only on fast local/desktop defaults. **Fail**: no target and budgets derived from none |
| 11 | Metrics: lab + RUM, stricter-than-P75 goals | `web-vitals`, PerformanceObserver, analytics perf events; documented LCP/INP targets & percentiles; dashboards as code | RUM present; targets ≤ Google “good” treated as P95 (or plateau-derived); P90/P95 reviewed | Unknown: RUM code without goals. Risk: goals = P75 “good” only. Fail: no measurement of any kind |
| 12 | Evidence artefacts: bake-offs, SPA justification, policy | ADRs/docs: session-depth data, bake-off results w/ win metrics, architecture policy (MPA/PE default), escalation path | Artefact exists, is product-specific, cites data, predates/decides the choice | **Fail** for SPA/heavy-framework new project with none. Unknown for MPA: policy absent but practice compliant |
| 13 | Platform performance affordances | View Transitions, speculation rules, service worker, `content-visibility`, `contain`, font `preload`/`font-display`, modern image formats (WebP/AVIF/SVG), responsive images | Present where relevant (esp. on MPA: VT + speculation rules are the “app-like” answer) | Risk: MPA *without* them is not a fail — note as opportunity. Fail only if JS workarounds duplicate them wastefully |
| 14 | Embedding budget | Embed/widget entrypoints, separate small bundles, embed-specific budgets/limits in docs or config | Embed bundle separately budgeted, ≪ app budget | Risk: same app bundle reused as embed. Unknown if no embedding surface exists |
| 15 | Culture / hiring (weakly auditable) | Onboarding docs, performance guild/council notes, interview rubrics emphasising platform knowledge, “JS IOU” tracking | Traces exist and match practice | Usually **Unknown** from repo alone — say so; never Fail a repo for unobservable culture |

## Collection vs practice (area 11)

Presence of instrumentation is not a metrics practice. `web-vitals` code may
come from the repo, or be bundled inside an analytics SDK (posthog-js carries
its own web-vitals capture), so check for: explicit goals and percentiles
(README, dashboards, alert config), a documented marginal profile, and a review
cadence (area 12 artefacts). Library-only = **Risk**, not Pass; goals +
collection behind consent = Pass-ish; nothing = Fail.

## Device target (area 10)

Use the repo's *own* documented target if present (README, lighthouserc,
throttling config). Only fall back to a global-baseline assumption (e.g.
Moto-G-class + slow 4G) when none exists, and label it as an assumption to
validate against their analytics.

## Session-depth / break-even check

If the repo contains analytics/RUM code or docs with session/navigation counts:
compare against the article’s ≈10-navigations break-even for soft-nav SPAs.
Below it, an SPA is presumptively unjustified; at/above it, still require a
bake-off and budget evidence. If no session data exists in repo, record
“no session-depth evidence in repo” — do not assume long sessions.

## Quantification helpers (from build output, if present)

- Initial-route JS+CSS raw bytes and, if gzip/brotli sizes are in build stats, those too.
- Largest single JS chunk (proxy for shared baseline).
- JS bytes per route ÷ routes → crude per-component cost for the
  `shared + per_component × n` model. Label it a heuristic.
- Image inventory by format; flag PNG/JPG hero-sized images where WebP/AVIF/SVG fits.
- Script count per HTML/template file; blocking scripts in `<head>` without defer/async/module.

If there is no build output and building is out of scope, say quantification is
limited to dependency baselines (e.g. framework publish sizes are *not* in the
repo — do not invent them; mark Unknown).
