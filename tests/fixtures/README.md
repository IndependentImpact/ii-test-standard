# Test fixtures

This directory holds no fixtures at present. The JSON-LD ledger-view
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
