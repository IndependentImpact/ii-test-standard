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

Three conditional mechanisms are wired end to end:

1. **Register cascades** — the contribution design form's indicator picker is
   filtered by the chosen activity type and the methodology picker by the
   chosen indicator, via shape2form `optionSource` constraints served from the
   CCTS registers (`dataRequirements/fluree/serve-options-demo.md`).
2. **targetClass branching** — the per-type detail and monitoring data
   requirements target the concrete activity classes, so one workflow test —
   an `sh:xone` of two class-conditioned alternatives, since a workflow test
   itself carries no target — names both shapes and only the right one fires.
3. **Methodology-derived reviewer eligibility** — which knowledge domains a
   review seat requires depends on the methodology the reviewed project
   applies (`vvr/review-requirements.ttl`). The workflows realise it as one
   bounty-anchored review step per methodology, each applicable only to an
   activity applying that methodology — an `iiplat:applicabilityTest`, which
   is a different question from the step's readiness — and naming the
   bounty template whose reputation requirements are that methodology's
   knowledge domains (`dataRequirements/process-graphs/`). A step that does
   not apply is neither offered nor required.

The canonical consistency conditionals (methodology ↔ indicator ↔ activity
type ↔ class) are SPARQL constraints in
`dataRequirements/contribution-design-shapes.ttl`, proven by the fixture
matrix in `tests/test_conditional_logic.py`.

## Layout

| Path                      | Component                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docs/`                   | Ecosystem status, the minimum-viable-standard specification, and the platform assumptions register                                                                                                                                                                                                                                                                                                                               |
| `ontology/`               | The CCTS OWL extension — only the predicates unique to its two activity types, plus the choice-wiring properties                                                                                                                                                                                                                                                                                                                 |
| `glossary/`               | SKOS concept schemes: glossary (incl. the two activity types), land cover, disposal routes, approval status                                                                                                                                                                                                                                                                                                                      |
| `indicators/`             | Approved indicator register (2 concepts, each linked to its activity type)                                                                                                                                                                                                                                                                                                                                                       |
| `methodologies/`          | Approved methodology register (2, each linked to its indicator and activity type), applicability conditions (SHACL), variable registries                                                                                                                                                                                                                                                                                         |
| `knowledgeDomains/`       | Knowledge-domain concept scheme (3 concepts)                                                                                                                                                                                                                                                                                                                                                                                     |
| `reputationRequirements/` | KSR ruleset: required / gained / lost reputation per action per domain                                                                                                                                                                                                                                                                                                                                                           |
| `vvr/`                    | Validation and verification requirements: review mandates, outcomes, seat policy                                                                                                                                                                                                                                                                                                                                                 |
| `dataRequirements/`       | Canonical SHACL data requirements, artifact identity contract, platform binding profile, workflow and applicability tests (`workflow-tests.ttl` — the SHACL node shapes and SPARQL ASK queries the workflows and their steps name, content of the `cctsshp:` namespace), UI projection (shape2form), the workflows (`process-graphs/` — `iiplat:Workflow` definitions per ii-backend TS-0003), Fluree bootstrap, release package |
| `catalog/`                | DCAT catalog entry for the whole standard                                                                                                                                                                                                                                                                                                                                                                                        |
| `questionRegister/`       | **Generated** — derived question register (one `aiao:Instrument` per property shape). Do not hand-edit.                                                                                                                                                                                                                                                                                                                          |
| `tooling/`                | Generators: question register; workflow publication payloads (`emit_workflow_payload.py` turns a workflow definition into the `data` of a `POST /workflows/create` request — the standard's repository carries no platform UUIDs, II assigns them at the first draft save)                                                                                                                                                       |
| `tests/`                  | Conformance test suite                                                                                                                                                                                                                                                                                                                                                                                                           |
| `check-standard.sh`       | Single verification entry point                                                                                                                                                                                                                                                                                                                                                                                                  |

## Verification

```sh
./check-standard.sh
```

runs: Turtle validation (`riot --validate`) over every RDF file, the Python
test suite (including the pyshacl conditional-logic fixture matrix and the
cascade wiring checks), the question-register regeneration drift check, and
the shape2form lint/emit/build pipeline for all five UI bundles.

## Provenance of the design

The component list reconciles three sources: the Independent Impact Protocol
(`05-a-Standards.md`, prose requirements), ii-backend's standard onboarding
pipeline and workflow tech specs (ts-0009, ts-0003, machine-readable
requirements), and NIAS as the worked example of current practice. See
`docs/minimum-viable-test-standard-spec.md`.
