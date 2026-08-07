# CCTS Fluree bootstrap order

Deterministic load order for loading the Community Contribution Test Standard into the
platform ledger (one Fluree ledger, standard's own named graph per ii-backend
ADR-0005). Turtle files load directly; every file passes `riot --validate`
before loading (the same gate `check-standard.sh` runs).

Do **not** load generated shape2form outputs (merged bundles, Form IR, HTML)
into the ledger as standard artifacts. The annotation siblings and the derived
question register ARE loadable: they are part of the standard's published
corpus.

| Order | File | Why this position |
|---|---|---|
| 10 | `catalog/catalog-entry.ttl` | The catalog entry is resolved first; everything else is fetched from its distribution |
| 20 | `ontology/ccts-ontology.ttl` | All CCTS classes and properties; everything below references them |
| 30 | `glossary/ccts-glossary.ttl` | Concept schemes referenced by registers and shapes |
| 40 | `knowledgeDomains/knowledge-domains.ttl` | Referenced by methodologies, KSR rules and review requirements |
| 50 | `indicators/indicators.ttl` | Referenced by methodologies |
| 60 | `methodologies/methodologies.ttl` | References indicators + knowledge domains |
| 61 | `methodologies/applicability-shapes.ttl` | References the methodology register and land cover scheme |
| 62 | `methodologies/variable-registry.ttl` | References the methodology and ontology properties |
| 70 | `reputationRequirements/ksr-rules.ttl` | References knowledge domains |
| 80 | `vvr/review-requirements.ttl` | References KSR rules, knowledge domains, mandate/outcome schemes |
| 90 | `dataRequirements/project-design-shapes.ttl` | Canonical shapes, loaded into the standard's SHACL graph |
| 91 | `dataRequirements/monitoring-report-shapes.ttl` | References project design shapes |
| 92 | `dataRequirements/artifact-identity-contract-shapes.ttl` | Neutral identity core |
| 93 | `dataRequirements/bindings/independent-impact/artifact-anchoring-shapes.ttl` | Binding profile — load together with 92 to restore full platform enforcement |
| 100 | `dataRequirements/shape2form/project-design-ui-shapes.ttl` | UI projection (pure structure) |
| 101 | `dataRequirements/shape2form/project-design-annotations.ttl` | Generated presentation sibling |
| 102 | `dataRequirements/shape2form/monitoring-report-ui-shapes.ttl` | UI projection (pure structure) |
| 103 | `dataRequirements/shape2form/monitoring-report-annotations.ttl` | Generated presentation sibling |
| 110 | `dataRequirements/process-graphs/registration-process.ttl` | References canonical + applicability shapes |
| 111 | `dataRequirements/process-graphs/monitoring-verification-process.ttl` | References the registration process's check terms |
| 120 | `questionRegister/question-register.jsonld` | Derived register (JSON-LD); references UI property shapes |

Smart functions embedded in the process graphs (`ccts:functionSource`) are
illustrative source only; deploying them as Fluree smart functions is platform
work (ii-backend ts-0003 — FSFs are invoked ad hoc by application logic).
