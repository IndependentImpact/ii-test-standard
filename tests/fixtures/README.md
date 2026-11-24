# JSON-LD workflow fixtures

`valid-tree-workflow.jsonld` and `valid-clean-up-workflow.jsonld` are positive,
standalone JSON-LD test-data graphs: the ledger's view, as the Independent
Impact platform would hold it on a run's branch rebased onto `main`, of one
activity that has completed both CCTS workflows. Each graph contains:

- one activity, governed by CCTS (`aiao:isGovernedBy` the standard's official
  IRI, whose node names the standard's namespaces under `iiplat:hasNamespace`), targeting an
  indicator and applying a methodology (`iiplat:appliesMethodology`) by their
  official IRIs, with contribution-design, detail and monitoring values. The
  official IRIs are `catalog/official-iris.ttl`'s — placeholders until CCTS is
  published — and the harness reads the registers as the ledger holds them,
  under those IRIs (`tests/ledger.py`);
- its site and the applicable register choices;
- anchored contribution-design and monitoring-report artifacts;
- the review bounties instantiated for the activity from the review steps'
  templates — `iibount:Bounty` nodes naming the activity as
  `iiplat:workflowSubject` and the step as `iibount:forWorkflowStep`, each with
  one task whose `iibount:requiredDeliverableType` is the mandate's review
  class and one seat held by the reviewer;
- a reviewer, holding every seat, with sufficient KSR in every domain the
  applied methodology requires;
- the review deliverables: for each mandate an earlier rejected and a later
  approved review, each `iibount:isDeliverableFor` its task and carrying the
  `iibount:submissionRecord` II asserts once the bounty contract holds the
  submission — an `hgo:TransactionRecord` whose `hgo:hasConsensusTimestamp`
  orders the reviews. The validation reviews are two submissions to one
  bounty's task (the seat holder resubmitted); the verification reviews
  belong to two bounties (the step was repeated with a fresh bounty), so
  "the latest review of the mandate" is exercised across bounties rather
  than as mere review existence;
- the scenario's expectations: which tests must answer true for the
  activity and which must answer false (the applicability test of the other
  methodology's review steps).

The `fixture:` namespace is test-harness scaffolding — the scenario, the KSR
scores, the artifact marker classes — and is deliberately not CCTS ontology
vocabulary; it must not be loaded as part of the standard corpus.

`tests/test_jsonld_workflow_fixtures.py` evaluates every workflow test the
way the Workflow Handler does (ii-backend TS-0003 "Workflow Tests"): a SHACL
test by validating the activity as the sole focus node (the harness injects
`sh:targetNode`, since a workflow test carries no target of its own), a SPARQL
test by substituting the activity's IRI for `$this` and asking. It then checks
that both workflows apply to the activity, that exactly the applied
methodology's review steps apply, that every applicable step is ready and
complete, that the approving review is the latest
registered one of its mandate, that each seat holder meets the KSR rules of
the methodology's domains, and that every artifact conforms to the neutral
identity contract and the Independent Impact anchoring profile.

What the ledger does not hold: the certificates. II issues the credential a
workflow names (`iiplat:issuesCredentialType`) on the run's completion, and
how it appears in the ledger is unspecified (docs/platform-assumptions.md
entry 16), so no fixture carries one.
