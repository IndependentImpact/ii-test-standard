"""Positive JSON-LD fixtures for the complete CCTS workflow.

The process graphs contain illustrative Fluree source that delegates platform
state access to helpers. This test evaluates those helper contracts against
explicit ``fixture:`` triples, in addition to validating the domain data and
artifact identities with SHACL.
"""

import json
import unittest
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = REPO_ROOT / "tests" / "fixtures"

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_CS = Namespace("https://independentimpact.org/standards/ccts/concepts/")
CCTS_WF = Namespace("https://independentimpact.org/standards/ccts/workflows/")
FIXTURE = Namespace("https://independentimpact.org/standards/ccts/test-fixture/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
SH = Namespace("http://www.w3.org/ns/shacl#")

FIXTURE_FILES = (
    FIXTURES / "valid-tree-workflow.jsonld",
    FIXTURES / "valid-clean-up-workflow.jsonld",
)

BACKGROUND_FILES = (
    REPO_ROOT / "ontology" / "ccts-ontology.ttl",
    REPO_ROOT / "glossary" / "ccts-glossary.ttl",
    REPO_ROOT / "indicators" / "indicators.ttl",
    REPO_ROOT / "methodologies" / "methodologies.ttl",
    REPO_ROOT / "knowledgeDomains" / "knowledge-domains.ttl",
    REPO_ROOT / "reputationRequirements" / "ksr-rules.ttl",
    REPO_ROOT / "vvr" / "review-requirements.ttl",
)

DOMAIN_SHAPE_FILES = (
    REPO_ROOT / "dataRequirements" / "contribution-design-shapes.ttl",
    REPO_ROOT / "dataRequirements" / "monitoring-report-shapes.ttl",
    REPO_ROOT / "methodologies" / "applicability-shapes.ttl",
)

IDENTITY_SHAPE_FILES = (
    REPO_ROOT / "dataRequirements" / "artifact-identity-contract-shapes.ttl",
    REPO_ROOT
    / "dataRequirements"
    / "bindings"
    / "independent-impact"
    / "artifact-anchoring-shapes.ttl",
)

EXPECTED_TRUE_CHECKS = {
    CCTS_WF["check-activity-initialised"],
    CCTS_WF["check-reviewer-domains-match-methodology"],
    CCTS_WF["check-latest-validation-review-approved"],
    CCTS_WF["check-activity-registered"],
    CCTS_WF["check-latest-verification-review-approved"],
    CCTS_WF["check-impact-claim-issued"],
}


def graph_of(paths):
    graph = Graph()
    for path in paths:
        graph.parse(path)
    return graph


def fixture_graph(path):
    return graph_of(BACKGROUND_FILES + (path,))


class JsonLdWorkflowFixtureTest(unittest.TestCase):
    def test_contexts_only_declare_prefixes_and_graph_keys_use_compact_iris(self):
        def assert_compact_iri_keys(value):
            if isinstance(value, list):
                for item in value:
                    assert_compact_iri_keys(item)
            elif isinstance(value, dict):
                for key, item in value.items():
                    if not key.startswith("@"):
                        self.assertIn(":", key, f"unprefixed JSON-LD predicate: {key}")
                    assert_compact_iri_keys(item)

        for path in FIXTURE_FILES:
            with self.subTest(fixture=path.name):
                document = json.loads(path.read_text(encoding="utf-8"))
                context = document["@context"]
                self.assertEqual(context.get("@version"), 1.1)
                self.assertTrue(
                    all(
                        key == "@version" or isinstance(value, str)
                        for key, value in context.items()
                    ),
                    "fixture contexts must contain prefix declarations only",
                )
                assert_compact_iri_keys(document["@graph"])

    def test_domain_data_conforms_to_all_canonical_shapes(self):
        shapes = graph_of(DOMAIN_SHAPE_FILES)
        for path in FIXTURE_FILES:
            with self.subTest(fixture=path.name):
                conforms, _, report = validate(
                    fixture_graph(path), shacl_graph=shapes
                )
                self.assertTrue(conforms, str(report))

    def test_all_artifacts_conform_to_identity_and_anchoring_shapes(self):
        for path in FIXTURE_FILES:
            with self.subTest(fixture=path.name):
                data = fixture_graph(path)
                shapes = graph_of(IDENTITY_SHAPE_FILES)
                submitted = set(data.subjects(RDF.type, FIXTURE.SubmittedArtifact))
                reviewed = set(data.subjects(RDF.type, FIXTURE.ReviewedArtifact))
                self.assertTrue(submitted)
                self.assertTrue(reviewed)

                for node in submitted | reviewed:
                    shapes.add((CCTS.SubmittedArtifactIdentityShape, SH.targetNode, node))
                for node in reviewed:
                    shapes.add((CCTS.ReviewedArtifactIdentityShape, SH.targetNode, node))

                conforms, _, report = validate(data, shacl_graph=shapes)
                self.assertTrue(conforms, str(report))

    def test_fixture_state_makes_every_smart_function_check_true(self):
        for path in FIXTURE_FILES:
            with self.subTest(fixture=path.name):
                graph = fixture_graph(path)
                scenarios = list(graph.subjects(RDF.type, FIXTURE.WorkflowScenario))
                self.assertEqual(len(scenarios), 1)
                scenario = scenarios[0]
                activity = graph.value(scenario, FIXTURE.activity)
                reviewer = graph.value(scenario, FIXTURE.reviewer)

                self.assertIsNotNone(activity)
                self.assertTrue(any(graph.triples((activity, None, None))))
                self.assertEqual(
                    set(graph.objects(scenario, FIXTURE.expectsTrue)),
                    EXPECTED_TRUE_CHECKS,
                )

                self._assert_reviewer_qualified(
                    graph, reviewer, activity, "validation-review"
                )
                self._assert_reviewer_qualified(
                    graph, reviewer, activity, "verification-review"
                )
                self._assert_latest_review_approved(
                    graph, scenario, activity, CCTS_CS.validation,
                    FIXTURE.validationReviews,
                )
                self._assert_latest_review_approved(
                    graph, scenario, activity, CCTS_CS.verification,
                    FIXTURE.verificationReviews,
                )
                self.assertEqual(
                    graph.value(activity, FIXTURE.entityStatus),
                    Literal("REGISTERED"),
                )
                self._assert_claim_issued(graph, scenario, activity)

    def _assert_reviewer_qualified(self, graph, reviewer, activity, action):
        methodology = graph.value(activity, CCTS.appliesMethodology)
        domains = set(graph.objects(methodology, CCTS.requiresKnowledgeDomain))
        self.assertTrue(domains)

        for domain in domains:
            score_nodes = set(graph.subjects(FIXTURE.reviewer, reviewer)) & set(
                graph.subjects(FIXTURE.knowledgeDomain, domain)
            )
            self.assertEqual(
                len(score_nodes), 1,
                f"expected one KSR score for {reviewer} in {domain}",
            )
            score = int(graph.value(next(iter(score_nodes)), FIXTURE.score))

            action_rules = set(graph.subjects(CCTS.forAction, Literal(action)))
            domain_rules = set(graph.subjects(CCTS.inKnowledgeDomain, domain))
            rules = action_rules & domain_rules
            self.assertEqual(
                len(rules), 1,
                f"expected one ksr-required rule for {action} in {domain}",
            )
            required = int(graph.value(next(iter(rules)), CCTS.ksrRequired))
            self.assertGreaterEqual(score, required)

    def _assert_latest_review_approved(
        self, graph, scenario, activity, mandate, scenario_property
    ):
        reviews = list(graph.objects(scenario, scenario_property))
        self.assertGreaterEqual(len(reviews), 2)
        matching = [
            review
            for review in reviews
            if graph.value(review, FIXTURE.reviewMandate) == mandate
            and graph.value(review, IIPLAT.workflowSubject) == activity
        ]
        self.assertEqual(len(matching), len(reviews))
        latest = max(
            matching,
            key=lambda review: int(graph.value(review, FIXTURE.reviewSequence)),
        )
        self.assertEqual(graph.value(latest, CCTS.reviewOutcome), CCTS_CS["review-approved"])

        earlier = set(matching) - {latest}
        self.assertIn(
            CCTS_CS["review-rejected"],
            {graph.value(review, CCTS.reviewOutcome) for review in earlier},
        )

    def _assert_claim_issued(self, graph, scenario, activity):
        monitoring = graph.value(scenario, FIXTURE.monitoringReportArtifact)
        monitoring_cid = graph.value(monitoring, CCTS.artifactContentCid)
        claims = set(graph.subjects(FIXTURE.forActivity, activity)) & set(
            graph.subjects(FIXTURE.forMonitoringReportCid, monitoring_cid)
        )
        self.assertEqual(claims, {graph.value(scenario, FIXTURE.impactClaim)})


if __name__ == "__main__":
    unittest.main()
