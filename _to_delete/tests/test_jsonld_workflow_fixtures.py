"""Positive JSON-LD fixtures for the complete CCTS workflows, evaluated the
way the platform evaluates them (ii-backend TS-0003 "Workflow Tests").

Each fixture is the ledger's view of one activity that has completed both
workflows: the activity governed by CCTS, its design, detail and monitoring
data, the review bounties instantiated for it, their seat holders, the review
deliverables (an earlier rejected and a later approved one per mandate, so
"the latest review" is exercised rather than review existence) and II's
registration records with their consensus timestamps.

Every test the scenario names — workflow test or applicability test — is run
against the fixture: a SHACL test by validating the activity as the sole focus
node (sh:targetNode injected by the harness, as the Workflow Handler applies a
target-less test to one subject); a SPARQL test by binding $this to the
activity's IRI and asking. A run is complete when every step that applies to
the activity has its completion tests passing; a step that does not apply —
its applicability tests fail — is neither offered nor required (TS-0003
"Applicability tests").
"""

import json
import unittest
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace, RDF, SKOS, URIRef
from rdflib.collection import Collection

from ledger import OFFICIAL, REGISTER, published

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = REPO_ROOT / "tests" / "fixtures"

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_CS = Namespace("https://independentimpact.org/standards/ccts/concepts/")
CCTS_RR = Namespace(
    "https://independentimpact.org/standards/ccts/reputationRequirements/")
CCTSSHP = Namespace("https://independentimpact.org/ns/shapes/standards/ccts/")
FIXTURE = Namespace(
    "https://independentimpact.org/standards/ccts/test-fixture/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
HGO = Namespace("https://hashgraphontology.xyz/core/")
SH = Namespace("http://www.w3.org/ns/shacl#")

STANDARD = URIRef("https://independentimpact.org/standards/ccts/")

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

# What the namespaces' graphs hold for a run: the standard's targeted data
# requirements (content of the ccts: namespace) and the target-less workflow
# tests that reach them through sh:node (content of cctsshp:), read together
# here as the Workflow Handler reads them, each by its IRI.
SHAPES_GRAPH_FILES = (
    REPO_ROOT / "dataRequirements" / "workflow-tests.ttl",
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

PROCESS_GRAPH_FILES = tuple(
    sorted((REPO_ROOT / "dataRequirements" / "process-graphs").glob("*.ttl"))
)

# The reputation action (a concept of the standard's scheme,
# reputationRequirements/ksr-rules.ttl) that taking a seat whose task requires
# this deliverable type performs: the action the seat's
# iiplat:ReputationRequirement nodes gate.
DELIVERABLE_ACTION = {
    CCTS.ValidationReview: CCTS_RR["submit-validation-review"],
    CCTS.VerificationReview: CCTS_RR["submit-verification-review"],
}


def graph_of(paths):
    graph = Graph()
    for path in paths:
        graph.parse(path)
    return graph


def fixture_graph(path):
    """The ledger's view: the standard's registers under their official IRIs
    (tests/ledger.py), and the fixture, which names them by those IRIs."""
    graph = published(graph_of(BACKGROUND_FILES))
    graph.parse(path)
    return graph


def bind_this(query, subject):
    """What the Workflow Handler does: substitute the subject's IRI for every
    occurrence of the variable $this before sending the query."""
    return query.replace("$this", f"<{subject}>")


class JsonLdWorkflowFixtureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shapes = graph_of(SHAPES_GRAPH_FILES)
        cls.tests = graph_of(
            (REPO_ROOT / "dataRequirements" / "workflow-tests.ttl",))
        cls.workflows = graph_of(PROCESS_GRAPH_FILES)

    # -- scenario plumbing -------------------------------------------------

    def scenario(self, graph):
        scenarios = list(graph.subjects(RDF.type, FIXTURE.WorkflowScenario))
        self.assertEqual(len(scenarios), 1)
        scenario = scenarios[0]
        activity = graph.value(scenario, FIXTURE.activity)
        self.assertIsNotNone(activity)
        self.assertTrue(any(graph.triples((activity, None, None))))
        return scenario, activity

    def run_test(self, graph, test, activity):
        """Evaluate one workflow test for one subject; returns pass/fail."""
        if (test, RDF.type, SH.NodeShape) in self.tests:
            shapes = Graph()
            shapes += self.shapes
            shapes.add((test, SH.targetNode, activity))
            conforms, _, report = validate(graph, shacl_graph=shapes)
            return conforms, str(report)
        if (test, RDF.type, IIPLAT.SparqlAskQuery) in self.tests:
            text = str(self.tests.value(test, IIPLAT.askQuery))
            return bool(graph.query(bind_this(text, activity)).askAnswer), text
        self.fail(f"{test} is neither a SHACL nor a SPARQL workflow test")

    # -- tests ---------------------------------------------------------------

    def test_contexts_only_declare_prefixes_and_graph_keys_use_compact_iris(self):
        def assert_compact_iri_keys(value):
            if isinstance(value, list):
                for item in value:
                    assert_compact_iri_keys(item)
            elif isinstance(value, dict):
                for key, item in value.items():
                    if not key.startswith("@"):
                        self.assertIn(
                            ":", key, f"unprefixed JSON-LD predicate: {key}")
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

    def test_scenario_expectations_cover_every_test_of_both_workflows(self):
        """A scenario names every test the two workflows use, each either
        expected true or expected false, so that no test goes unexercised."""
        named = (
            set(self.workflows.objects(None, IIPLAT.applicabilityTest))
            | set(self.workflows.objects(None, IIPLAT.readinessTest))
            | set(self.workflows.objects(None, IIPLAT.completionTest))
        )
        for path in FIXTURE_FILES:
            with self.subTest(fixture=path.name):
                graph = fixture_graph(path)
                scenario, _ = self.scenario(graph)
                expects_true = set(graph.objects(
                    scenario, FIXTURE.expectsTrue))
                expects_false = set(graph.objects(
                    scenario, FIXTURE.expectsFalse))
                self.assertEqual(expects_true & expects_false, set())
                self.assertEqual(expects_true | expects_false, named)

    def test_every_expected_workflow_test_answers_as_expected(self):
        for path in FIXTURE_FILES:
            graph = fixture_graph(path)
            scenario, activity = self.scenario(graph)
            for test in graph.objects(scenario, FIXTURE.expectsTrue):
                with self.subTest(fixture=path.name, test=str(test), expected=True):
                    passed, detail = self.run_test(graph, test, activity)
                    self.assertTrue(passed, detail)
            for test in graph.objects(scenario, FIXTURE.expectsFalse):
                with self.subTest(fixture=path.name, test=str(test), expected=False):
                    passed, detail = self.run_test(graph, test, activity)
                    self.assertFalse(passed, detail)

    def applies(self, graph, entity, activity):
        """Whether a workflow or step applies to the activity: every
        applicability test it names passes (none: it applies)."""
        return all(
            self.run_test(graph, test, activity)[0]
            for test in self.workflows.objects(entity, IIPLAT.applicabilityTest)
        )

    def test_both_workflows_apply_to_and_complete_for_the_fixture_activity(self):
        """Both workflows apply to the activity (governed by CCTS); exactly the
        review steps of the applied methodology apply; every applicable step
        is ready and has its completion tests passing — the condition under
        which the run's branch may be merged (TS-0003 "When Tests Are
        Evaluated") — and nothing is asked of a step that does not apply."""
        for path in FIXTURE_FILES:
            graph = fixture_graph(path)
            scenario, activity = self.scenario(graph)
            methodology = graph.value(activity, IIPLAT.appliesMethodology)
            other = {OFFICIAL[CCTS["methodologies/ccts-m001"]],
                     OFFICIAL[CCTS["methodologies/ccts-m002"]]} - {methodology}
            for workflow in self.workflows.subjects(RDF.type, IIPLAT.Workflow):
                with self.subTest(fixture=path.name, workflow=str(workflow)):
                    self.assertTrue(self.applies(
                        graph, workflow, activity), f"{workflow} does not apply")
                steps = list(
                    Collection(self.workflows, self.workflows.value(
                        workflow, IIPLAT.hasWorkflowStep))
                )
                applicable = 0
                for step in steps:
                    with self.subTest(fixture=path.name, step=str(step)):
                        title = str(self.workflows.value(
                            step, URIRef("http://purl.org/dc/terms/title")))
                        if not self.applies(graph, step, activity):
                            # The branch of the other methodology, and nothing else
                            self.assertTrue(
                                any(str(REGISTER[m]).rsplit(
                                    "/", 1)[-1].upper()[-4:] in title for m in other),
                                f"{step} ({title}) does not apply to the activity",
                            )
                            continue
                        applicable += 1
                        for test in self.workflows.objects(step, IIPLAT.readinessTest):
                            passed, detail = self.run_test(
                                graph, test, activity)
                            self.assertTrue(
                                passed, f"readiness test {test}: {detail}")
                        for test in self.workflows.objects(step, IIPLAT.completionTest):
                            passed, detail = self.run_test(
                                graph, test, activity)
                            self.assertTrue(
                                passed, f"completion test {test}: {detail}")
                self.assertEqual(
                    applicable, len(steps) - 1,
                    f"{workflow}: exactly one step, the other methodology's review, must not apply",
                )

    def test_latest_review_criterion_is_exercised(self):
        """The approving review is the latest registered one of its mandate and
        an earlier registered review of the same mandate rejected — so the
        tests pass on order, not on existence."""
        for path in FIXTURE_FILES:
            graph = fixture_graph(path)
            scenario, activity = self.scenario(graph)
            for mandate_class, scenario_property in (
                (CCTS.ValidationReview, FIXTURE.validationReviews),
                (CCTS.VerificationReview, FIXTURE.verificationReviews),
            ):
                with self.subTest(fixture=path.name, mandate=str(mandate_class)):
                    reviews = list(graph.objects(scenario, scenario_property))
                    self.assertGreaterEqual(len(reviews), 2)
                    for review in reviews:
                        self.assertIn((review, RDF.type, mandate_class), graph)
                        self.assertEqual(graph.value(
                            review, IIPLAT.workflowSubject), activity)
                        task = graph.value(review, IIBOUNT.isDeliverableFor)
                        bounty = graph.value(
                            predicate=IIBOUNT.hasTask, object=task)
                        self.assertEqual(graph.value(
                            bounty, IIPLAT.workflowSubject), activity)
                        self.assertEqual(
                            graph.value(
                                task, IIBOUNT.requiredDeliverableType), mandate_class
                        )
                    registered = {
                        review: str(
                            graph.value(
                                graph.value(review, IIBOUNT.submissionRecord),
                                HGO.hasConsensusTimestamp,
                            )
                        )
                        for review in reviews
                    }
                    latest = max(reviews, key=registered.__getitem__)
                    self.assertEqual(
                        graph.value(
                            latest, CCTS.reviewOutcome), CCTS_CS["review-approved"]
                    )
                    earlier = set(reviews) - {latest}
                    self.assertIn(
                        CCTS_CS["review-rejected"],
                        {graph.value(review, CCTS.reviewOutcome)
                         for review in earlier},
                    )

    def test_seat_holders_meet_the_methodology_derived_ksr_requirement(self):
        """The data-dependent seat eligibility conditional: the holder of each
        review bounty's seat meets the KSR rule for the review action in every
        knowledge domain the applied methodology requires — the requirement the
        step's bounty template encodes for the platform to enforce at claim."""
        for path in FIXTURE_FILES:
            graph = fixture_graph(path)
            scenario, activity = self.scenario(graph)
            methodology = graph.value(activity, IIPLAT.appliesMethodology)
            domains = set(graph.objects(
                methodology, CCTS.requiresKnowledgeDomain))
            self.assertTrue(domains)
            for bounty in list(graph.objects(scenario, FIXTURE.validationBounties)) + list(
                graph.objects(scenario, FIXTURE.verificationBounties)
            ):
                with self.subTest(fixture=path.name, bounty=str(bounty)):
                    task = graph.value(bounty, IIBOUNT.hasTask)
                    action = DELIVERABLE_ACTION[graph.value(
                        task, IIBOUNT.requiredDeliverableType)]
                    seat = graph.value(task, IIBOUNT.isAssignedToSeat)
                    self.assertIn((bounty, IIBOUNT.hasSeat, seat), graph)
                    holder = graph.value(seat, IIBOUNT.isHeldBy)
                    self.assertEqual(holder, graph.value(
                        scenario, FIXTURE.reviewer))
                    for domain in domains:
                        score_nodes = set(graph.subjects(FIXTURE.reviewer, holder)) & set(
                            graph.subjects(FIXTURE.knowledgeDomain, domain)
                        )
                        self.assertEqual(
                            len(
                                score_nodes), 1, f"expected one KSR score for {holder} in {domain}"
                        )
                        score = int(graph.value(
                            next(iter(score_nodes)), FIXTURE.score))
                        # The action carries its requirements (TS-0006 "The rule
                        # node"), and is a concept of the standard's scheme, under
                        # the standard's official IRI in the ledger's view.
                        requirements = (
                            set(graph.subjects(
                                RDF.type, IIPLAT.ReputationRequirement))
                            & set(graph.objects(action, IIPLAT.hasReputationRule))
                            & set(graph.subjects(IIPLAT.reputationDomain, domain))
                        )
                        self.assertEqual(
                            len(requirements),
                            1,
                            f"expected one reputation requirement carried by {action} in {domain}",
                        )
                        requirement = next(iter(requirements))
                        self.assertIn(
                            (action, SKOS.inScheme, OFFICIAL.get(STANDARD, STANDARD)),
                            graph,
                        )
                        required = int(graph.value(
                            requirement, IIPLAT.minimumReputationScore))
                        self.assertGreaterEqual(score, required)

    def test_all_artifacts_conform_to_identity_and_anchoring_shapes(self):
        for path in FIXTURE_FILES:
            with self.subTest(fixture=path.name):
                data = fixture_graph(path)
                shapes = graph_of(IDENTITY_SHAPE_FILES)
                submitted = set(data.subjects(
                    RDF.type, FIXTURE.SubmittedArtifact))
                reviewed = set(data.subjects(
                    RDF.type, FIXTURE.ReviewedArtifact))
                self.assertTrue(submitted)
                self.assertTrue(reviewed)

                for node in submitted | reviewed:
                    shapes.add(
                        (CCTS.SubmittedArtifactIdentityShape, SH.targetNode, node))
                for node in reviewed:
                    shapes.add(
                        (CCTS.ReviewedArtifactIdentityShape, SH.targetNode, node))

                conforms, _, report = validate(data, shacl_graph=shapes)
                self.assertTrue(conforms, str(report))


if __name__ == "__main__":
    unittest.main()
