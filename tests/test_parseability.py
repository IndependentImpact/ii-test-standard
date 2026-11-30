"""Every RDF artifact in the corpus parses."""

import json
import unittest
from pathlib import Path

from rdflib import Graph

REPO_ROOT = Path(__file__).resolve().parent.parent


class ParseabilityTest(unittest.TestCase):
    def test_every_turtle_file_parses(self):
        ttl_files = sorted(p for p in REPO_ROOT.rglob("*.ttl") if "_to_delete" not in p.parts)
        self.assertTrue(ttl_files, "no Turtle files found")
        for path in ttl_files:
            with self.subTest(file=str(path.relative_to(REPO_ROOT))):
                graph = Graph()
                graph.parse(path, format="turtle")
                self.assertGreater(len(graph), 0, f"{path} is empty")

    def test_jsonld_artifacts_parse(self):
        jsonld_files = sorted(p for p in REPO_ROOT.rglob("*.jsonld") if "_to_delete" not in p.parts)
        self.assertTrue(jsonld_files, "no JSON-LD files found")
        for path in jsonld_files:
            with self.subTest(file=str(path.relative_to(REPO_ROOT))):
                json.loads(path.read_text())
                graph = Graph()
                graph.parse(path, format="json-ld")
                self.assertGreater(len(graph), 0, f"{path} yields no triples")


if __name__ == "__main__":
    unittest.main()
