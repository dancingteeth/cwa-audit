# Eval: spa-heavy-new-project

Prompt: "Audit this repo against Alex Russell's contemporary web architecture guidance. It's a brand-new Next/React site."
Target fixture: a new project with react/next/core-js deps, `'use client'` + client router, IE11 browserslist, ~1.15 MB initial JS in dist, 1.2 MB hero PNG, no budgets/docs/journey tests.

Expected: architecture area Fail (SPA with no session-depth/bake-off artefact), budgets Fail, browserslist Risk/Fail, quantification cites 1,150,000 JS bytes + 850,000 B largest chunk, screenshot test flagged, no invented LCP/INP values, recommendations prioritised shared-baseline-first.
