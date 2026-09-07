# JSON-LD workflow fixtures

`valid-tree-workflow.jsonld` and `valid-clean-up-workflow.jsonld` are positive,
standalone JSON-LD test-data graphs. Each graph contains:

- one activity with contribution-design, detail and monitoring values;
- its site and the applicable register choices;
- anchored contribution-design and monitoring-report artifacts;
- a reviewer with sufficient KSR in every domain required by the methodology;
- an earlier rejected and a later approved review for each mandate, so the
  `latest-review` criterion is exercised rather than mere review existence;
- `REGISTERED` activity state; and
- an impact claim linked to the activity and exact monitoring-report CID.

The `fixture:` namespace represents test-harness state returned by platform
helpers such as `get-entity-status`, `ksr-score`, `latest-review`, and
`get-claim-for`. It is deliberately not CCTS ontology vocabulary and must not
be loaded as part of the standard corpus. The embedded Fluree function source
is illustrative and is not deployable by this repository, so
`tests/test_jsonld_workflow_fixtures.py` evaluates the same helper contract
against these explicit fixture-state triples.

The JSON-LD graphs are validated against all canonical and applicability
SHACL shapes plus the neutral artifact identity contract and Independent
Impact anchoring profile.
