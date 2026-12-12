#!/usr/bin/env python3
"""Deterministic inventory for a Contemporary Web Architecture audit.

Stdlib only. Emits *evidence* (observations with file paths/sizes), not verdicts:
judging Pass/Risk/Fail/Unknown against Alex Russell's guidance is the agent's
job (see ../SKILL.md and ../references/checklist.md).

Usage:
    python3 audit_repo.py <repo> [--json OUT] [--md OUT]

Defaults: JSON to stdout. Exit 0 even when findings are bad; exit 2 on bad input.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

SKIP_DIRS = {
    ".git", "node_modules", "vendor", ".next", ".nuxt", ".svelte-kit",
    "dist", "build", "out", "target", "__pycache__", ".venv", "venv",
}
# build outputs we DO measure (sizes), without walking them as source
BUILD_DIRS = ["dist", "build", "out", ".next/static", "public/build"]
MAX_FILES = 20000
MAX_TEXT_BYTES = 2_000_000  # per-file cap for regex scans
DOC_SUFFIXES = {".md", ".rst", ".txt", ".adoc"}
TEXT_SUFFIXES = {
    ".html", ".htm", ".md", ".txt", ".js", ".ts", ".jsx", ".tsx", ".mjs",
    ".cjs", ".vue", ".svelte", ".astro", ".php", ".erb", ".ejs", ".hbs",
    ".njk", ".liquid", ".jinja", ".jinja2", ".css", ".scss", ".json",
    ".yml", ".yaml", ".toml", ".rb", ".py", ".rs", ".go", ".cshtml", ".razor",
}
TEMPLATE_SUFFIXES = {".erb", ".ejs", ".hbs", ".njk", ".liquid", ".jinja",
                     ".jinja2", ".php", ".astro", ".cshtml", ".razor", ".vue", ".svelte"}

# dependency -> (category, note). Categories are inventory labels, not verdicts.
DEP_NOTES = {
    "react": ("spa-framework", "React baseline; article treats in new projects as needs-justification"),
    "react-dom": ("spa-framework", ""),
    "vue": ("framework", "smaller SPA candidate per article fn4 if SPA justified"),
    "@angular/core": ("spa-framework", "Angular baseline; article treats in new projects as needs-justification"),
    "preact": ("framework-small", "named in article as smaller reactive option"),
    "svelte": ("framework-small", "named in article as smaller reactive option"),
    "solid-js": ("framework-small", "named in article as smaller reactive option"),
    "lit": ("web-components", "named in article; platform-aligned components"),
    "next": ("meta-framework", "check SSR/SSG + client-component scope; baseline JS is the question"),
    "nuxt": ("meta-framework", "check SSR/SSG + hydration scope"),
    "@remix-run/react": ("meta-framework", "check SSR + hydration scope"),
    "@sveltejs/kit": ("meta-framework", "check SSR/prerender + hydration scope"),
    "gatsby": ("meta-framework", "check page JS baseline"),
    "astro": ("meta-framework-optional-js", "Astro can ship zero JS; check client: directives"),
    "jquery": ("legacy-lib", "often reimplements platform behaviour"),
    "core-js": ("polyfill", "check browserslist targets driving this"),
    "@babel/preset-env": ("polyfill", "check targets/useBuiltIns"),
    "web-vitals": ("rum", "RUM collection present"),
    "lighthouse": ("lab-testing", ""),
    "@playwright/test": ("e2e-testing", "check for perf/journey assertions, not just clicks"),
    "puppeteer": ("e2e-testing", ""),
    "bundlesize": ("budget", "JS/CSS budget enforcement"),
    "size-limit": ("budget", "JS/CSS budget enforcement"),
    "webpack": ("bundler", ""),
    "vite": ("bundler", ""),
    "tailwindcss": ("css", "check content config / generated CSS size"),
}

PATTERNS = {
    "client_render_root": re.compile(r"createRoot\s*\(|ReactDOM\.render\s*\(|new Vue\s*\(|bootstrapApplication\s*\(|ng-bootstrap|mount\s*\(\s*['\"]#?(app|root)"),
    "client_directive": re.compile(r"['\"]use client['\"]|client:(load|idle|visible|media)|client:only"),
    "spa_router": re.compile(r"BrowserRouter|createBrowserRouter|VueRouter|createRouter\s*\(|ngRoute|\$routeProvider|historyApiFallback|HashRouter"),
    "server_render": re.compile(r"\bSSR\b|server-render|prerender|renderToString|renderToPipeableStream|getServerSideProps|getStaticProps|ssr\s*:\s*true|prerender\s*=\s*true|output\s*:\s*['\"](server|static|hybrid)"),
    "form_action": re.compile(r"<form[^>]+(action\s*=|method\s*=)", re.I),
    "anchor_nav": re.compile(r"<a\s+[^>]*href\s*=", re.I),
    "button_click_nav": re.compile(r"<button[^>]*onClick|onclick\s*=\s*['\"][^'\"]*(href|location|navigate|router)"),
    "noscript": re.compile(r"<noscript", re.I),
    "script_tag": re.compile(r"<script\b", re.I),
    "blocking_script_head": re.compile(r"<head[^>]*>(?:(?!</head>).)*?<script(?![^>]*\b(defer|async|type\s*=\s*['\"]module))", re.I | re.S),
    "view_transitions": re.compile(r"startViewTransition|@view-transition|cross-document|ViewTransition"),
    "speculation_rules": re.compile(r"speculationrules|SpeculationRules|prerender.*privacy|prefetch.*speculation", re.I),
    "service_worker": re.compile(r"serviceWorker\.register|navigator\.serviceWorker|workbox|@vite-pwa|vite-plugin-pwa"),
    "content_visibility": re.compile(r"content-visibility"),
    "css_contain": re.compile(r"(?<![\w-])contain\s*:"),
    "native_dialog_popover": re.compile(r"<dialog\b|popover\s*=|showModal\s*\(|inert\b"),
    "perf_observer": re.compile(r"PerformanceObserver|web-vitals|onLCP|onINP|onCLS|getEntriesByType\s*\(\s*['\"](largest-contentful-paint|navigation)"),
    "ua_sniffing": re.compile(r"userAgent|MSIE|Trident/|navigator\.appName"),
    "old_browser_warning": re.compile(r"outdated|upgrade your browser|update your browser|browser.*not supported", re.I),
    "virtualisation": re.compile(r"react-window|react-virtualized|tanstack.*virtual|virtua\b|virtual-scroll", re.I),
}

DOC_PATTERNS = {
    "doc_mpa": re.compile(r"\bMPA\b|multi-page|multiple pages|server-render(ed|ing)?\b", re.I),
    "doc_spa_justification": re.compile(r"single-page|SPA\b|session depth|navigations per session|long session|sticky session", re.I),
    "doc_progressive_enhancement": re.compile(r"progressive enhancement", re.I),
    "doc_bakeoff": re.compile(r"bake[- ]off|bakeoff", re.I),
    "doc_marginal_device": re.compile(r"marginal (device|user)|low-end|Moto G|slow 4G|throttl|performance inequality|global baseline", re.I),
    "doc_critical_journeys": re.compile(r"critical (user )?journey|critical flows|key user tasks", re.I),
    "doc_budget": re.compile(r"performance budget|byte budget|JS budget|budget.*(KB|byte|enforc)", re.I),
    "doc_lcp_inp_targets": re.compile(r"\bLCP\b|\bINP\b|P95|P90| Core Web Vitals", re.I),
    "doc_embedding": re.compile(r"\bembed(ded|ding|s)?\b|widget", re.I),
    "doc_screenshot_test": re.compile(r"screenshot|imagemap|image ?map", re.I),
    "doc_adr": re.compile(r"architecture decision|\bADR\b", re.I),
}

BUDGET_HINTS = re.compile(r"bundlesize|size-limit|maxAssetSize|maxEntrypointSize|performance\s*:\s*\{|budgets|Lighthouse.*budget|assert.*(size|bytes|kb)", re.I)
THROTTLE_HINTS = re.compile(r"throttl|Moto G|slow.?4g|4x CPU|CPU.*4|emulat.*device|device.*emulat|WebPageTest|webpagetest|lighthouse", re.I)
IMAGE_FORMATS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".ico"}


def rel(root: Path, p: Path) -> str:
    try:
        return str(p.relative_to(root))
    except ValueError:
        return str(p)


def read_capped(p: Path) -> str:
    try:
        return p.read_bytes()[:MAX_TEXT_BYTES].decode("utf-8", "ignore")
    except OSError:
        return ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo")
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--md", dest="md_out")
    args = ap.parse_args()

    root = Path(args.repo).expanduser().resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2

    files: list[Path] = []
    suffix_counts: Counter = Counter()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            files.append(p)
            suffix_counts[p.suffix.lower()] += 1
            if len(files) >= MAX_FILES:
                break
        if len(files) >= MAX_FILES:
            break

    report: dict = {
        "repo": str(root),
        "files_scanned": len(files),
        "truncated_at_file_cap": len(files) >= MAX_FILES,
        "top_suffixes": dict(suffix_counts.most_common(12)),
        "manifests": {},
        "dependencies_of_note": [],
        "browserslist": None,
        "architecture_signals": {},
        "platform_signals": {},
        "doc_signals": {},
        "build_output": {"present": False, "js_bytes": 0, "css_bytes": 0,
                        "largest_js": [], "file_count": 0},
        "images": {"by_format": {}, "largest": []},
        "fonts": [],
        "budgets_and_testing": {},
        "entrypoints": {},
    }

    # manifests / deps / browserslist
    for name in ("package.json", "deno.json", "composer.json", "Gemfile",
                 "requirements.txt", "pyproject.toml", "Cargo.toml", "go.mod"):
        p = root / name
        if p.is_file():
            report["manifests"][name] = rel(root, p)
    pkg_path = root / "package.json"
    pkg = {}
    if pkg_path.is_file():
        try:
            pkg = json.loads(read_capped(pkg_path))
        except json.JSONDecodeError:
            report["manifests"]["package.json_parse_error"] = True
    deps = {}
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        if isinstance(pkg.get(section), dict):
            deps.update(pkg[section])
    report["browserslist"] = pkg.get("browserslist")
    bl_rc = root / ".browserslistrc"
    if bl_rc.is_file():
        report["browserslist"] = read_capped(bl_rc).strip().splitlines()[:20]
    for dep in sorted(deps):
        if dep in DEP_NOTES:
            cat, note = DEP_NOTES[dep]
            report["dependencies_of_note"].append(
                {"name": dep, "version_spec": deps[dep], "category": cat, "note": note})
    # scoped/angular etc: flag prefixes too
    for dep in sorted(deps):
        if dep.startswith("@angular/") and dep not in {d["name"] for d in report["dependencies_of_note"]}:
            report["dependencies_of_note"].append(
                {"name": dep, "version_spec": deps[dep], "category": "spa-framework", "note": ""})

    # source + doc pattern scans
    arch_hits: dict[str, list[str]] = {k: [] for k in
        ("client_render_root", "client_directive", "spa_router", "server_render",
         "form_action", "anchor_nav", "button_click_nav", "noscript",
         "blocking_script_head", "ua_sniffing", "old_browser_warning", "virtualisation")}
    plat_hits: dict[str, list[str]] = {k: [] for k in
        ("view_transitions", "speculation_rules", "service_worker",
         "content_visibility", "css_contain", "native_dialog_popover", "perf_observer")}
    doc_hits: dict[str, list[str]] = {k: [] for k in DOC_PATTERNS}
    script_tag_files = 0
    text_files_with_script = []
    budget_files, throttle_files = [], []
    routes_hints = []

    for p in files:
        suf = p.suffix.lower()
        r = rel(root, p)
        parts = set(p.relative_to(root).parts)
        if parts & {"test", "tests", "__tests__", "e2e"} or ".test." in p.name or ".spec." in p.name:
            group = "testing"
        elif suf in DOC_SUFFIXES or "docs" in parts or r.lower().startswith(("readme", "adr", "docs/")):
            group = "docs"
        elif suf in TEXT_SUFFIXES:
            group = "source"
        else:
            group = None
        if group is None:
            continue
        text = read_capped(p)
        if not text:
            continue
        if group == "docs":
            for k, rx in DOC_PATTERNS.items():
                if rx.search(text) and len(doc_hits[k]) < 12:
                    doc_hits[k].append(r)
        if BUDGET_HINTS.search(text) and len(budget_files) < 12:
            budget_files.append(r)
        if THROTTLE_HINTS.search(text) and len(throttle_files) < 12:
            throttle_files.append(r + (" [testing]" if group == "testing" else ""))
        if group != "source":
            continue
        for k, rx in PATTERNS.items():
            if k == "script_tag":
                continue  # counted separately below
            target = plat_hits if k in plat_hits else arch_hits
            if rx.search(text) and len(target[k]) < 12:
                target[k].append(r)
        if PATTERNS["script_tag"].search(text):
            script_tag_files += 1
            if len(text_files_with_script) < 12:
                text_files_with_script.append(r)
        if any(seg in parts for seg in ("pages", "routes", "app", "views", "templates")):
            if len(routes_hints) < 20:
                routes_hints.append(r)

    report["architecture_signals"] = {k: {"count": len(v), "examples": v}
                                     for k, v in arch_hits.items()}
    report["architecture_signals"]["script_tag_files"] = {
        "count": script_tag_files, "examples": text_files_with_script}
    report["platform_signals"] = {k: {"count": len(v), "examples": v}
                                  for k, v in plat_hits.items()}
    report["doc_signals"] = {k: {"count": len(v), "examples": v}
                             for k, v in doc_hits.items()}
    report["budgets_and_testing"] = {
        "budget_hint_files": budget_files, "throttling_or_lab_hint_files": throttle_files}
    report["entrypoints"]["route_like_files_sample"] = routes_hints[:20]

    # html/templates inventory
    html_like = [rel(root, p) for p in files
                 if p.suffix.lower() in (".html", ".htm") or p.suffix.lower() in TEMPLATE_SUFFIXES]
    report["entrypoints"]["html_or_template_files"] = {
        "count": len(html_like), "examples": html_like[:20]}
    # single-root SPA smell: one html file containing root div + module script
    spa_smells = []
    for p in files:
        if p.suffix.lower() in (".html", ".htm") and p.stat().st_size < 500_000:
            t = read_capped(p)
            if re.search(r'id\s*=\s*["\'](root|app|__next|__nuxt)["\']', t) and "<script" in t:
                spa_smells.append(rel(root, p))
    report["entrypoints"]["single_root_html_smells"] = spa_smells[:10]

    # build output sizes (also collect build-dir images/fonts, skipped above)
    bo = report["build_output"]
    js_sizes = []
    build_assets = []
    for bd in BUILD_DIRS:
        bdir = root / bd
        if not bdir.is_dir():
            continue
        bo["present"] = True
        for p in bdir.rglob("*"):
            if p.is_file():
                bo["file_count"] += 1
                sz = p.stat().st_size
                suf = p.suffix.lower()
                if suf in (".js", ".mjs"):
                    bo["js_bytes"] += sz
                    js_sizes.append((sz, rel(root, p)))
                elif suf == ".css":
                    bo["css_bytes"] += sz
                elif suf in IMAGE_FORMATS or suf in (".woff2", ".woff", ".ttf", ".otf"):
                    build_assets.append(p)
    bo["largest_js"] = [{"bytes": sz, "file": f}
                        for sz, f in sorted(js_sizes, reverse=True)[:10]]

    # images / fonts
    img_counter: Counter = Counter()
    img_sizes = []
    for p in list(files) + build_assets:
        suf = p.suffix.lower()
        if suf in IMAGE_FORMATS:
            img_counter[suf] += 1
            img_sizes.append((p.stat().st_size, rel(root, p)))
        elif suf in (".woff2", ".woff", ".ttf", ".otf"):
            report["fonts"].append({"file": rel(root, p), "bytes": p.stat().st_size})
    report["images"]["by_format"] = dict(img_counter)
    report["images"]["largest"] = [{"bytes": sz, "file": f}
                                   for sz, f in sorted(img_sizes, reverse=True)[:10]]
    report["fonts"] = sorted(report["fonts"], key=lambda x: -x["bytes"])[:15]

    # CI workflows present?
    ci_dir = root / ".github" / "workflows"
    report["budgets_and_testing"]["ci_workflows"] = (
        [rel(root, p) for p in sorted(ci_dir.glob("*")) if p.is_file()] if ci_dir.is_dir() else [])

    json_text = json.dumps(report, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(json_text)
    else:
        print(json_text)

    if args.md_out:
        Path(args.md_out).write_text(to_markdown(report))
    return 0


def to_markdown(r: dict) -> str:
    L = [f"# CWA repo inventory — {r['repo']}", "",
         f"Files scanned: {r['files_scanned']}"
         + (" (capped!)" if r["truncated_at_file_cap"] else ""), ""]
    L.append("## Manifests / dependencies of note")
    L.append(f"- Manifests: {', '.join(r['manifests']) or 'none found'}")
    L.append(f"- browserslist: {r['browserslist']!r}")
    for d in r["dependencies_of_note"]:
        L.append(f"- `{d['name']}` ({d['category']}) {d['version_spec']}"
                 + (f" — {d['note']}" if d["note"] else ""))
    if not r["dependencies_of_note"]:
        L.append("- (no flagged dependencies from a manifest)")
    L.append("")
    for title, key in (("Architecture signals", "architecture_signals"),
                       ("Platform signals", "platform_signals"),
                       ("Doc signals", "doc_signals")):
        L.append(f"## {title}")
        for k, v in r[key].items():
            ex = ", ".join(f"`{e}`" for e in v["examples"][:4])
            L.append(f"- {k}: {v['count']}" + (f" — {ex}" if ex else ""))
        L.append("")
    bo = r["build_output"]
    L.append("## Build output / images / fonts")
    L.append(f"- Build output present: {bo['present']}; JS {bo['js_bytes']} B, "
             f"CSS {bo['css_bytes']} B across {bo['file_count']} files")
    for j in bo["largest_js"][:5]:
        L.append(f"  - largest JS: {j['bytes']} B `{j['file']}`")
    L.append(f"- Images by format: {r['images']['by_format']}")
    for im in r["images"]["largest"][:5]:
        L.append(f"  - largest image: {im['bytes']} B `{im['file']}`")
    L.append(f"- Fonts: {len(r['fonts'])} inventoried (top {len(r['fonts'])} shown in JSON)")
    L.append("")
    L.append("## Budgets / testing / entrypoints")
    L.append(f"- Budget-hint files: {r['budgets_and_testing']['budget_hint_files']}")
    L.append(f"- Throttling/lab-hint files: {r['budgets_and_testing']['throttling_or_lab_hint_files']}")
    L.append(f"- CI workflows: {r['budgets_and_testing']['ci_workflows']}")
    L.append(f"- HTML/template files: {r['entrypoints']['html_or_template_files']['count']} "
             f"; single-root smells: {r['entrypoints']['single_root_html_smells']}")
    L.append("")
    L.append("_Inventory only — verdicts require the judgment step in SKILL.md._")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
