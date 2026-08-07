# Platform assumptions register

Every term or contract CCTS depends on that **no shipped platform artifact
defines today**. The rule (spec §D5): declare assumptions, never mint platform
terms silently. Where CCTS had to use an IRI anyway, the choice and its risk
are recorded here. Each entry names the ii-namespace issue where the
platform-side definition is proposed.

| # | Assumption | Where CCTS uses it | State on the platform side | Issue |
|---|---|---|---|---|
| 1 | **Workflow step gating predicates** `iiplat:testPrereqsSatisfactionWith`, `iiplat:testOutputCritSatisfactionWith` (domain `iiplat:WorkflowStep`, range: a `sh:NodeShape` or a Fluree smart function) | `dataRequirements/process-graphs/*.ttl` — every step's prerequisite and completion check | Used in ii-backend ts-0003's examples under an undeclared `ii:` prefix; in no TTL. CCTS uses the `iiplat:` namespace as proposed in the issue; final names/IRIs may change | [ii-namespace#24](https://github.com/IndependentImpact/ii-namespace/issues/24) (pre-existing) |
| 2 | **Standard ↔ workflow relations** — a standard *prescribes* a workflow (`iiplat:prescribesWorkflow` assumed) | `dataRequirements/process-graphs/*.ttl` | Belongs to the unpublished Standard Ontology; also raised in #24 §2 | [ii-namespace#24](https://github.com/IndependentImpact/ii-namespace/issues/24) / [#30](https://github.com/IndependentImpact/ii-namespace/issues/30) |
| 3 | **Standard Ontology** — standard identity, standard type, version, approval-status and knowledge-domain-requirement relations. CCTS mints `ccts:approvalStatus`, `ccts:requiresKnowledgeDomain` in its own namespace (as NIAS minted `nias-o:` equivalents) — both fail the "would every standard need to mint this?" test | `methodologies/methodologies.ttl`, `catalog/catalog-entry.ttl` | `<#ont-standard>` is `"planned"` in the ii-namespace catalog; no URI | [ii-namespace#30](https://github.com/IndependentImpact/ii-namespace/issues/30) |
| 4 | **Methodology Ontology** at `http://independentimpact.org/methodology/` (`meth:Methodology`, `meth:forIndicator`, `meth:methodCode`, `meth:hasVersion`, `meth:ApplicabilityCondition`, `meth:Variable`, `meth:VariableRole`, `meth:MonitoringRequirement`) | `methodologies/*.ttl` | Used by NIAS and GHG_methodologies; namespace has no published, resolvable artifact; `iiplat:Methodology` is explicitly a placeholder pointing at it | [ii-namespace#25](https://github.com/IndependentImpact/ii-namespace/issues/25) |
| 5 | **Indicator Ontology** at `http://independentimpact.org/indicator-owl/` (`ind:IndicatorDefinition`, `ind:hasUnit`, `ind:hasIndicatorStage`) | `indicators/indicators.ttl` | Exists in the skos_SDG repo and the ii-namespace catalog (external, status prototype); publication/resolvability not confirmed | [ii-namespace#25](https://github.com/IndependentImpact/ii-namespace/issues/25) |
| 6 | **Review mandate + outcome vocabulary** — VALIDATION/VERIFICATION mandates; APPROVED/REJECTED outcomes that workflow completion checks string-match | `vvr/review-requirements.ttl` defines CCTS-local concepts | No platform config scheme; ns/config/README flags review outcomes as unextracted; ts-0003 implies outcomes may be standard-specific. Platform should either publish a scheme or bless per-standard schemes | [ii-namespace#26](https://github.com/IndependentImpact/ii-namespace/issues/26) |
| 7 | **KSR ruleset vocabulary** — required-to-act / gained-on-accept / lost-on-reject per knowledge domain, domain bounds, decay. CCTS mints `ccts:` terms | `reputationRequirements/ksr-rules.ttl` | Protocol repo holds uncommitted draft `rep:`/`ims:` TTLs under namespaces absent from the catalog; nothing published | [ii-namespace#27](https://github.com/IndependentImpact/ii-namespace/issues/27) |
| 8 | **Question-register projection contract** — the derived register: one `aiao:Instrument` per property shape; predicates for phrasing, elicited property, and answer shape (CCTS mints `ccts:elicitsProperty`, `ccts:hasAnswerShape`) | `questionRegister/` + `tooling/generate_question_register.py` | ts-0009 Phase 2A prescribes hand-authored questions; the derived alternative needs platform blessing and platform-level predicate IRIs | [ii-namespace#28](https://github.com/IndependentImpact/ii-namespace/issues/28) |
| 9 | **Infocorp/infotrip terms** (`ii:InfocorpVersion`, `ii:infocorpShape`, `ii:hasInfocorpVersion`) | not used by CCTS (noted for completeness — the backend's information model depends on them) | Prose/LikeC4 only, no TTL | [ii-namespace#29](https://github.com/IndependentImpact/ii-namespace/issues/29) |
| 10 | **Tenant-standard namespace policy** — CCTS uses `https://independentimpact.org/standards/ccts/`; NIAS uses `https://nova.org.za/novaimpactaccountingstandard/`. Whether tenant standards may/should sit under `independentimpact.org` is undecided (touches the frozen URI-continuity decision) | every CCTS TTL | No policy; ii-namespace decisions 3 and 5 (URI continuity, catalog ownership/publisher) are open | [ii-namespace#31](https://github.com/IndependentImpact/ii-namespace/issues/31) |
| 11 | **Choice-wiring vocabulary** — `ccts:activityType`, `ccts:targetsIndicator`, `ccts:forActivityType` (register entry → activity type), `ccts:correspondsToActivityType` (activity class → activity-type concept), `ccts:knowledgeDomainsFromAppliedMethodology` (seat eligibility derived from project data). Every standard offering more than one activity type or methodology needs these — they fail the "would every standard need to mint this?" test | `ontology/ccts-ontology.ttl`, `indicators/`, `methodologies/`, `vvr/`, the cascade overlays and consistency conditionals | Nothing at platform level relates register entries to activity types or indicators for picker filtering, and nothing expresses data-dependent seat eligibility | [ii-namespace#30](https://github.com/IndependentImpact/ii-namespace/issues/30) (comment adds these terms) |

## Standing risks

- The `indimp:` vs `iiplat:` URI-continuity decision may relocate every
  `iiplat:` term CCTS references (`iiplat:Workflow`, `iiplat:WorkflowStep`,
  `iiplat:hasWorkflowStep`, `iiplat:title`, `iiplat:locationShapefile`,
  `iiplat:monitoringPeriod`). CCTS references only terms present in
  ii-namespace develop `ns/vocab/vocab.ttl` and accepts a mechanical rename.
- SHACL ownership (ii-backend#91 vs ts-0009): CCTS follows NIAS practice — the
  standard authors and owns its SHACL in its own repo. If ts-0009's
  II-authored model prevails, `dataRequirements/` becomes the input to that
  process rather than the artifact of record.
