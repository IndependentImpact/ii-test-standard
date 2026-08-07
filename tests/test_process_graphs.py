"""Process-graph integrity: every workflow step carries both gating
predicates; every referenced check is defined and is one of the two flavours
(SHACL shape or smart function); each workflow exercises both flavours; and
every shape a ShaclCheck uses is a real sh:NodeShape somewhere in the corpus."""

import unittest
from pathlib import Path

from rdflib import Graph, RDF, Namespace

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESS_DIR = REPO_ROOT / "dataRequirements" / "process-graphs"

SH = Namespace("http://www.w3.org/ns/shacl#")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")


def corpus_graph():
    graph = Graph()
    for path in sorted(REPO_ROOT.rglob("*.ttl")):
        graph.parse(path, format="turtle")
    return graph


def process_graphs():
    paths = sorted(PROCESS_DIR.glob("*.ttl"))
    combined = Graph()
    for path in paths:
        combined.parse(path, format="turtle")
    return paths, combined


class ProcessGraphTest(unittest.TestCase):
    def test_every_step_has_both_gating_predicates(self):
        _, graph = process_graphs()
        steps = list(graph.subjects(RDF.type, IIPLAT.WorkflowStep))
        self.assertTrue(steps, "no workflow steps found")
        for step in steps:
            with self.subTest(step=str(step)):
                self.assertIsNotNone(
                    graph.value(step, IIPLAT.testPrereqsSatisfactionWith),
                    f"{step} has no prerequisite check",
                )
                self.assertIsNotNone(
                    graph.value(step, IIPLAT.testOutputCritSatisfactionWith),
                    f"{step} has no completion check",
                )

    def test_every_check_is_defined_and_flavoured(self):
        _, graph = process_graphs()
        shacl_checks = set(graph.subjects(RDF.type, CCTS.ShaclCheck))
        fsf_checks = set(graph.subjects(RDF.type, CCTS.SmartFunctionCheck))
        referenced = set(graph.objects(None, IIPLAT.testPrereqsSatisfactionWith)) | set(
            graph.objects(None, IIPLAT.testOutputCritSatisfactionWith)
        )
        for check in referenced:
            with self.subTest(check=str(check)):
                self.assertIn(
                    check,
                    shacl_checks | fsf_checks,
                    f"{check} is referenced but not defined as a check",
                )
        for check in shacl_checks:
            self.assertIsNotNone(
                graph.value(check, CCTS.usesShape), f"{check} names no shape"
            )
        for check in fsf_checks:
            self.assertIsNotNone(
                graph.value(check, CCTS.functionSource),
                f"{check} carries no function source",
            )

    def test_each_workflow_exercises_both_check_flavours(self):
        _, graph = process_graphs()
        shacl_checks = set(graph.subjects(RDF.type, CCTS.ShaclCheck))
        fsf_checks = set(graph.subjects(RDF.type, CCTS.SmartFunctionCheck))
        workflows = list(graph.subjects(RDF.type, IIPLAT.Workflow))
        self.assertEqual(len(workflows), 2, "expected exactly two workflows")
        for workflow in workflows:
            checks = set()
            for step in graph.objects(workflow, IIPLAT.hasWorkflowStep):
                checks |= set(graph.objects(step, IIPLAT.testPrereqsSatisfactionWith))
                checks |= set(graph.objects(step, IIPLAT.testOutputCritSatisfactionWith))
            with self.subTest(workflow=str(workflow)):
                self.assertTrue(
                    checks & shacl_checks,
                    f"{workflow} exercises no SHACL check",
                )
                self.assertTrue(
                    checks & fsf_checks,
                    f"{workflow} exercises no smart-function check",
                )

    def test_used_shapes_exist_in_corpus(self):
        _, graph = process_graphs()
        corpus = corpus_graph()
        node_shapes = set(corpus.subjects(RDF.type, SH.NodeShape))
        for shape in graph.objects(None, CCTS.usesShape):
            with self.subTest(shape=str(shape)):
                self.assertIn(
                    shape, node_shapes, f"{shape} is not a sh:NodeShape in the corpus"
                )


if __name__ == "__main__":
    unittest.main()
