"""Workflow definition integrity, against the platform's rules for a workflow
(ii-backend TS-0003 "Workflow Definition", "Workflow Tests", "Applicability
tests"; the platform shapes iishape:Workflow, iishape:WorkflowStep and
iishape:SparqlAskQuery): every workflow names its target (the standard),
its subject class, an ordered list of steps and a credential type declared
in the standard's own concept scheme, and the standard prescribes it — the
two edges with their two authors kept apart; every step is listed by
exactly one workflow and has a title and at least one completion test; every
test a workflow or a step names — under iiplat:applicabilityTest,
iiplat:readinessTest or iiplat:completionTest, which is all that says what a
test decides — is defined in the definitions bundle (the authored applicability tests
of workflow-tests.ttl and the generated corpus shapes of
corpus-shapes.ttl), the cctsshp: namespace's content, as exactly one of a
SHACL node shape or a SPARQL ASK query;
a SHACL test carries no target; a SPARQL test's query is one ASK in which
the subject is $this, with a comment; each workflow exercises both kinds;
and every shape a SHACL test reaches through sh:node is a real sh:NodeShape
in the corpus."""

import re
import unittest
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS, SKOS, URIRef
from rdflib.collection import Collection

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESS_DIR = REPO_ROOT / "workflows"
# The bundle a workflow's publication carries as its definitions: the authored
# applicability and completion tests and the generated corpus shapes, with the
# property value shapes and corpus constraints they reach
# (tooling/emit_workflow_payload.py).
TESTS_BUNDLE = [
    REPO_ROOT / "workflows" / "applicability-tests.ttl",
    REPO_ROOT / "workflows" / "completion-tests.ttl",
    REPO_ROOT / "informationCorpora" / "corpus-shapes.ttl",
    REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl",
    REPO_ROOT / "informationCorpora" / "corpus-constraints.ttl",
]

SH = Namespace("http://www.w3.org/ns/shacl#")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_CS = Namespace("https://independentimpact.org/standards/ccts/concepts/")
STANDARD = URIRef("https://independentimpact.org/standards/ccts/")

STANDARD_SLUG = "ccts"
TEST_NAMESPACE = f"https://independentimpact.org/ns/shapes/standards/{STANDARD_SLUG}/"
# The platform's own shapes namespace (ii-backend platform-shapes.ttl, iishape:).
PLATFORM_SHAPES = "https://independentimpact.org/ns/shapes/"
# iishape:WorkflowStep's pattern for a test reference (platform-shapes.ttl)
TEST_IRI_PATTERN = re.compile(
    r"^https://independentimpact\.org/ns/shapes/standards/[a-z0-9]+(-[a-z0-9]+)*/[^/]+$"
)
# iishape:SparqlAskQuery's two patterns on iiplat:askQuery
ASK_PATTERN = re.compile(r"(^|\s)ASK\s*(\{|FROM|WHERE)")
THIS_PATTERN = re.compile(r"\$this\b")
TARGETS = (SH.targetClass, SH.targetNode,
           SH.targetSubjectsOf, SH.targetObjectsOf)


def corpus_graph():
    graph = Graph()
    for path in sorted(REPO_ROOT.rglob("*.ttl")):
        graph.parse(path, format="turtle")
    return graph


def process_graphs():
    combined = Graph()
    for path in sorted(PROCESS_DIR.glob("*/*-process.ttl")):
        combined.parse(path, format="turtle")
    return combined


def bundle_graph():
    graph = Graph()
    for path in TESTS_BUNDLE:
        graph.parse(path, format="turtle")
    return graph


def steps_of(graph, workflow):
    head = graph.value(workflow, IIPLAT.hasWorkflowStep)
    return list(Collection(graph, head)) if head is not None else []


def workflow_tests_named(graph):
    """The tests named in the workflow-test role (readiness, completion)."""
    return set(graph.objects(None, IIPLAT.readinessTest)) | set(
        graph.objects(None, IIPLAT.completionTest)
    )


def applicability_tests_named(graph):
    """The tests named in the applicability role, by workflows and steps."""
    return set(graph.objects(None, IIPLAT.applicabilityTest))


def named_tests(graph):
    return workflow_tests_named(graph) | applicability_tests_named(graph)


class WorkflowDefinitionTest(unittest.TestCase):
    def test_workflows_carry_the_required_members(self):
        graph = process_graphs()
        workflows = list(graph.subjects(RDF.type, IIPLAT.Workflow))
        self.assertEqual(len(workflows), 4, "expected exactly four workflows: registration, implementation, and the two monitoring and verification workflows (each for its type's impact)")
        corpus = corpus_graph()
        for workflow in workflows:
            with self.subTest(workflow=str(workflow)):
                for predicate in (
                    IIPLAT.workflowTarget,
                    IIPLAT.forSubjectClass,
                    IIPLAT.issuesCredentialType,
                ):
                    self.assertEqual(
                        len(list(graph.objects(workflow, predicate))), 1,
                        f"{workflow} needs exactly one {predicate}",
                    )
                # The workflow targets the standard, and the standard prescribes
                # the workflow: the workflow's edge and the standard's edge.
                self.assertEqual(graph.value(
                    workflow, IIPLAT.workflowTarget), STANDARD)
                self.assertIn(
                    (STANDARD, IIPLAT.prescribesWorkflow, workflow), graph)
                # Nothing carries the retired predicates.
                for retired in ("isPrescribedBy", "isPrescribedFor"):
                    self.assertIsNone(graph.value(
                        workflow, IIPLAT[retired]), f"iiplat:{retired} is retired")
                titles = [t for t in graph.objects(
                    workflow, URIRef("http://purl.org/dc/terms/title"))]
                self.assertEqual(
                    len(titles), 1, f"{workflow} needs exactly one dcterms:title")
                steps = steps_of(graph, workflow)
                self.assertTrue(steps, f"{workflow} lists no steps")
                self.assertEqual(len(steps), len(set(steps)),
                                 f"{workflow} lists a step twice")
                for step in steps:
                    self.assertIn((step, RDF.type, IIPLAT.WorkflowStep), graph)
                credential = graph.value(workflow, IIPLAT.issuesCredentialType)
                self.assertIn(
                    (credential, RDF.type, SKOS.Concept), corpus,
                    f"{credential} is not a skos:Concept of the standard",
                )
                self.assertTrue(
                    str(credential).startswith(str(CCTS_CS)),
                    f"{credential} is not declared in the standard's own concept scheme",
                )

    def test_steps_belong_to_one_workflow_and_have_title_and_completion_test(self):
        graph = process_graphs()
        listed_by = {}
        for workflow in graph.subjects(RDF.type, IIPLAT.Workflow):
            for step in steps_of(graph, workflow):
                listed_by.setdefault(step, set()).add(workflow)
        steps = set(graph.subjects(RDF.type, IIPLAT.WorkflowStep))
        self.assertTrue(steps, "no workflow steps found")
        for step in steps:
            with self.subTest(step=str(step)):
                self.assertEqual(
                    len(listed_by.get(step, ())), 1,
                    f"{step} is listed by {len(listed_by.get(step, ()))} workflows; a step belongs to one",
                )
                self.assertIsNotNone(
                    graph.value(step, URIRef(
                        "http://purl.org/dc/terms/title")),
                    f"{step} has no dcterms:title",
                )
                self.assertTrue(
                    list(graph.objects(step, IIPLAT.completionTest)),
                    f"{step} has no completion test",
                )
                # No position of its own, no legacy gating predicates
                for legacy in (
                    CCTS.stepOrder,
                    IIPLAT.testPrereqsSatisfactionWith,
                    IIPLAT.testOutputCritSatisfactionWith,
                ):
                    self.assertIsNone(graph.value(step, legacy),
                                      f"{step} carries {legacy}")

    def test_every_named_test_is_defined_in_the_bundle_as_one_kind_in_the_namespace(self):
        graph = process_graphs()
        bundle = bundle_graph()
        shapes = set(bundle.subjects(RDF.type, SH.NodeShape))
        queries = set(bundle.subjects(RDF.type, IIPLAT.SparqlAskQuery))
        self.assertTrue(queries, "the bundle defines no SPARQL ASK query")
        named = named_tests(graph)
        for test in named:
            with self.subTest(test=str(test)):
                self.assertTrue(TEST_IRI_PATTERN.match(
                    str(test)), f"{test} is not a test IRI")
                self.assertTrue(
                    str(test).startswith(TEST_NAMESPACE),
                    f"{test} is outside the standard's shapes namespace {TEST_NAMESPACE}",
                )
                self.assertNotEqual(
                    test in shapes, test in queries,
                    f"{test} must be exactly one of sh:NodeShape or iiplat:SparqlAskQuery",
                )
        # Nothing in the bundle carries a role class: the predicate says it.
        for retired in ("WorkflowTest", "ApplicabilityTest"):
            self.assertEqual(list(bundle.subjects(RDF.type, IIPLAT[retired])), [
            ], f"iiplat:{retired} is retired")
        # Every query is named by something; a shape not named is a helper
        # (an sh:xone alternative), reached from a test and never a test.
        for query in queries:
            with self.subTest(query=str(query)):
                self.assertIn(
                    query, named, f"{query} is defined but nothing names it")

    def test_applicability_is_kept_apart_from_readiness(self):
        """A test plays one role here: nothing named as an applicability test
        is also named as a readiness or completion test, so the two questions
        — does the step apply, may it be started — stay distinct."""
        graph = process_graphs()
        self.assertEqual(
            applicability_tests_named(
                graph) & workflow_tests_named(graph), set()
        )
        # The workflows themselves name an applicability test; the branched
        # review steps do, and the branch is on no readiness test.
        for workflow in graph.subjects(RDF.type, IIPLAT.Workflow):
            self.assertTrue(
                list(graph.objects(workflow, IIPLAT.applicabilityTest)))

    def test_sparql_tests_carry_a_comment(self):
        """iishape:SparqlAskQuery: a query's rdfs:comment is its one message,
        reported to the user when it fails."""
        bundle = bundle_graph()
        for query in bundle.subjects(RDF.type, IIPLAT.SparqlAskQuery):
            with self.subTest(test=str(query)):
                self.assertNotIn((query, RDF.type, SH.NodeShape),
                                 bundle, f"{query} is of both kinds")
                comments = list(bundle.objects(query, RDFS.comment))
                self.assertEqual(len(comments), 1,
                                 f"{query} needs exactly one rdfs:comment")
                self.assertTrue(str(comments[0]).strip(
                ), f"{query} has an empty rdfs:comment")

    def test_shacl_tests_carry_no_target(self):
        """A shape named as a test is applied to one subject by the workflow
        machinery and declares no target (the Workflow Handler refuses one
        that does, test_invalid)."""
        bundle = bundle_graph()
        for test in named_tests(process_graphs()):
            if (test, RDF.type, SH.NodeShape) not in bundle:
                continue
            with self.subTest(test=str(test)):
                for target in TARGETS:
                    self.assertIsNone(
                        bundle.value(test, target),
                        f"{test} carries {target}; a workflow test has no target",
                    )

    def test_sparql_tests_are_ask_queries_over_this(self):
        bundle = bundle_graph()
        for query in bundle.subjects(RDF.type, IIPLAT.SparqlAskQuery):
            with self.subTest(test=str(query)):
                texts = list(bundle.objects(query, IIPLAT.askQuery))
                self.assertEqual(
                    len(texts), 1, f"{query} needs exactly one iiplat:askQuery")
                text = str(texts[0])
                self.assertTrue(ASK_PATTERN.search(text),
                                f"{query} is not an ASK query")
                self.assertTrue(THIS_PATTERN.search(text),
                                f"{query} does not name $this")
                self.assertNotIn("INSERT", text.upper())
                self.assertNotIn("DELETE", text.upper())

    def test_each_workflow_exercises_both_kinds(self):
        graph = process_graphs()
        bundle = bundle_graph()
        shapes = set(bundle.subjects(RDF.type, SH.NodeShape))
        queries = set(bundle.subjects(RDF.type, IIPLAT.SparqlAskQuery))
        for workflow in graph.subjects(RDF.type, IIPLAT.Workflow):
            tests = set()
            for step in steps_of(graph, workflow):
                tests |= set(graph.objects(step, IIPLAT.readinessTest))
                tests |= set(graph.objects(step, IIPLAT.completionTest))
            with self.subTest(workflow=str(workflow)):
                self.assertTrue(
                    tests & shapes, f"{workflow} exercises no SHACL test")
                self.assertTrue(tests & queries,
                                f"{workflow} exercises no SPARQL test")

    def test_shapes_reached_by_sh_node_exist_in_corpus(self):
        """Every shape a test reaches through sh:node is one of the corpus's —
        or one of the platform's (the iishape: namespace, ii-backend
        platform-shapes.ttl, which the ledger holds and the platform resolves
        as any catalogued namespace's: an impact corpus's completeness shape
        builds on iishape:ImpactComplete, its members' value shapes on
        iishape:Period and iishape:IndicatorValueDelta)."""
        bundle = bundle_graph()
        corpus = corpus_graph()
        node_shapes = set(corpus.subjects(RDF.type, SH.NodeShape))
        for shape in bundle.objects(None, SH.node):
            with self.subTest(shape=str(shape)):
                if str(shape).startswith(PLATFORM_SHAPES) and not str(shape).startswith(TEST_NAMESPACE):
                    continue
                self.assertIn(shape, node_shapes,
                              f"{shape} is not a sh:NodeShape in the corpus")

    def test_bundle_has_no_anonymous_nodes(self):
        """Every node of the bundle is a definition in its own right, named
        by an IRI, so that a revision replaces it by name (ii-backend TS-0013
        §4.8.8); a blank node would be rewritten on every publication and its
        predecessor never retracted (TS-0030 "Open Items")."""
        from rdflib import BNode

        bundle = bundle_graph()
        anonymous = {s for s, _, _ in bundle if isinstance(s, BNode)} | {
            o for _, _, o in bundle if isinstance(o, BNode)
        }
        self.assertEqual(anonymous, set(),
                         "the workflow-tests bundle has blank nodes")


if __name__ == "__main__":
    unittest.main()
