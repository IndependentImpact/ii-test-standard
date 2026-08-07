"""The derived question register is fresh (regeneration is a no-op) and
complete (exactly one aiao:Instrument per property shape in the UI bundles,
each carrying a phrasing and its answer-shape link)."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from rdflib import Graph, RDF, Namespace

REPO_ROOT = Path(__file__).resolve().parent.parent
SH = Namespace("http://www.w3.org/ns/shacl#")
REGISTER = REPO_ROOT / "questionRegister" / "question-register.jsonld"
BUNDLES = [
    REPO_ROOT / "dataRequirements" / "shape2form" / "project-design-ui-shapes.ttl",
    REPO_ROOT / "dataRequirements" / "shape2form" / "monitoring-report-ui-shapes.ttl",
]


class QuestionRegisterTest(unittest.TestCase):
    def load_register(self):
        return json.loads(REGISTER.read_text())

    def questions(self):
        return [
            node
            for node in self.load_register()["@graph"]
            if node.get("@type") == "aiao:Instrument"
        ]

    def test_register_is_fresh(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tooling" / "generate_question_register.py"), "--check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_one_question_per_property_shape(self):
        property_shapes = set()
        for bundle in BUNDLES:
            graph = Graph()
            graph.parse(bundle, format="turtle")
            property_shapes |= {
                str(s) for s in graph.subjects(RDF.type, SH.PropertyShape)
            }
        answer_shapes = {
            question["ccts:hasAnswerShape"]["@id"] for question in self.questions()
        }
        self.assertEqual(answer_shapes, property_shapes)

    def test_every_question_has_phrasing_and_links(self):
        for question in self.questions():
            with self.subTest(question=question["@id"]):
                self.assertIn("skos:prefLabel", question, "question has no phrasing")
                self.assertIn("ccts:elicitsProperty", question)
                self.assertIn("ccts:hasAnswerShape", question)


if __name__ == "__main__":
    unittest.main()
