# VANTAGE UI rules (always follow)

SCOPE
- Create or edit files ONLY in web/v2/ and tests/.
- Never touch web/index.html, scripts/, src/, data/ or run_all.py. Never rerun the pipeline.

DESIGN
- design-reference/<screen> is the source of truth. Every component, layout and interaction in that screen is a requirement, not an option.
- Ponytail "write less" never overrides design-reference fidelity.
- Do not copy layout code from web/index.html. Use it only for data calls.
- One tokens.css for colours and fonts: page #F7F4EE, sidebar #EFEAE0, amber chips for assumed/indicative, green for served. No colour drift between screens.

DATA
- Every number comes from the data through get() and fmt(). Never type a number by hand.
- "xx" in a reference screen is a placeholder: replace it with the real value.
- Never invent tooltip text. A tooltip only repeats the figure and its label.
- Reach is "a 10-minute trip". Never write "1 km" or "3 km".

ANSWER STYLE
- After each task, reply with a 3-line summary, not the code.

EXCEPTION: for the Map screen you may reuse the canvas drawing, pan/zoom and data-loading logic from the Map tab of web/index.html. The layout, controls and styling still come only from design-reference/map.

EXCEPTION 2: on the Where to build screen you may also reuse the map and corridor drawing logic and the /api/optimize call from web/index.html. Layout and styling still come only from design-reference.

EXCEPTION 3: on the Allocation screen you may reuse the map and allocation-block drawing logic and the data-loading calls from web/index.html. Layout and styling still come only from design-reference.

HONESTY: on Method & trust, never shorten, soften or remove a limit, an "assumed" or "synthetic" label, or a DEV- item that the old page shows. If the reference screen has less text than the old page, keep the old text.