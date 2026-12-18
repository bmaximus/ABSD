# Profile — Glass / Futuristic (`glass-futuristic`)

Status: **experimental** — offered only with that label until the acceptance in
`absd/playbook/design/profiles/README.md` passes; every number below is a starting value to tune. Shared core and
schema: the same README. Provenance: owner proposal (issue #16, 2026-12-18), LL-80.

| Section | Content |
|---|---|
| Fits | persuade and showcase surfaces; consumer apps; control panels where atmosphere is part of the product; the chrome and overlays of an otherwise calm product. Never dense tables or long-text surfaces: those stay solid (operate and read screens take `calm-operate`) |
| Colour | committed or drenched (DSN-27), ramps in a perceptual space; a dark base tinted toward the brand hue, elevation = a lighter surface; one accent, about 5–10 % of the visible area and only on interactive elements. The palette comes from the subject world (DSN-23): near-black plus a neon accent stays refused |
| Type | ratio ≥ 1.25 on persuade and showcase screens, DSN-26 floors unchanged; text on glass gets the light-on-dark weight compensation |
| Shape and depth | a surface material made of tokens: blur radius (≤ a cap token), saturation, tint opacity, a 1 px low-contrast edge highlight, one light direction. §2 declares the realisation: translucent blur (a backdrop filter or the platform's native material) or true refraction (a filter or shader layer) — blur is never called refraction. The edge highlight is the level's border for DSN-29: highlight plus a soft shadow, never a second border |
| Layer rules | glass only on chrome, overlays, hero and showcase cards; ≤ 3 blurred layers in view; never behind or on long text or dense tables; glass never nests |
| Motion | operate screens keep the DSN-31 table. Persuade and showcase screens: up to 3 signature moments per page at 500–800 ms, each naming the journey it supports; scroll-linked effects allowed; springs that settle without visible overshoot beyond a limit token; transform and opacity only (filter on a small declared set); a reduced-motion variant for each; nothing blocks input |
| Catalogue exceptions (closed) | decorative translucent panels within the layer rules; glow on the single accent (focus, active, primary) with a small radius token, no ambient neon edges; gradients on non-text surfaces (never gradient text, no purple-to-blue default); signature entrance moments over 500 ms as in Motion. Every other DSN-25 look stays refused |
| Extra checks | lint (DSN-33): blurred layers per screen; contrast of text on glass sampled over the worst-case backdrop (the lightest and darkest content that can pass beneath) on the blended colour; accent area share and accent on non-interactive elements; glass over text-heavy regions; a solid fallback and reduced-transparency and increased-contrast variants present; dropped frames or long tasks in the recorded motion over the product's budget on the target device class. Rubric (DSN-34): the material is consistent and declared; legibility holds over the worst backdrop; each motion moment earns its place |
| Fallbacks | each glass token has a solid fallback token, used where the platform lacks the effect and under reduced-transparency or increased-contrast settings; a missing fallback is Major on a primary screen |
| Anti-convergence | glass is a current trend: the signature (DSN-24) is not the glass itself, the palette is domain-derived, the default-considered rows name glass as the default and say what replaces the rest |
