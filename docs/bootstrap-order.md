# CCTS Fluree bootstrap order

Deterministic load order for loading the Community Contribution Test Standard
into the platform ledger (one Fluree ledger, standard's own named graph per
ii-backend ADR-0005). Turtle files load directly; every file passes
`riot --validate` before loading (the same gate `check-standard.sh` runs).

Do **not** load generated shape2form outputs (merged bundles, Form IR, HTML)
into the ledger as standard artifacts. The annotation siblings and the
question register ARE loadable: they are part of the standard's published
corpus. The shape2form bundles (100–109) are carried over from 0.2.0 and are
stale against the 0.3.0 ontology until they are re-derived from the corpora. `option-sources.ttl` is loadable but exists primarily as the
serve-options registry (see serve-options-demo.md).

| Order | File                                                                         | Why this position                                                                                                                                                            |
| ----- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 10    | `catalog/catalog-entry.ttl`                                                  | The catalog entry is resolved first; everything else is fetched from its distribution                                                                                        |
| 20    | `ontology/ccts-ontology.ttl`                                                 | All CCTS classes and properties; everything below references them                                                                                                            |
| 25    | `informationCorpora/information-corpora.ttl`                                  | The information corpora: members (ontology properties), answer form, SPARQL query and completeness shape per corpus; the workflows' steps and the question register reference them |
| 30    | `glossary/ccts-glossary.ttl`                                                 | Concept schemes (activity types, land cover, disposal routes, approval status)                                                                                               |
| 40    | `glossary/knowledge-domains.ttl`                                     | Referenced by methodologies, KSR rules and review requirements                                                                                                               |
| 50    | `indicators/indicators.ttl`                                                  | Referenced by methodologies; serves the indicator picker                                                                                                                     |
| 60    | `methodologies/methodologies.ttl`                                            | References indicators + knowledge domains; serves the methodology picker                                                                                                     |
| 61    | `methodologies/applicability-shapes.ttl`                                     | References the registers and concept schemes                                                                                                                                 |
| 62    | `methodologies/variable-registry.ttl`                                        | References the methodologies and ontology properties                                                                                                                         |
| 70    | `reputationRequirements/ksr-rules.ttl`                                       | References knowledge domains; the requirement every review action carries (and the events and `iiplat:ReputationAdjustmentRule` nodes the Prototype does not apply) |
| 75    | `actions/actions.ttl`                                                        | The information actions (`iiplat:ProvideValue`, `iiplat:ReviewValue`): reference the ontology's properties (20), the corpora (25), the questions (120 — loaded later, referenced by IRI), the requirement of 70 and the review shapes of 92 |
| 90    | `informationCorpora/property-value-shapes.ttl`                                  | Authored value shape per corpus member and the evidence shapes: content of the `cctsshp:` namespace, reached by 92 |
| 91    | `informationCorpora/corpus-constraints.ttl`                                     | Authored cross-member constraints per corpus (design consistency, methodology applicability on the design, monitoring rules): reached by 92 |
| 92    | `informationCorpora/corpus-shapes.ttl`                                          | Generated (`tooling/generate_shapes.py`): dereified and reified wrappers, one review shape per reviewed property (the `iiplat:outputValidityTest` of the review actions of 75), corpus completeness shapes (`iiplat:corpusShape` of 25) and the review steps' `-approved` ASK tests |
| 94    | `workflows/applicability-tests.ttl`                                         | The authored applicability tests (SPARQL ASK queries): content of the `cctsshp:` namespace; the readiness and completion tests are the corpus shapes of 92 |
| 100   | `ui/contribution-design-ui-shapes.ttl`              | UI projection (pure structure)                                                                                                                                               |
| 101   | `ui/contribution-design-annotations.ttl`            | Generated presentation sibling (carries the cascade optionSource bindings)                                                                                                   |
| 102   | `ui/tree-planting-detail-ui-shapes.ttl`             | UI projection                                                                                                                                                                |
| 103   | `ui/tree-planting-detail-annotations.ttl`           | Generated presentation sibling                                                                                                                                               |
| 104   | `ui/clean-up-detail-ui-shapes.ttl`                  | UI projection                                                                                                                                                                |
| 105   | `ui/clean-up-detail-annotations.ttl`                | Generated presentation sibling                                                                                                                                               |
| 106   | `ui/tree-planting-monitoring-ui-shapes.ttl`         | UI projection                                                                                                                                                                |
| 107   | `ui/tree-planting-monitoring-annotations.ttl`       | Generated presentation sibling                                                                                                                                               |
| 108   | `ui/clean-up-monitoring-ui-shapes.ttl`              | UI projection                                                                                                                                                                |
| 109   | `ui/clean-up-monitoring-annotations.ttl`            | Generated presentation sibling                                                                                                                                               |
| 110   | `workflows/registration/registration-process.ttl`                   | The registration workflow; names tests of 92 and 94                                                                                                                                 |
| 111   | `workflows/monitoring-verification/monitoring-verification-process.ttl`        | The monitoring and verification workflow; names tests of 92 and 94                                                                                                                  |
| 112   | `workflows/implementation/implementation-process.ttl`                  | The implementation workflow; names tests of 92 and 94 |
| 113   | `workflows/registration/registration-bounty-templates.jsonld`        | The registration workflow's review-step bounty templates (one task per review action of 75); nested in the steps of 110 at publication |
| 114   | `workflows/implementation/implementation-bounty-templates.jsonld`      | The implementation workflow's review-step bounty templates; nested in the steps of 112 at publication |
| 115   | `workflows/monitoring-verification/monitoring-verification-bounty-templates.jsonld` | The monitoring and verification workflow's review-step bounty templates; nested in the steps of 111 at publication |
| 117   | `ui/option-sources.ttl`                                  | serve-options registry (paths reuse the form fields' sh:path IRIs) |
| 120   | `instruments/instruments.ttl`                                      | The authored question register: one `aiao:Instrument`/`schema:Question` per corpus member, `iiplat:measurand` → the property |

The three workflow definitions (110, 111, 112) are published to the platform through
the Workflows endpoint group rather than loaded: `tooling/emit_workflow_payload.py`
turns each into the `data` member of a `POST /workflows/create` request, with
the platform identifiers II assigns substituted for the standard's own names
(ii-backend TS-0013 §18.1) and the review steps' bounty templates (113, 114, 115)
nested in their steps under the steps' platform IRIs (TS-0001 "Bounty
templates"), and emits the workflow tests (94) with the corpus shapes they rest on (90,
91, 92) as the request's `definitions` member (§4.8.8), which the Workflow Handler writes
into the graph of the `cctsshp:` namespace — catalogued on the platform as
ledger-authored under CCTS's authority (TS-0030 "Namespace Authority") — under
its own identity; the Workflow Handler evaluates them against a subject on its
run's branch — a SHACL test in process, a SPARQL ASK query through the query
gateway (TS-0003 "Workflow Tests") — resolving each by its IRI. The standard's
own shapes (90–93) are content of the `ccts:` namespace, and the standard's
platform node names both namespaces under `iiplat:hasNamespace` (TS-0013
§11.1). Nothing here is enforced by the ledger itself.
