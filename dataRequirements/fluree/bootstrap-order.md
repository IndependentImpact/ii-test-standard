# CCTS Fluree bootstrap order

Deterministic load order for loading the Community Contribution Test Standard
into the platform ledger (one Fluree ledger, standard's own named graph per
ii-backend ADR-0005). Turtle files load directly; every file passes
`riot --validate` before loading (the same gate `check-standard.sh` runs).

Do **not** load generated shape2form outputs (merged bundles, Form IR, HTML)
into the ledger as standard artifacts. The annotation siblings and the derived
question register ARE loadable: they are part of the standard's published
corpus. `option-sources.ttl` is loadable but exists primarily as the
serve-options registry (see serve-options-demo.md).

| Order | File                                                                         | Why this position                                                                                                                                                            |
| ----- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 10    | `catalog/catalog-entry.ttl`                                                  | The catalog entry is resolved first; everything else is fetched from its distribution                                                                                        |
| 20    | `ontology/ccts-ontology.ttl`                                                 | All CCTS classes and properties; everything below references them                                                                                                            |
| 30    | `glossary/ccts-glossary.ttl`                                                 | Concept schemes (activity types, land cover, disposal routes, approval status)                                                                                               |
| 40    | `knowledgeDomains/knowledge-domains.ttl`                                     | Referenced by methodologies, KSR rules and review requirements                                                                                                               |
| 50    | `indicators/indicators.ttl`                                                  | Referenced by methodologies; serves the indicator picker                                                                                                                     |
| 60    | `methodologies/methodologies.ttl`                                            | References indicators + knowledge domains; serves the methodology picker                                                                                                     |
| 61    | `methodologies/applicability-shapes.ttl`                                     | References the registers and concept schemes                                                                                                                                 |
| 62    | `methodologies/variable-registry.ttl`                                        | References the methodologies and ontology properties                                                                                                                         |
| 70    | `reputationRequirements/ksr-rules.ttl`                                       | References knowledge domains; types the standard's node `iiplat:ExpertiseStandard` and attaches its `iiplat:ReputationRequirement` / `iiplat:ReputationAdjustmentRule` nodes |
| 80    | `vvr/review-requirements.ttl`                                                | References the reputation requirements (`iiplat:hasReputationRequirement`), mandate/outcome schemes                                                                          |
| 90    | `dataRequirements/contribution-design-shapes.ttl`                            | Canonical shapes incl. the consistency conditionals, loaded into the standard's SHACL graph                                                                                  |
| 91    | `dataRequirements/monitoring-report-shapes.ttl`                              | Per-type monitoring shapes                                                                                                                                                   |
| 92    | `dataRequirements/artifact-identity-contract-shapes.ttl`                     | Neutral identity core                                                                                                                                                        |
| 93    | `dataRequirements/bindings/independent-impact/artifact-anchoring-shapes.ttl` | Binding profile — load together with 92 to restore full platform enforcement                                                                                                 |
| 94    | `dataRequirements/workflow-tests.ttl`                                        | The workflow tests (target-less SHACL tests reaching 61, 90 and 91 through `sh:node`; SPARQL ASK queries): content of the `cctsshp:` namespace                               |
| 100   | `dataRequirements/shape2form/contribution-design-ui-shapes.ttl`              | UI projection (pure structure)                                                                                                                                               |
| 101   | `dataRequirements/shape2form/contribution-design-annotations.ttl`            | Generated presentation sibling (carries the cascade optionSource bindings)                                                                                                   |
| 102   | `dataRequirements/shape2form/tree-planting-detail-ui-shapes.ttl`             | UI projection                                                                                                                                                                |
| 103   | `dataRequirements/shape2form/tree-planting-detail-annotations.ttl`           | Generated presentation sibling                                                                                                                                               |
| 104   | `dataRequirements/shape2form/clean-up-detail-ui-shapes.ttl`                  | UI projection                                                                                                                                                                |
| 105   | `dataRequirements/shape2form/clean-up-detail-annotations.ttl`                | Generated presentation sibling                                                                                                                                               |
| 106   | `dataRequirements/shape2form/tree-planting-monitoring-ui-shapes.ttl`         | UI projection                                                                                                                                                                |
| 107   | `dataRequirements/shape2form/tree-planting-monitoring-annotations.ttl`       | Generated presentation sibling                                                                                                                                               |
| 108   | `dataRequirements/shape2form/clean-up-monitoring-ui-shapes.ttl`              | UI projection                                                                                                                                                                |
| 109   | `dataRequirements/shape2form/clean-up-monitoring-annotations.ttl`            | Generated presentation sibling                                                                                                                                               |
| 110   | `dataRequirements/process-graphs/registration-process.ttl`                   | The registration workflow; names tests of 94                                                                                                                                 |
| 111   | `dataRequirements/process-graphs/monitoring-verification-process.ttl`        | The monitoring and verification workflow; names tests of 94                                                                                                                  |
| 115   | `dataRequirements/fluree/option-sources.ttl`                                 | serve-options registry (paths reuse the form fields' sh:path IRIs)                                                                                                           |
| 120   | `questionRegister/question-register.jsonld`                                  | Derived register (JSON-LD); references UI property shapes                                                                                                                    |

The two workflow definitions (110, 111) are published to the platform through
the Workflows endpoint group rather than loaded: `tooling/emit_workflow_payload.py`
turns each into the `data` member of a `POST /workflows/create` request, with
the platform identifiers II assigns substituted for the standard's own names
(ii-backend TS-0013 §18.1), and emits the workflow tests (94) as the
request's `definitions` member (§4.8.8), which the Workflow Handler writes
into the graph of the `cctsshp:` namespace — catalogued on the platform as
ledger-authored under CCTS's authority (TS-0030 "Namespace Authority") — under
its own identity; the Workflow Handler evaluates them against a subject on its
run's branch — a SHACL test in process, a SPARQL ASK query through the query
gateway (TS-0003 "Workflow Tests") — resolving each by its IRI. The standard's
own shapes (90–93) are content of the `ccts:` namespace, and the standard's
platform node names both namespaces under `iiplat:hasNamespace` (TS-0013
§11.1). Nothing here is enforced by the ledger itself.
