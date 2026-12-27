# Community Contribution Test Standard (CCTS)

A structurally complete, deliberately minimal impact-accounting standard for the Independent Impact platform. **CCTS is a development and demonstration fixture, not a real standard.** No claim issued under it has any meaning outside testing and demonstration.

Its purpose is to answer, in runnable form, the question _"what is a standard, concretely, in the Independent Impact ecosystem?"_ — every component type a standard must supply is present here in its simplest possible instantiation, so the platform's full functionality (onboarding, forms, workflows, validation, verification, reputation gating, packaging and ledger bootstrap) can be exercised and demonstrated without waiting for a real standard such as the [Nova Institute Impact Accounting Standard (NIAS)](https://github.com/IndependentImpact/NovaImpactAccountingStandard) to be finalised.

## Domain

The standard defines two activity types, so the platform's **choice mechanisms** are exercised, not just its components:

|                   | Tree planting                                                                                              | Community clean-up                                                                                                              |
| ----------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Indicator         | living trees (count) — the activity's impact in it is the surviving planted count over a monitoring period | area cleaned (m²) — the activity's impact in it is the area cleaned over a monitoring period, at most the identified waste area |
| Methodology       | CCTS-M001: direct count with geotagged photo evidence                                                      | CCTS-M002: staged evidence — identify (GPS + photo), collect (bag count + photo), dispose (recycling/landfill receipt)          |
| Knowledge domains | tree planting practice + field verification                                                                | local area knowledge + field verification                                                                                       |

## How the standard is built (0.4.0)

CCTS is written the way a standard for the platform is meant to be written, stage by stage:

1. **Worldview.** CCTS subscribes to the AIA Ontology Suite — agents, activities, environments, methodologies, indicators, claims, statements, things — and governs activities (and the sites they act on) through their lifecycle.
2. **Classes.** `ontology/` subclasses only what the AIA suite lacks: the two activity types and their sites.
3. **Lifecycle.** An activity goes through design → implementation → impact monitoring. Each stage is one workflow (`workflows/`). The first two are run for the activity; monitoring is run for an impact (ii-backend TS-0003 "Impacts"): an `impact:Impact` in the activity type's indicator that the owner creates on the platform with the activity as its provenance — in the registration workflow's third step, after the site is described and before the validation reviews, through the platform's Impacts group on the run's branch (an `iiplat:ProvideResource` action the step requires; ii-backend TS-0003 "Creating impacts in a design run"), so that the monitoring plan's impact is registered with the design — one per monitoring period, so that a later period is a further impact and nothing limits an activity to one survival check — which is what the activity-subject model of 0.4.0 did. An impact is single-indicator, so there is one impact corpus — and one impact subclass, which the owner types at creation beside `impact:Impact` and `impact:Event` — per indicator the standard accounts: `ccts:LivingTreesImpact`, `ccts:AreaCleanedImpact`, an impact _defined in_ that indicator (CCTS accounts one indicator per activity type, so its two line up with its two activity types; an activity measured on several indicators has one corpus per indicator).
4. **Properties.** One property per piece of information per stage (`ccts:treeSpecies-proposed`, `ccts:treeSpecies-implemented`, …) — except that what monitoring measures of an activity is not a property of the activity but of its impact, and impactont's: the monitoring period (`impact:hasTemporalLocation`) and the change in the indicator over it (`impact:hasIndicatorValueDelta` — the surviving trees, the area cleaned; its `data:lineage` names the data action that produced it, a stub until the Jellyfish integration); where what CCTS requires of a shared impact property differs by type (a count of trees, an area in square metres), the value shape is the corpus's (`cctsshp:<Corpus>-<local>-value`), not the property's — and for every substantive one a review question a reviewer answers — the reviewer's free-text finding on the owner's stated value (`…-reviewFinding`). Two **review predicates** carry the judgements themselves: `ccts:hasValidationReviewOutcome` (valid / invalid) for a design, `ccts:hasVerificationReviewOutcome` (verified / not verified) for an implementation or a monitoring value.
5. **Information corpora.** `informationCorpora/` groups the properties into one `iiplat:InformationCorpus` per workflow step and activity type — design, implementation and monitoring, each with its validation or verification counterpart — with the form its answers take (a plain statement, a supported claim, a review), the SPARQL query that selects it for its subject, and the shape that says when it is complete. The tree planting monitoring corpus is an `iiplat:ImpactInformationCorpus`: its subject is the impact, its members the impact's own properties, and its completeness builds on the platform's impact-complete shape (`iishape:ImpactComplete`). Its claims cite their evidence (`claimont:isSupportedBy`) — the count photograph — a resource in its own right, which any number of claims may cite: the claim's action names under `iiplat:supportWith` one supporting action, a provide-value action for `claimont:isSupportedBy` whose one statement is the claim's exhibit list, and that action comprises (`iiplat:comprisesAction`) the provide-resource actions (`iiplat:ProvideResource` — actions, not information actions: each creates or imports an artefact, so its question has no measurand of its own, only its parts, the artefact's metadata) producing the kinds of resource the claim may cite; since 2026-12-21 every claim is supported this way (the implementation claims and the clean-up monitoring claim too — the planting, collection and cleaned-area photographs, the disposal receipt), the `ccts:Evidence` node is retired, and since 2026-12-27 a support is the resource itself rather than a statement about the claim (ii-backend TS-0003 "Claims and their supports"). A photograph — the site's at design time (`ccts:sitePhoto`), a claim's — is a node of its own: a `schema:ImageObject` and `dcmitype:Image` whose IRI is its IPFS URI, carrying that URI as its `schema:contentUrl` and where it was taken (`schema:locationCreated`, a `schema:Place` with `schema:latitude` and `schema:longitude`); a claim may cite several; a receipt is a node too, a `schema:DigitalDocument` named the same way, carrying its content URL. A review corpus's members are the findings and the stage's review predicate; its query returns, for the owner's latest statement of every reviewed property, the latest registered review and its finding.
6. **Questions.** `instruments/` drafts one question per corpus member (the review predicates aside): an `aiao:Instrument` and `schema:Question` whose `iiplat:measurand` is the property — plus the resource questions the provide-resource actions are performed with (asking for the photograph or the receipt itself, with no measurand, their parts the resource's metadata), and the parts of the composite monitoring-period question (`impact:comprises`: the period's beginning and end).
7. **Information actions.** `actions/` declares, for every corpus member, the action of providing a value for it (`iiplat:ProvideValue`: the property, the question, the output's form) and, for every reviewed property, the
   action of reviewing a value of it (`iiplat:ReviewValue`: the property, the review predicate, the finding that motivates the review, the shape the review must conform to) — the explicit link from a core property to its review, and the carrier of the reputation requirements: every review action requires KSR in field verification; the knowledge domain the applied methodology demands besides is added by the workflow's review step.
8. **Shapes.** `informationCorpora/property-value-shapes.ttl` constrains each property's value once; `tooling/generate_shapes.py` derives from it, the ontology, the corpora and the actions the wrappers (dereified, as the projector unwraps an owner's statements onto the activity; reified, as an agent submits them), one review shape per reviewed property (the review-value action's output validity test), the corpus completeness shapes and the review steps' completion tests (`informationCorpora/corpus-shapes.ttl`), with the cross-member rules of `informationCorpora/corpus-constraints.ttl`. A core corpus needs no "latest value" rule of its own: the projector writes an owner's statement onto the activity as an upsert, which replaces the predicate's earlier value rather than adding to it (ii-backend TS-0005 Addendum B, probes U1 and A4), so the unwrapped subject holds one value per member and `sh:maxCount 1` is sound; only the reified statements accumulate, which is why the review queries select the owner's latest statement by its source message's consensus timestamp.
9. **Workflows and bounties.** Each step produces one corpus, from which the actions it requires are derived; its completion test is the corpus's completeness shape or, for a review step, the query that the latest review of every reviewed statement carries the accepted outcome. A review step's bounty template holds one task per review-value action, filled at instantiation with the owner's latest statement as the task's subject and with the requirements derived from the action's rule and the step's own (the applied methodology's knowledge domain), and its seat excludes the activity's author. A review that is not accepted sends the owner back to the corpus and to a fresh review bounty for what changed. The completion test takes any registered review of the statement and does not check the task's outcome (`iibount:taskOutcome`, written by the termination record): until the platform implements disputes (ii-backend TS-0001 "dispute", ROADMAP #15b), a registered review already implies a qualified reviewer — the seat's reputation requirements and the author exclusion are enforced when the seat is assigned, and nothing can yet dispute a deliverable — so the outcome check would add only a wait for the bounty's termination. It is deliberately deferred until disputes exist; a review that is disputed and rejected will then stop counting without a change to the standard.

Three conditional mechanisms are wired end to end:

1. **Register cascades** — the design form's indicator picker is filtered by
   the chosen activity type and the methodology picker by the chosen
   indicator, via shape2form `optionSource` constraints served from the CCTS
   registers (`ui/serve-options-demo.md`).
2. **Per-type corpora** — every corpus is defined per activity type, so a
   workflow has one compile step per type, applicable by the activity's class
   (`cctsshp:check-is-tree-planting`, `cctsshp:check-is-clean-up`; for the
   monitoring workflows, run for an impact, by the impact's subclass, its
   indicator and the class of its activity, `cctsshp:check-impact-of-tree-planting`,
   `cctsshp:check-impact-of-clean-up`), and each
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
class) and the monitoring rules (a living-trees impact's period begins no
earlier than twelve months after the planting date of the activity it is the
impact of, and its change in living trees is at most the trees planted; an
area-cleaned impact's period begins no earlier than the clean-up date and its
area cleaned is at most the identified waste area of the site the impact is
a change in — reached through `impact:hasProvenance` and, for the site,
`impact:isStateDeltaOf`) are SPARQL constraints in
`informationCorpora/corpus-constraints.ttl`, proven in
`tests/test_corpus_shapes.py` with a snapshot of the platform's shapes
(`tests/fixtures/platform-shapes.ttl`) resolving the `iishape:` nodes.

**The UI layer is derived, not authored.** `tooling/generate_ui.py` projects
the standard onto shape2form forms — one bundle per information corpus (UI
shapes, overlay, annotations) and one workflow YAML per process graph — from
the corpora, the instruments, the actions and the value shapes, under one
rule: _a form is the shape of what the agent submits_. A design corpus, whose
statements the projector unwraps, is one form on the activity (the site it
acts on a register-backed select over the ledger's sites), and a site corpus
one form on the site — each the projection of the corpus's completeness
shape; a claim, which
carries its supports, and a review, which carries a finding, are each submitted
as a node of their own and get a form of their own — the projection of the
generated `<local>-claim` and `<core>-review` wrappers (value, or a value
subform for a claim about an impact, + supports subform; finding subform +
outcome), one review form being one bounty task.
Labels and help are the questions' `schema:name`, `schema:text` and
`skos:note`; the register-backed pickers (indicator, methodology) take their
cascade bindings from `ui/option-sources.ttl`. `--check` is the drift gate
(`tests/test_ui_projection.py`).

## Layout

| Path                      | Component                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docs/`                   | Ecosystem status, the minimum-viable-standard specification, the platform assumptions register, and the Fluree bootstrap order (`bootstrap-order.md`)                                                                                                                                                                                                                                                                                                                                    |
| `ontology/`               | The CCTS OWL extension — the subclasses CCTS governs and one property per piece of information per lifecycle stage (design → implementation → impact monitoring), each substantive one with a review counterpart; plus the choice-wiring properties                                                                                                                                                                                                                                      |
| `glossary/`               | SKOS concept schemes: the glossary (incl. the two activity types), land cover, disposal routes, approval status, certificates; and the knowledge-domain scheme (`knowledge-domains.ttl`, the `ccts-kd:` namespace)                                                                                                                                                                                                                                                                       |
| `indicators/`             | Approved indicator register (2 concepts, each linked to its activity type)                                                                                                                                                                                                                                                                                                                                                                                                               |
| `methodologies/`          | Approved methodology register (2, each linked to its indicator and activity type), applicability conditions (SHACL), variable registries                                                                                                                                                                                                                                                                                                                                                 |
| `reputationRequirements/` | KSR ruleset: the requirement every review action carries, and the events and adjustment rules kept as later-phase design                                                                                                                                                                                                                                                                                                                                                                 |
| `actions/`                | The information actions (`iiplat:ProvideValue`, `iiplat:ReviewValue`): one per corpus member and one per reviewed property — the link from a core property to its review, the carrier of the reputation requirements, and what a workflow step requires and a bounty task performs                                                                                                                                                                                                       |
| `informationCorpora/`     | The information corpora (`iiplat:InformationCorpus`), one per workflow step and activity type, with everything that constrains them: the authored value shape per member (`property-value-shapes.ttl`), the authored cross-member constraints (`corpus-constraints.ttl`) and the generated corpus shapes (`corpus-shapes.ttl` — wrappers, completeness shapes, review completion tests). The backbone of the workflows                                                                   |
| `instruments/`            | The instrument register: one question per corpus member (the review predicates aside), each an `aiao:Instrument` and `schema:Question` with `schema:name`, `schema:text` and `iiplat:measurand`. Authored — the question text is the standards body's own — and held to the corpora by `tests/test_instruments.py`                                                                                                                                                                       |
| `workflows/`              | The four workflows: the shared applicability tests (`applicability-tests.ttl`), the authored completion tests of the steps that produce no corpus (`completion-tests.ttl`, the impact-creation steps) and one directory per workflow — registration, implementation, tree planting monitoring and verification and clean-up monitoring and verification (each run for an impact in its indicator) — holding its `iiplat:Workflow` definition (ii-backend TS-0003, one step per corpus, each review step with its own reputation rule) and the bounty templates of its review steps (one task per review action) |
| `ui/`                     | The UI projection, generated by `tooling/generate_ui.py`: one shape2form bundle per information corpus (`<corpus>-ui-shapes.ttl`, `<corpus>.overlay.json`, `<corpus>-annotations.ttl`) and one workflow YAML per process graph (`workflows/*.yaml`: steps → corpus → forms → actions); authored beside them, the serve-options registry (`option-sources.ttl`, with the cascade's sibling bindings), the build scripts and the live-cascade demo recipe                                  |
| `releases/`               | Release manifests (`0.2.0`, `0.3.0`, `0.4.0`): every artifact with its role and load order; only the current release's manifest describes the working tree, the earlier ones are frozen snapshots (`releases/README.md`)                                                                                                                                                                                                                                                                 |
| `catalog/`                | DCAT catalog entry for the whole standard                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `tooling/`                | Generators: the corpus shapes (`generate_shapes.py`), the UI projection (`generate_ui.py`) — `--check` is the drift gate of both — and the workflow publication payloads (`emit_workflow_payload.py` — the standard's repository carries no platform UUIDs, II assigns them at the first draft save)                                                                                                                                                                                     |
| `tests/`                  | Conformance test suite                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `check-standard.sh`       | Single verification entry point                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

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
the shape2form lint/emit/build pipeline for every UI bundle (one per corpus).

## Conventions shared with ii-namespace

CCTS is written to the conventions of the platform vocabulary it extends (ii-namespace `ns/vocab/README.md`, 2026-12-06): OWL + RDFS rather than OWL 2 DL; every class an `owl:Class`, every property an `owl:ObjectProperty` or `owl:DatatypeProperty` with XSD datatypes; `rdfs:label "…"@en` on every term; `rdfs:domain`/`rdfs:range` where a side is exactly one named class or datatype, `schema:domainIncludes`/`schema:rangeIncludes` where it is a union or open; and on every artefact's `owl:Ontology` header `owl:versionInfo` (the release, `0.4.0`) and `dcterms:license`.

## License

Apache-2.0 ([`LICENSE`](LICENSE)), as the platform vocabulary and the Bhash Core Ontology are licensed (Nova Institute NPC) — decided 2026-11-15, file added 2026-12-06. Every artefact declares it with `dcterms:license <https://www.apache.org/licenses/LICENSE-2.0>`, the IRI ii-backend's bootstrap catalog uses.

## Provenance of the design

The component list reconciles three sources: the Independent Impact Protocol
(`05-a-Standards.md`, prose requirements), ii-backend's standard onboarding
pipeline and workflow tech specs (ts-0009, ts-0003, machine-readable
requirements), and NIAS as the worked example of current practice. See
`docs/minimum-viable-test-standard-spec.md`.
