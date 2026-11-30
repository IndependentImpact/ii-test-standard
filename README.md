# Community Contribution Test Standard (CCTS)

A structurally complete, deliberately minimal impact-accounting standard for the
Independent Impact platform. **CCTS is a development and demonstration fixture,
not a real standard.** No claim issued under it has any meaning outside testing.

Its purpose is to answer, in runnable form, the question _"what is a standard,
concretely, in the Independent Impact ecosystem?"_ — every component type a
standard must supply is present here in its simplest possible instantiation, so
the platform's full functionality (onboarding, forms, workflows, validation,
verification, reputation gating, packaging and ledger bootstrap) can be
exercised and demonstrated without waiting for a real standard such as the
[Nova Institute Impact Accounting Standard (NIAS)](https://github.com/IndependentImpact/NovaImpactAccountingStandard)
to be finalised.

## Domain

Two activity types, so the platform's **choice mechanisms** are exercised, not
just its components:

|                   | Tree planting                                         | Community clean-up                                                                                                     |
| ----------------- | ----------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Indicator         | trees surviving twelve months after planting          | area cleaned (m²)                                                                                                      |
| Methodology       | CCTS-M001: direct count with geotagged photo evidence | CCTS-M002: staged evidence — identify (GPS + photo), collect (bag count + photo), dispose (recycling/landfill receipt) |
| Knowledge domains | tree planting practice + field verification           | local area knowledge + field verification                                                                              |

## How the standard is built (0.3.0)

CCTS is written the way a standard for the platform is meant to be written,
stage by stage:

1. **Worldview.** CCTS subscribes to the AIA Ontology Suite — agents,
   activities, environments, methodologies, indicators, claims, statements —
   and governs activities (and their sites) through their lifecycle.
2. **Classes.** `ontology/` subclasses only what the suite lacks: the two
   activity types, their sites, and the evidence a claim points at.
3. **Lifecycle.** An activity goes through design → implementation → impact
   monitoring. Each stage is one workflow (`workflows/`).
4. **Properties.** One property per piece of information per stage
   (`ccts:treeSpecies-proposed`, `ccts:treeSpecies-implemented`,
   `ccts:treesSurviving`, …), and for every substantive one a boolean review
   property a reviewer answers (`…-acceptable`, `…-verified`).
5. **Information corpora.** `informationCorpora/` groups the properties into
   one `iiplat:InformationCorpus` per workflow step and activity type —
   design, implementation and monitoring, each with its validation or
   verification counterpart — with the form its answers take (a plain
   statement, a claim with evidence, a motivated review statement), the
   SPARQL query that selects it for an activity, and the shape that says when
   it is complete. Nothing links a core property to its review counterpart,
   or a proposed value to its implemented one, other than corpus membership.
6. **Questions.** `instruments/` drafts one question per corpus member:
   an `aiao:Instrument` and `schema:Question` whose `iiplat:measurand` is the
   property.
7. **Shapes.** `informationCorpora/property-value-shapes.ttl` constrains each
   property's value once; `tooling/generate_shapes.py` derives from it, the
   ontology and the corpora the wrappers (dereified, as the projector unwraps
   an owner's statements onto the activity; reified, as an agent submits
   them), the corpus completeness shapes and the review steps' completion
   tests (`informationCorpora/corpus-shapes.ttl`), with the cross-member rules
   of `informationCorpora/corpus-constraints.ttl`.
8. **Workflows and bounties.** Each step produces one corpus, its completion
   test is the corpus's completeness shape or, for a review step, the query
   that the latest judgement on every question is true; the review steps'
   bounty templates require the review corpus as the deliverable, the applied
   methodology's knowledge domains as reputation, and exclude the activity's
   author from the seat. A false judgement sends the owner back to the corpus
   and to a fresh review bounty.

Three conditional mechanisms are wired end to end:

1. **Register cascades** — the design form's indicator picker is filtered by
   the chosen activity type and the methodology picker by the chosen
   indicator, via shape2form `optionSource` constraints served from the CCTS
   registers (`ui/serve-options-demo.md`).
2. **Per-type corpora** — every corpus is defined per activity type, so a
   workflow has one compile step per type, applicable by the activity's class
   (`cctsshp:check-is-tree-planting`, `cctsshp:check-is-clean-up`), and each
   activity is held only to the requirements of its own type without any
   branching inside a shape.
3. **Methodology-derived reviewer eligibility** — which knowledge domains a
   review seat requires depends on the methodology the reviewed project
   applies. The workflows realise it as one bounty-anchored review step per
   methodology, each applicable only to an activity applying that methodology
   — an `iiplat:applicabilityTest`, which is a different question from the
   step's readiness — and carrying the bounty template whose reputation
   requirements are that methodology's knowledge domains (the templates are
   authored in JSON-LD beside the workflows, `*-bounty-templates.jsonld`, and
   nested in their steps at publication — ii-backend TS-0001 "Bounty
   templates"). A step that does not apply is neither offered nor required.

The consistency conditionals (methodology ↔ indicator ↔ activity type ↔
class) and the monitoring rules are SPARQL constraints in
`informationCorpora/corpus-constraints.ttl`, proven in
`tests/test_corpus_shapes.py`.

**Stale until re-derived:** the shape2form UI bundles and their workflow
YAMLs under `ui/` predate the remodel and still name
the old steps and properties; the UI layer is to be derived from the corpora
and the question register. `_to_delete/` holds the retired files of the
document-review model and the old generated register, to be removed from the
repository.

## Layout

| Path                      | Component                                                                                                                                                                                                                                                                                                                         |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docs/`                   | Ecosystem status, the minimum-viable-standard specification, the platform assumptions register, and the Fluree bootstrap order (`bootstrap-order.md`)                                                                                                                                                                             |
| `ontology/`               | The CCTS OWL extension — the subclasses CCTS governs and one property per piece of information per lifecycle stage (design → implementation → impact monitoring), each substantive one with a review counterpart; plus the choice-wiring properties                                                                                |
| `glossary/`               | SKOS concept schemes: the glossary (incl. the two activity types), land cover, disposal routes, evidence kinds, approval status, certificates; and the knowledge-domain scheme (`knowledge-domains.ttl`, the `ccts-kd:` namespace)                                                                                                 |
| `indicators/`             | Approved indicator register (2 concepts, each linked to its activity type)                                                                                                                                                                                                                                                        |
| `methodologies/`          | Approved methodology register (2, each linked to its indicator and activity type), applicability conditions (SHACL), variable registries                                                                                                                                                                                          |
| `reputationRequirements/` | KSR ruleset: the actions, events and requirements per domain (adjustment rules kept as later-phase design)                                                                                                                                                                                                                         |
| `informationCorpora/`     | The information corpora (`iiplat:InformationCorpus`), one per workflow step and activity type, with everything that constrains them: the authored value shape per member (`property-value-shapes.ttl`), the authored cross-member constraints (`corpus-constraints.ttl`) and the generated corpus shapes (`corpus-shapes.ttl` — wrappers, completeness shapes, review completion tests). The backbone of the workflows |
| `instruments/`            | The instrument register: one question per corpus member, each an `aiao:Instrument` and `schema:Question` with `schema:name`, `schema:text` and `iiplat:measurand`. Authored — the question text is the standards body's own — and held to the corpora by `tests/test_instruments.py`                                             |
| `workflows/`              | The workflows: the shared applicability tests (`applicability-tests.ttl`) and one directory per workflow holding its `iiplat:Workflow` definition (ii-backend TS-0003, one step per corpus) and the bounty templates of its review steps                                                                                            |
| `ui/`                     | The UI projection (shape2form bundles, overlays, workflow YAMLs, the serve-options registry) — **stale** since the 0.3.0 remodel, to be re-derived from the corpora and the instruments                                                                                                                                             |
| `releases/`               | Release manifests (`0.2.0`, `0.3.0`): every artifact with its role and load order                                                                                                                                                                                                                                                 |
| `catalog/`                | DCAT catalog entry for the whole standard, and the official-IRI map                                                                                                                                                                                                                                                                |
| `tooling/`                | Generators: the corpus shapes (`generate_shapes.py`; `--check` is the drift gate) and the workflow publication payloads (`emit_workflow_payload.py` — the standard's repository carries no platform UUIDs, II assigns them at the first draft save)                                                                                 |
| `tests/`                  | Conformance test suite                                                                                                                                                                                                                                                                                                            |
| `check-standard.sh`       | Single verification entry point                                                                                                                                                                                                                                                                                                   |

Shape and test IRIs live in the `cctsshp:` namespace whatever directory
authors them (`informationCorpora/` for the corpus shapes, `workflows/` for the
applicability tests): a namespace is a publication concept, a directory an
authoring one.

## Verification

```sh
./check-standard.sh
```

runs: Turtle validation (`riot --validate`) over every RDF file, the
question-register completeness check, the Python test suite (including the
pyshacl conditional-logic fixture matrix and the cascade wiring checks), and
the shape2form lint/emit/build pipeline for all five UI bundles.

## Provenance of the design

The component list reconciles three sources: the Independent Impact Protocol
(`05-a-Standards.md`, prose requirements), ii-backend's standard onboarding
pipeline and workflow tech specs (ts-0009, ts-0003, machine-readable
requirements), and NIAS as the worked example of current practice. See
`docs/minimum-viable-test-standard-spec.md`.
