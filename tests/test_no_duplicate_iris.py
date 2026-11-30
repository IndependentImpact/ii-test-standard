"""No IRI is typed (rdf:type on an IRI subject) in more than one authored
Turtle file. The binding profile extends shape IRIs from the identity contract
without re-typing them, and the process graphs reference each other's terms
without re-typing them — re-typing would create a second definition site."""

import unittest
from collections import defaultdict
from pathlib import Path

from rdflib import Graph, RDF, URIRef

REPO_ROOT = Path(__file__).resolve().parent.parent


class NoDuplicateIrisTest(unittest.TestCase):
    def test_each_iri_defined_in_one_file(self):
        definition_sites = defaultdict(set)
        for path in sorted(p for p in REPO_ROOT.rglob("*.ttl") if "_to_delete" not in p.parts):
            rel = str(path.relative_to(REPO_ROOT))
            graph = Graph()
            graph.parse(path, format="turtle")
            for subject in graph.subjects(RDF.type, None):
                if isinstance(subject, URIRef):
                    definition_sites[subject].add(rel)

        duplicates = {
            str(iri): sorted(files)
            for iri, files in definition_sites.items()
            if len(files) > 1
        }
        self.assertEqual(duplicates, {}, f"IRIs typed in more than one file: {duplicates}")


if __name__ == "__main__":
    unittest.main()
