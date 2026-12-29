# Test fixtures

## `platform-shapes.ttl` — the platform's SHACL shapes, a snapshot

A copy of ii-backend's `assets/storage-service/shacl-shapes/platform-shapes.ttl`
(the `iishape:` namespace) as of that repository's commit `c664464`
(2026-12-27, the revision of what supports a claim — `iishape:Claim` no
longer requiring a support at publication, `iishape:ClaimSupported`,
`iishape:ProvideResource` — as committed), taken 2026-12-27; before it,
commit `9f62e78` of 2026-12-21. It is a fixture, not an
artefact of the standard: `tests/test_corpus_shapes.py` loads it so that the
shapes CCTS reaches through `sh:node` — `iishape:ImpactComplete`, on which the
tree planting monitoring corpus's completeness shape builds, `iishape:Period`
and `iishape:IndicatorValueDelta`, on which its members' value shapes build,
and `iishape:ClaimSupported`, on which its claim wrappers build — resolve under pySHACL as they do on the platform, where
the ledger holds them. Refresh it when the platform's shapes change in a way
that bears on CCTS; nothing here is edited by hand.

## Retired fixtures

The directory held no other fixtures at the time of writing. The JSON-LD ledger-view
fixtures of the document-review model (`valid-tree-workflow.jsonld`,
`valid-clean-up-workflow.jsonld`: one activity that had completed both
workflows, with its anchored contribution-design and monitoring-report
artifacts, review mandates, bounties and `ccts:ValidationReview` /
`ccts:VerificationReview` deliverables) were retired with that model in
release 0.3.0, together with `tests/test_jsonld_workflow_fixtures.py`, which
evaluated every workflow test against them. Nothing in them survives the
information-corpus remodel: a review is now an `iiplat:Review` of one
reified statement, delivered on one bounty task, and the corpora, not
documents, are what the steps produce.

What replaces them, for now, is built in memory: `tests/test_corpus_shapes.py`
assembles the ledger's view of an activity statement by statement — the
owner's statements with their source messages' consensus timestamps, the
reviewers' reviews with their submission records — and runs the corpus
completeness shapes and the review steps' completion tests against it, the
re-review sequence and the tie case included. `tests/ledger.py` reads the
registers as the ledger holds them, under the official IRIs.

A rewritten end-to-end fixture — one activity through all three workflows as
the platform would hold it on a run's branch, bounties and termination
records included — is a known follow-up (the PR description of the remodel
lists it). When it exists, keep its harness scaffolding (the scenario, the
KSR scores) in a `fixture:` namespace of its own, never in CCTS vocabulary,
so that it is not loaded as part of the standard.
