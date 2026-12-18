# Proposal: selectable design-language profiles (issue #16, owner, 2026-12-18)

Verbatim from GitHub issue #16.

## Summary

**Ask:** let the Designer choose a named **design-language profile** per project (and per surface mode), instead of one global language plus per-screen exceptions. Start with exactly two profiles: **Calm Operate** (codifies today's defaults) and **Glass / Futuristic** (new, with its own rules and checks). Everything else (accessibility, states, tokens, contrast, reduced motion) stays one shared core that no profile can relax.

This issue is addressed to the kit itself: please process it with the ABSD-side enrichment procedure (`absd/playbook/process/enrichment.md`), dedupe against DSN-22..DSN-34, amend before adding, and generalize. Numbers below are **starting values to be benchmarked, not facts**.

## Problem

For a product whose owner wants a glossy, glass-like, strongly animated look (consumer apps, landing and showcase surfaces, home/IoT control panels), the kit currently works against that direction:

- DSN-25 lists "decorative translucent panels", "glows and neon edges", gradients and "near-black + one neon accent for anything technical" as generic looks. Each use needs a recorded brief reason, and an unrecorded one on a primary screen is **Major** (DSN-34).
- DSN-27 prefers solid colours to translucent ones.
- DSN-31 allows one 500–800 ms entrance moment and no page-load choreography on operate screens.

So the owner can only get that look by re-arguing the same exceptions on every screen of every product. The kit has no way to say "this product chose a different, internally consistent language, here are its rules and how to check them". Meanwhile DSN-23 already makes the Designer offer 2–3 directions and the owner pick at Gate UX, so the selection mechanism exists; the **named, checkable directions** are what is missing.

## What I want

1. A profile mechanism (schema below) in the design playbook, with the two profiles drafted here as the first entries.
2. The Designer offers directions at Gate UX **drawn from profiles when one fits the brief**, and records the chosen profile id in `design-system.md` §1. A profile can be chosen per surface mode (e.g. showcase screens Glass, operate screens Calm), because DSN-23 already assigns a surface mode per SCR.
3. The visual lint (DSN-33) and the Design QA rubric (DSN-34) read the profile: which catalogue exceptions are pre-approved, which extra checks apply.
4. Acceptance before the Glass profile ships as non-experimental: a benchmark comparison (below).

## Shared core (no profile relaxes these)

DSN-3 tokens only · DSN-5 every state designed · DSN-6 purpose and a reduced-motion variant for every animation · DSN-9/10/12 (no hover dependence, touch behaviour, user state survives refresh) · DSN-14 accessible names and keyboard · DSN-15 contrast computed on the **final blended colours**, targets ≥ 24×24 px (≥ 44 px primary touch targets) · DSN-26 reading floor and measure · DSN-28 spacing scale · DSN-30 one icon family · DSN-33 lint always runs · DSN-24 one signature element per product · DSN-23 "default considered → our choice" rows.

## Proposed profile schema

Each profile is a short file (suggest `absd/playbook/design/profiles/<id>.md`, size-budgeted like other playbook files) with:

| Field | Content |
|---|---|
| id, name | stable id (never reused) |
| Fits | product types, audiences, surface modes (operate, read, persuade, showcase) |
| Colour | allowed DSN-27 strategies, accent rules (measurable), dark/light handling |
| Type | scale ratio range, family roles |
| Shape and depth | radius personality, elevation language (DSN-29) |
| Motion | timing table (DSN-31 extension), allowed signature moments |
| Pre-approved catalogue exceptions | the **closed list** of DSN-25 items this profile permits; everything else stays refused |
| Extra checks | additions to the lint (DSN-33) and the rubric (DSN-34) |
| Fallbacks | what must degrade gracefully (platform support, user preferences) |
| Anti-convergence | what the Designer must still add so two products on this profile do not look alike |

## Profile 1: Calm Operate (id `calm-operate`)

Codifies the current defaults; changes no behaviour.

- **Fits:** operate and read surfaces; tools, dashboards, admin, forms, long-form reading.
- **Colour:** restrained (neutrals + one accent, DSN-27); accent only on primary actions, focus and key states.
- **Type:** ratio ≈ 1.125–1.25 per step (DSN-26); ≤ 2 families; tabular numerals for compared numbers.
- **Shape and depth:** one radius personality; border **or** shadow per elevation level (DSN-29).
- **Motion:** DSN-31 table unchanged; no page-load choreography on operate screens.
- **Pre-approved catalogue exceptions:** none.
- **Extra checks:** none beyond DSN-33/34.
- **Anti-convergence:** DSN-24 signature and domain-derived palette still required.

## Profile 2: Glass / Futuristic (id `glass-futuristic`), experimental until accepted

- **Fits:** persuade and showcase surfaces; consumer apps; control panels where atmosphere is part of the product; chrome and overlays of otherwise calm apps. **Not** for dense data tables or long text surfaces (those stay solid; see layer rules).
- **Colour:** committed or drenched (DSN-27), ramps in OKLCH. Dark base tinted toward the brand hue; elevation = lighter surface. One accent, measured: roughly 5–10 % of the visible area and only on interactive elements (lint-measurable). The "near-black + one neon accent" cliché stays refused: the palette must come from the product's subject world (DSN-23).
- **Surface material (tokens):** blur radius, saturation boost, tint opacity, edge highlight (1 px, low contrast), inner light/specular, one light direction. Two realisations are allowed and the design system **declares which**: (a) translucent blur (e.g. CSS `backdrop-filter`, or the platform's native material API on iOS/Android/desktop toolkits) and (b) true refraction (e.g. SVG filters or a shader/canvas layer in the browser, or a native shader). Plain blur must not be labelled "refraction".
- **Layer rules (starting values):** glass only on chrome, overlays, hero and showcase cards; at most 3 simultaneous blurred layers in view; never behind or on long text or dense tables; blur radius ≤ a token cap; glass surfaces do not nest.
- **Contrast and fallbacks (hard):** text on glass is checked at DSN-15 against the **worst-case backdrop** (lightest and darkest sample of the content that can scroll or animate beneath it), on the final blended colour. Each glass token has a solid fallback token used when the platform lacks the effect, and under reduced-transparency or increased-contrast user settings. Missing fallback is Major on a primary screen.
- **Edges and depth:** the edge highlight counts as the border for DSN-29 (a glass level may carry highlight + soft shadow; it must not also carry a second border). Glow: one accent only, small radius token, on focus/active/primary states; no ambient neon edges.
- **Motion:** DSN-31 extended for showcase/persuade surfaces only: up to 3 signature moments per page at 500–800 ms, scroll-linked effects allowed, springs allowed if they settle without visible overshoot beyond a token limit; still transform/opacity (and filter only on a small, declared set of elements), still a reduced-motion variant for every effect, still no motion that blocks input. Operate screens keep the Calm timing table.
- **Pre-approved catalogue exceptions (closed list):** decorative translucent panels (within layer rules) · glow on the single accent (focus/active/primary) · gradients on non-text surfaces (never gradient text; no purple-to-blue default) · a signature entrance moment beyond 500 ms. Everything else in DSN-25 stays refused.
- **Extra lint checks (DSN-33):** blurred-layer count per screen; blended-contrast samples over the worst-case backdrop; glow/accent area share and whether accent appears on non-interactive elements; presence of the solid fallback and reduced-transparency/contrast variants; glass on text-heavy regions; recorded-motion frame budget on the target device class (long-task or dropped-frame threshold per product).
- **Extra rubric items (DSN-34):** "material is consistent and declared (blur vs refraction)", "legibility holds over the worst backdrop", "motion earns its place (each signature moment names the journey it supports)".
- **Anti-convergence:** this look is a current trend; the Designer must add a domain-derived palette, a signature (DSN-24) that is not the glass itself, and fill the "default considered → our choice" rows; the maintainer's MINOR-release catalogue review (DSN-25) also reviews profiles for dated looks.

## Selection procedure

1. Foundation/redesign: the Designer drafts 2–3 directions as in DSN-23. When a profile fits the brief's surface modes, at least one direction is built on it; the brief's own look, a brand guide or an inherited design system still win.
2. The owner picks at Gate UX; §1 records the profile id per surface mode and any deviation with a reason.
3. Design QA scores against the profile's extra checks; a lint finding on a profile-specific rule is triaged like any DSN-33 finding.

## Suggested kit changes (for the ABSD side to decide and number)

- Amend DSN-23 (directions drawn from profiles; profile id in §1), DSN-25 (exceptions granted by a recorded profile count as the brief reason), DSN-27 (translucency allowed where a profile permits it, final-colour contrast unchanged), DSN-31 (timing table selected by profile and surface mode), DSN-33/34 (profile-driven checks).
- Add `profiles/` plus a short README or routing entry in `absd/playbook/README.md`; update the `design-system.md` template §1 with a `Profile:` line per surface mode.
- LEDGER entry, CHANGELOG entry citing this issue, MINOR version bump; keep within size budgets (RULES §9); `kit_lint` clean.

## Acceptance (please run before the Glass profile is un-flagged)

Use the existing benchmark fixtures (`benchmark/fixtures/*`): build at least one fixture product twice (Calm Operate vs Glass/Futuristic), each through Design QA with the lint on. Compare V1–V9 scores, lint findings, the a11y scan and recorded-motion frame budget. **Adopt** if Glass meets the same bars (V1 and V3 at 5 on primary screens, averages ≥ 4) with zero accessibility regressions; otherwise keep it labelled experimental and record why. Evidence for the glass-specific numbers above (layer counts, caps, accent share) comes from public creator material that I have **not** measured; treat every threshold as a hypothesis and tune it from the benchmark.

## Optional follow-ups (one issue each only if you want them)

- **Accent share lint:** measure accent area and "accent only on interactive elements" as a DSN-33 rule (useful for Calm Operate too).
- **Design QA remediation order:** list fixes in a fixed order (spacing, colour, icons, copy, type, layout, details, visuals, motion), so each pass does not undo the previous one.
- **Component state choreography contract:** per component, what persists and what transitions between states (e.g. a navigation rail ↔ expanded ↔ slide-over), as an addition to DSN-6.

## What I need back

1. Dedupe result: which parts already exist (say so and cite the rule ids) and which are new.
2. A disagreement note wherever you would change a rule, number or the schema; you own the final wording and ids.
3. A comment on this issue with the outcome (accepted / amended / rejected per item) and the version it landed in.


