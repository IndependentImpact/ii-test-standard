# Running the live cascade demo (Fluree + serve-options)

The contribution design form's indicator and methodology pickers are
register-backed: their options come from the CCTS registers in Fluree,
filtered by the sibling picker (activity type → indicator → methodology).
Offline, the wiring is verified by `tests/test_cascade_wiring.py` and by
shape2form lint; this doc runs it live.

## Pieces

- **Overlay** (`../shape2form/contribution-design.overlay.json`): declares the
  two fields as `optionSource: {sourceType: "fluree"}` with `constraints`
  binding the query parameters to sibling fields. This is the
  standard-owned half — no endpoint, no ledger name (NIAS ADR-0001 rule).
- **Registry** (`option-sources.ttl`): the serve-options half — the Fluree
  queries with `$FLUREE_LEDGER`, `$activityType` and `$indicator`
  placeholders, keyed by the same `sh:path` IRIs the compiled Form IR uses.
- **Data**: the registers loaded per `bootstrap-order.md` (orders 20–60 are
  sufficient for the pickers).

## Steps

1. Start a local Fluree (v4) and create a ledger, e.g. `ccts/demo`.
2. Load, in bootstrap order, at least: `ontology/ccts-ontology.ttl`,
   `glossary/ccts-glossary.ttl`, `indicators/indicators.ttl`,
   `methodologies/methodologies.ttl` (convert Turtle → JSON-LD or use a
   Turtle-capable loader; `riot --output=jsonld <file>` works).
3. Serve the option-search boundary (connection details come from flags/env,
   never from the standard's files):

   ```sh
   FLUREE_URL=http://localhost:8090 \
   shape2form serve-options --port 8095 \
     --ledger ccts/demo \
     --options dataRequirements/shape2form/contribution-design.overlay.json \
     dataRequirements/fluree/option-sources.ttl
   ```

4. Render the contribution design form: shape2form's `examples/ccts-demo`
   is CCTS-native (it ships these bundles compiled) — run
   `VITE_USE_FLUREE=1 npm run dev -w ccts-demo` there and its Vite proxy
   forwards `/api/options` to serve-options on port 8095; nothing needs
   repointing.

> Turnkey variant: the shape2form repo's `scripts/fluree-up.sh` +
> `scripts/fluree-seed.sh` stand up Fluree and seed *slim demo registers*
> (IRI + prefLabel + cascade edges only) into `independent-impact/ccts`.
> The recipe above instead loads the standard's real TTLs per
> `bootstrap-order.md` — same cascade, richer graph.

## What to demo

- The indicator picker is disabled with a "Select activity type first" status
  until an activity type is chosen; choosing **Tree planting** offers only
  *Trees surviving twelve months after planting*, choosing **Community
  clean-up** only *Area cleaned*.
- The methodology picker follows the indicator the same way (CCTS-M001 vs
  CCTS-M002).
- Changing the activity type re-queries the indicator options and clears the
  now-stale indicator and methodology selections.
- Submitting a design whose methodology does not match the indicator or
  activity type is rejected by the canonical consistency conditionals in
  `dataRequirements/contribution-design-shapes.ttl` — the same rules the
  cascade makes it hard to violate in the UI.
