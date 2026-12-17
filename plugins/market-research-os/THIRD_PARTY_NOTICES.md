# Third-party notices

market-research-os adapts ideas and some paraphrased content from the projects below. Each adapted skill names its sources in its own `## Sources` section.

## marketingskills — MIT License

Copyright (c) 2025 Corey Haines.

Used for: paraphrased domain guidance in `plugins/market-research-os/skills/*` (customer research, competitor profiling, market sizing, pricing research methods, product marketing, launch, A/B testing, marketing plan). The market-sizing reference in marketingskills is itself "adapted from a contribution by @imMamdouhaboammar (PR #418)"; that attribution is kept wherever its ideas are used.

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.

## Anthropic knowledge-work-plugins: product-management — Apache License 2.0

Copyright Anthropic, PBC.

Used for: paraphrased and modified guidance in `plugins/market-research-os/skills/*` (competitive brief, research synthesis, product brainstorming / HMW / Opportunity Solution Tree, PRD structure, roadmap formats, metrics hierarchy, stakeholder updates). These files are **modified** adaptations, not copies; the original is licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0). No trademark rights are granted.

## qa-skills — MIT License

Copyright (c) 2026 Petr Kindlmann.

Used for: the static eval pattern grammar (`A OR B`, `.*`, `(a|b)`, semantic patterns → judge) and the prompt-injection pattern families. Both are independent re-implementations in `plugins/market-research-os/src/mros/evals.py` and `plugins/market-research-os/src/mros/injection.py`; no code was copied.

## ai-job-search — MIT License

Copyright (c) 2026 Mads Lorentzen.

Used for: architectural patterns (URL-keyed evidence ledger, per-entity cache with TTL, "snippets are a lead, not a source", drafter/reviewer separation, manifest → renderer). Re-implemented; no code was copied.

## supergoal

The build of this repository was driven by the Supergoal workflow (phase specs, VERIFY blocks, 3-strike recovery, final audit). Its discipline mechanics inspired `plugins/market-research-os/methodology/PROTOCOL.md`; no code was copied.

## dataviz (Claude skill)

The chart colour palette (categorical order, sequential and diverging ramps, chart chrome) and mark specifications follow the `dataviz` skill's validated reference palette and were checked with its `validate_palette.js`.

## lieflat-charts — PolyForm Noncommercial 1.0.0 — ported

Source: Lieflat Charts (https://moxt.ai), the lieflat-charts skill. Licence: PolyForm Noncommercial 1.0.0; the full text and attribution are in `plugins/market-research-os/src/mros/render/lieflat/LICENSE`.

What is ported: `plugins/market-research-os/src/mros/render/lieflat/lieflat.js` reimplements the geometry of these chart templates for the engine's chart data — L13 hourglass stream, F12 dumbbell queue, F6 paired rungs, L20 parallel coordinates, F8 plumb scatter, F5 tick rows, F1 rung bars, F2 hairline line, F3 hairline area, L16 matrix heat, F4 tick donut, L14 hundred field — together with the small token helpers (deterministic jitter, reveal on scroll, label halos). Each renderer names its template in a header comment. The two colour themes in `themes.json` are the owner's palettes (Mindhalla and Forest), not Lieflat presets. The mapping is documented in `docs/charts.md`.

Pages that embed this module (every `index.html` research artifact, `examples/lieflat-gallery.html`) are derivatives and stay under PolyForm Noncommercial 1.0.0. market-research-os by Mindhalla is distributed free of charge for noncommercial use, which this licence permits. The legacy static renderer in `plugins/market-research-os/src/mros/render/charts.py` was written from scratch and is not a derivative.

## emilkowalski-skills

General typography and interface principles (tabular numbers in tables, locale-aware number formatting, no truncation of numbers, direct labels, no animation of data, borders over shadows, worst-case data testing) informed `plugins/market-research-os/methodology/templates/report.css` and the renderer. No code was copied.
