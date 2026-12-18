# Design-language profiles

Loaded on demand (DSN-35): the Designer opens this folder when drafting directions in a Foundation cycle or a
redesign, and the chosen profile files at every later design step; the Tester opens the chosen ones for the visual
lint (DSN-33), the Designer again at Design QA (DSN-34). A profile defines no rule: it fills in values the DSN rules
leave to the direction, and its closed list of catalogue exceptions (DSN-25). The shared core below holds under every
profile; no profile relaxes it.

**Shared core:** tokens only (DSN-3); every state designed (DSN-5); purpose and a reduced-motion variant for every
animation (DSN-6); no hover dependence, touch behaviour, state survives refresh (DSN-9, DSN-10, DSN-12); accessible
names and keyboard (DSN-14); contrast on the final blended colours and target sizes (DSN-15); one signature (DSN-24);
the "default considered → our choice" rows (DSN-23); reading floor and measure (DSN-26); spacing scale (DSN-28); one
icon family (DSN-30); the visual lint always runs (DSN-33).

## Profiles

| Id | Name | Status | Fits |
|---|---|---|---|
| `calm-operate` | Calm Operate | accepted (the DSN defaults written down) | operate, read |
| `glass-futuristic` | Glass / Futuristic | experimental — offered only with that label, until a benchmark accepts it | persuade, showcase; chrome and overlays |

An experimental profile is offered to the owner with its label; the pick records it (D-n). It becomes accepted only
through the kit's acceptance procedure: the same fixture product designed on `calm-operate` and on it, both through
Design QA with the lint on, and it meets the same bars (V1 and V3 at 5 on primary screens, averages ≥ 4) with no
accessibility regression and the frame budget met.

## Schema (every profile file has these sections)

| Section | Content |
|---|---|
| Id, status | stable id, never reused; accepted or experimental |
| Fits | product kinds, audiences, surface modes (DSN-23) |
| Colour | allowed DSN-27 strategies, measurable accent rules, theme handling |
| Type | scale ratio range, family roles (DSN-26) |
| Shape and depth | radius personality, elevation language (DSN-29) |
| Motion | timing table (DSN-31) per surface mode, signature moments allowed |
| Catalogue exceptions | the closed list of DSN-25 looks it permits; every other look stays refused |
| Extra checks | additions to the visual lint (DSN-33) and the rubric (DSN-34) |
| Fallbacks | what degrades and how (platform support, user preferences) |
| Anti-convergence | what the Designer still adds so two products on it do not look alike |

Every number in a profile is a starting value to tune from benchmarks, not a fact. A new profile is a kit change
(enrichment, MINOR) and starts experimental. The kit maintainer reviews the DSN-25 catalogue and every profile for
dated looks at every MINOR release.
