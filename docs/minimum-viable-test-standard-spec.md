# What a standard concretely is — and the minimum viable test standard

> **Note (2026-12-04, CCTS 0.4.0):** review is now modelled with information actions (`actions/actions.ttl`; ii-backend TS-0003 "Information actions"): a review is an `iiplat:Review` of a statement under a review predicate, motivated by a free-text finding, and a bounty task (in the case of a review bounty) is one review-value action for one reviewed statement. References below to boolean review judgements, review mandates and outcomes, `iiplat:subjectClass` (now `iiplat:forSubjectClass`) and the `submit-*` KSR actions predate it.
>
> **Note (2026-11-30, CCTS 0.3.0):** this specification predates the information-corpus remodel. Where it describes a derived question register generated from UI shapes (section C), a document-based review deliverable, the artifact identity contract or the targeted contribution-design and monitoring-report shapes, the current practice is the one described in the README ("How the standard is built"): information corpora (`informationCorpora/`), an authored question register, authored value shapes with generated wrappers and completeness shapes, and review corpora answered as motivated statements. The earlier design is kept here for the record and for the parts not yet remodelled (the UI layer).

## A. Three definitions, reconciled

Three sources define what a "standard" is in the Independent Impact ecosystem,
at three levels of abstraction:

**The Protocol** (`05-a-Standards.md`) defines it normatively, in prose. An
impact (accounting) standard must supply: a set of principles; a glossary or
formally defined concept scheme including the activity types covered; measures
("typically structured questions to be answered") guiding activity owners
toward adherence; measures guiding reviewers evaluating adherence; required KSR
levels for designers, implementers and evaluators, defined by reference to a
standard of expertise; and measures for evaluating the acceptability of
indicators, methodologies and instruments where relevant.

**ii-backend ts-0009** (standard onboarding pipeline) defines it operationally,
as the bundle a standards body must deliver to the platform: an initialisation
record (title + standard type on a dedicated HCS topic); an OWL extension of
AIAO/DC Terms/Schema.org covering the standard's own activity, project, agent
and expertise properties; a SKOS concept scheme over reused and newly minted
terms; SHACL constraints; a question register; document templates; a process
graph (`iiplat:Workflow` steps, each applicable to a subject by its
applicability tests, gated by readiness tests and decided by completion
tests, every test a SHACL node shape or a SPARQL ASK query per ts-0003;
Fluree smart functions, which ts-0003 once named, have no mechanism in Fluree
4.x); and a KSR ruleset with its `ksrManager` contract.

**NIAS** shows what current practice adds beyond both: an artifact identity
contract split into a neutral core and per-platform binding profiles
(ADR-0001), a UI projection layer for shape2form, a release manifest, a Fluree
bootstrap order, and a conformance test suite.

### The design principle

> **A standard's ontology is exactly the set of unique predicates of the agents
> and activities that the standard cares about.** The data requirements (SHACL)
> combine those predicates with terms that already exist at platform level
> (`aiao:`, `impactont:`, `claimont:`, `iiplat:`, Dublin Core) to define the
> information corpora the standard demands; the forms a user completes are
> derived projections of those shapes.

The operational test (NIAS issue #163): _"would every standard need to mint
this?"_ If yes, the term belongs to the platform, not the standard — it goes in
`platform-assumptions.md` and an ii-namespace issue, never silently into the
standard's namespace.

## B. The mandatory components

Nine core components plus the demo-critical projection layer. Each row names
the CCTS file that instantiates it.

| #   | Component                                  | What it must contain                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | CCTS instantiation                                                                                                                                                                                                                                                                                                                          |
| --- | ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Identity**                               | Title, standard type (impact / impact-accounting / expertise), version, namespace + preferred prefix                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | `catalog/catalog-entry.ttl`; namespace `https://independentimpact.org/standards/ccts/`, prefix `ccts:`                                                                                                                                                                                                                                      |
| 2   | **Ontology**                               | Only the unique predicates of the standard's agents and activities plus the choice-wiring properties (`activityType`, `targetsIndicator`, `forActivityType`, `correspondsToActivityType`); everything else reused                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | `ontology/ccts-ontology.ttl` (abstract activity class + 2 concrete types, shared `Site` + 2 subtypes)                                                                                                                                                                                                                                       |
| 3   | **Concept schemes + registers**            | Glossary incl. activity types; approved indicators; approved methodologies (linked to indicators, activity types and knowledge domains); knowledge domains                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | `glossary/ccts-glossary.ttl` (4 schemes), `indicators/indicators.ttl` (2), `methodologies/methodologies.ttl` (2), `glossary/knowledge-domains.ttl` (3)                                                                                                                                                                                      |
| 4   | **Methodology substance**                  | Applicability conditions (semantic as SHACL + quantitative), variable registry (ontology IRI, role, QUDT unit per variable), monitoring requirement, validation-vs-verification split — the GHG_methodologies form                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | `methodologies/applicability-shapes.ttl` (per methodology), `methodologies/variable-registry.ttl`                                                                                                                                                                                                                                           |
| 5   | **Data requirements**                      | A common design shape carrying the consistency conditionals; per-type detail and monitoring shapes branched by targetClass; cross-property and cross-node constraints (what proves the workflow engine is more than a field-presence checker); a platform-neutral artifact identity contract; an additive platform binding profile                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | `dataRequirements/contribution-design-shapes.ttl` (3 SPARQL conditionals), `monitoring-report-shapes.ttl` (`sh:lessThan(OrEquals)`, 12-month + cross-node SPARQL), `artifact-identity-contract-shapes.ttl`, `bindings/independent-impact/artifact-anchoring-shapes.ttl`                                                                     |
| 6   | **Question register**                      | One `aiao:Instrument` / `schema:Question` per corpus member, **authored** (`schema:name`, `schema:text`, `skos:note`, `iiplat:measurand` → the property); the UI is derived from it, not the other way round — see §C                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | `questionRegister/` (generated by `tooling/generate_question_register.py`)                                                                                                                                                                                                                                                                  |
| 7   | **Workflows**                              | `iiplat:Workflow` definitions (ii-backend ts-0003): the target (the standard; `iiplat:workflowTarget`), the subject class, an ordered step list and the credential type issued on completion, each prescribed by the standard on the standard's own node (`iiplat:prescribesWorkflow`); every step with readiness tests and at least one completion test, the tests in **both kinds** — target-less SHACL node shapes reaching the data requirements through `sh:node`, and SPARQL ASK queries for what a shape cannot express ("the latest registered review is APPROVED") — named under all three predicates: `iiplat:applicabilityTest` on the workflows (governed by CCTS) and on steps (one per methodology, bounty-anchored — each carrying under `iiplat:bountyTemplate` the `iibount:BountyTemplate` its runs' review bounties are instantiated from), `iiplat:readinessTest` and `iiplat:completionTest` on every step; a test carries no class for its role, the predicate says it | `workflows/registration/registration-process.ttl`, `monitoring-verification-process.ttl`; the review steps' bounty templates in `workflows/*/*-bounty-templates.jsonld`; the tests in `workflows/applicability-tests.ttl`; shape2form step sequences in `ui/workflows/*.yaml`; publication payloads from `tooling/emit_workflow_payload.py` |
| 8   | **KSR ruleset**                            | Per action (answering, reviewing): KSR required, gained on acceptance, lost on rejection, per knowledge domain; domain bounds                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | `reputationRequirements/ksr-rules.ttl` (review-seat rules per candidate domain)                                                                                                                                                                                                                                                             |
| 9   | **Validation & verification requirements** | Review mandate vocabulary (VALIDATION / VERIFICATION), outcome enumeration (APPROVED / REJECTED — workflow completion checks string-match these), seat policy. In CCTS **every review seat is open to any KSR-qualified reviewer**; no seats are reserved for the standards body; the required domains are **derived from the applied methodology**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | `vvr/review-requirements.ttl` (`knowledgeDomainsFromAppliedMethodology`)                                                                                                                                                                                                                                                                    |
| 10  | **UI projection** (demo-critical)          | **Generated** (`tooling/generate_ui.py`) from the corpora, the instruments, the actions and the value shapes: one bundle per corpus — pure-structure UI SHACL inside shape2form's parsed subset, overlay JSON with a label and help text for **every** field, annotation siblings — and one workflow YAML per process graph; register-backed pickers via `optionSource` + `constraints` from the serve-options registry; build scripts                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | `ui/*` (12 bundles, one per corpus), `ui/workflows/*.yaml`, `ui/option-sources.ttl`, `tooling/generate_ui.py` |
| 11  | **Packaging**                              | DCAT+VANN catalog entry with at least one `dcat:distribution` (entries without one are unloadable); release manifest; deterministic Fluree bootstrap order                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | `catalog/catalog-entry.ttl`, `releases/0.2.0/release-manifest.jsonld`, `docs/bootstrap-order.md`                                                                                                                                                                                                                                            |
| 12  | **Conformance suite**                      | Parseability, no duplicate IRIs, binding-profile both-halves test, workflow↔shape backing, question-register drift, conditional-logic fixture matrix, cascade wiring                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | `tests/`, `check-standard.sh`                                                                                                                                                                                                                                                                                                               |

Explicitly **out of scope for CCTS v0.2** (not needed to exercise platform
functionality): LaTeX/Typst document rendering, a Flutter shell app,
deprecation/legacy maps, VVS coverage-proof machinery, prose chapters beyond
the README.

## B2. Choice and conditional logic

A standard with one of everything never exercises the platform's choice
machinery. CCTS covers two activity types precisely so the three conditional
mechanisms are testable:

1. **Register cascades (UI level).** The contribution design form's indicator
   picker is constrained by the chosen activity type
   (`ccts:forActivityType` on the indicator register) and the methodology
   picker by the chosen indicator (`meth:forIndicator` on the methodology
   register). Wiring: `optionSource` + `constraints` in
   the design forms' overlays (`ui/tree-planting-design.overlay.json`,
   `ui/clean-up-design.overlay.json`, generated), the queries and the
   sibling bindings in `ui/option-sources.ttl`, served live by
   `shape2form serve-options` (see `serve-options-demo.md`). Verified offline
   by `tests/test_cascade_wiring.py`.
2. **Class branching (data-requirement level).** The per-type detail and
   monitoring shapes target the concrete activity classes, so on the write
   path only the right one fires — no conditional syntax needed, the class
   hierarchy is the condition. A workflow test carries no target (ts-0003),
   so at workflow level the same branch is an `sh:xone` of two
   class-conditioned alternatives in `workflows/applicability-tests.ttl`:
   exactly one matches the activity's class. Verified by the no-cross-firing
   test in `tests/test_conditional_logic.py` and the fixture evaluation in
   `tests/test_jsonld_workflow_fixtures.py`.
3. **Consistency conditionals and data-dependent eligibility (canonical +
   workflow level).** Three SPARQL constraints on the common design shape
   enforce methodology ↔ indicator, methodology ↔ activity type, and class ↔
   activity type agreement; a cross-node SPARQL constraint bounds the area
   cleaned by the identified waste area; and the reviewer's required KSR
   domains follow the applied methodology — on the platform a review seat's
   requirements are those of the step's bounty template, fixed per step, so
   each review is a pair of bounty-anchored steps, one per methodology, each
   applicable only to an activity applying its methodology (an
   `iiplat:applicabilityTest`, a SPARQL ASK on `iiplat:appliesMethodology` naming the methodology's official IRI —
   distinct from the step's readiness) and carrying the template whose
   reputation requirements are that methodology's domains
   (`workflows/*/*-bounty-templates.jsonld`). Verified by the fixture matrix (2 valid, 4 invalid) in
   `tests/test_conditional_logic.py`, the seat-holder KSR check in
   `tests/test_jsonld_workflow_fixtures.py` and the template checks in
   `tests/test_bounty_templates.py`.

The UI cascade makes inconsistent choices hard; the canonical conditionals
make them invalid; the workflows make them unreviewable. Each layer is
independently testable and the three agree by construction, because all read
the same register links.

## C. The question register and the derived UI

ts-0009 Phase 2A prescribes hand-authored questions: each an `aiao:Instrument`
with a phrasing, a subject mapped to an ontology property, and a paired
answer-level SHACL constraint, published bare on HCS so third parties can
evaluate question validity independently.

CCTS 0.2.0 went the other way and **derived** the register from the UI bundles
(one instrument per property shape, phrased from the overlay's label/help),
on the argument that hand-authored questions are a second source of truth
that drifts from the shapes. The 0.3.0 remodel (2026-11-29/30) reversed the
direction, and 0.4.0 keeps it: the register (`instruments/instruments.ttl`)
is **authored** — the question text is the standards body's own, one
`aiao:Instrument` / `schema:Question` per corpus member with `schema:name`,
`schema:text`, `skos:note` and `iiplat:measurand` → the property, and nothing
else (not the answer's shape, which is the property's value shape; not the
corpus, which is said by the corpus) — and the **UI is derived from it**:
`tooling/generate_ui.py` projects the corpora, the instruments, the actions
and the value shapes onto shape2form bundles, the labels and help being the
questions' name, text and note, the constraints the value shapes'. Drift is
caught the other way round: `tests/test_instruments.py` holds the register to
the corpora (one question per member), `tests/test_ui_projection.py` holds the
bundles to the generator (`--check`) and to the value shapes.

What survives of the 0.2.0 argument is the design principle of §A: the forms
are a projection of the data requirements. What changed is which artefact is
authored. The register is the one a standards body writes in its own words
and publishes on its own; the UI bundles are a demonstration that the
standard's requirements project onto forms, and the platform's UI
(ii-web-ui) reads the corpora, the instruments and the actions directly rather
than the bundles. ts-0009 Phase 2A therefore stands as written.

## D. Constraints a test standard must respect from day one

1. **UI bundles stay inside shape2form's parsed subset** — no `sh:class`,
   `sh:nodeKind`, `sh:or`, `sh:hasValue`, `sh:qualified*`, `sh:sparql`. Those
   belong in the canonical shapes, which remain the validation authority.
2. **Every UI property shape carries a label and help text** (via overlay →
   generated annotations). NIAS #156 is the cautionary tale.
3. **Never redefine platform or upper-ontology terms** (`aiao:`, `impactont:`,
   `claimont:`, `iiplat:`, dcterms, SKOS). Reference config schemes by concept
   IRI.
4. **Don't hard-code unsettled platform URIs.** The `indimp:` vs `iiplat:`
   continuity question is open; CCTS references `iiplat:` terms only where
   develop's `vocab.ttl` declares them, and records the risk.
5. **Declare platform assumptions, never mint them silently.** Every term CCTS
   needs that no shipped platform TTL defines is listed in
   `platform-assumptions.md` with a pointer to the ii-namespace issue where its
   platform-side definition is proposed.

## E. Follow-up roadmap

1. Load CCTS into a local Fluree per `docs/bootstrap-order.md`;
   wire shape2form's `serve-options` at the methodology/knowledge-domain
   registers (the shape2form `examples/ccts-demo` pattern applies unchanged).
2. Use CCTS as the fixture for ii-backend P1 (semantic-artifact catalog
   bootstrap) and P2/P3 (workflow engine slice: the SHACL tests and the
   SPARQL ASK tests, evaluated by the Workflow Handler).
3. Register CCTS in the ii-namespace catalog once the catalog-ownership
   decision lands (a test standard is the ideal first externally-published
   `dcterms:publisher` entry).
4. Revisit ts-0009 Phase 2A (question register) and Phase 1–2 SHACL ownership
   (ii-backend#91) with CCTS as the concrete counter-example.
