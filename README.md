# Community Contribution Test Standard (CCTS)

A structurally complete, deliberately minimal impact-accounting standard for the
Independent Impact platform. **CCTS is a development and demonstration fixture,
not a real standard.** No claim issued under it has any meaning outside testing.

Its purpose is to answer, in runnable form, the question *"what is a standard,
concretely, in the Independent Impact ecosystem?"* — every component type a
standard must supply is present here in its simplest possible instantiation, so
the platform's full functionality (onboarding, forms, workflows, validation,
verification, reputation gating, packaging and ledger bootstrap) can be
exercised and demonstrated without waiting for a real standard such as the
[Nova Institute Impact Accounting Standard (NIAS)](https://github.com/IndependentImpact/NovaImpactAccountingStandard)
to be finalised.

## Domain

One activity type: **tree planting**. One indicator: **trees surviving twelve
months after planting**. One methodology: **direct count with geotagged photo
evidence**. Two knowledge domains: tree planting practice, and field
verification.

## Layout

| Path | Component |
|---|---|
| `docs/` | Ecosystem status, the minimum-viable-standard specification, and the platform assumptions register |
| `ontology/` | The CCTS OWL extension — only the predicates unique to tree planting |
| `glossary/` | SKOS concept scheme for the standard's terms |
| `indicators/` | Approved indicator register (1 concept) |
| `methodologies/` | Approved methodology register, applicability conditions (SHACL), variable registry |
| `knowledgeDomains/` | Knowledge-domain concept scheme (2 concepts) |
| `reputationRequirements/` | KSR ruleset: required / gained / lost reputation per action per domain |
| `vvr/` | Validation and verification requirements: review mandates, outcomes, seat policy |
| `dataRequirements/` | Canonical SHACL data requirements, artifact identity contract, platform binding profile, UI projection (shape2form), workflows, process graphs, Fluree bootstrap, release package |
| `catalog/` | DCAT catalog entry for the whole standard |
| `questionRegister/` | **Generated** — derived question register (one `aiao:Instrument` per property shape). Do not hand-edit. |
| `tooling/` | Generators (question register) |
| `tests/` | Conformance test suite |
| `check-standard.sh` | Single verification entry point |

## Verification

```sh
./check-standard.sh
```

runs: Turtle validation (`riot --validate`) over every RDF file, the Python
test suite, question-register regeneration drift check, and the shape2form
lint/emit/build pipeline for both UI bundles.

## Provenance of the design

The component list reconciles three sources: the Independent Impact Protocol
(`05-a-Standards.md`, prose requirements), ii-backend's standard onboarding
pipeline and workflow tech specs (ts-0009, ts-0003, machine-readable
requirements), and NIAS as the worked example of current practice. See
`docs/minimum-viable-test-standard-spec.md`.
