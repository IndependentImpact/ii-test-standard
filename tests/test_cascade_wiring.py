"""The cascade wiring: every overlay optionSource constraint must bind a
query parameter to a SIBLING field of the same node shape (that is how the
shape2form runtime resolves it against live form state), and the serve-options
registry must declare a source, with matching $parameter placeholders, for
every path the overlays mark as register-backed."""

import json
import re
import unittest
from pathlib import Path

from rdflib import Graph, Namespace

REPO_ROOT = Path(__file__).resolve().parent.parent
SHAPE2FORM_DIR = REPO_ROOT / "dataRequirements" / "shape2form"
OPTION_SOURCES = REPO_ROOT / "dataRequirements" / "fluree" / "option-sources.ttl"
SH = Namespace("http://www.w3.org/ns/shacl#")
UI = Namespace("https://shape2form.dev/vocab/ui#")


def overlay_option_sources():
    """Yield (overlay_path, shape_iri, path_iri, optionSource dict)."""
    for overlay_path in sorted(SHAPE2FORM_DIR.glob("*.overlay.json")):
        entries = json.loads(overlay_path.read_text())
        for key, entry in entries.items():
            if "optionSource" in entry:
                shape_iri, path_iri = key.split("|", 1)
                yield overlay_path, shape_iri, path_iri, entry["optionSource"]


class CascadeWiringTest(unittest.TestCase):
    def sibling_paths(self, overlay_path, shape_iri):
        bundle = Path(str(overlay_path).replace(".overlay.json", "-ui-shapes.ttl"))
        graph = Graph()
        graph.parse(bundle, format="turtle")
        from rdflib import URIRef

        return {
            str(graph.value(prop, SH.path))
            for prop in graph.objects(URIRef(shape_iri), SH.property)
        }

    def test_constraints_bind_sibling_paths(self):
        found_any = False
        for overlay_path, shape_iri, path_iri, source in overlay_option_sources():
            for parameter, bound_to in source.get("constraints", {}).items():
                found_any = True
                with self.subTest(overlay=overlay_path.name, parameter=parameter):
                    siblings = self.sibling_paths(overlay_path, shape_iri)
                    self.assertIn(
                        bound_to,
                        siblings,
                        f"{overlay_path.name}: constraint {parameter} binds "
                        f"{bound_to}, which is not a sibling field of {shape_iri}",
                    )
                    self.assertNotEqual(
                        bound_to, path_iri, "a picker cannot be constrained by itself"
                    )
        self.assertTrue(found_any, "no cascade constraints found in any overlay")

    def test_serve_options_registry_covers_register_backed_fields(self):
        graph = Graph()
        graph.parse(OPTION_SOURCES, format="turtle")
        registry = {}
        for prop in graph.subjects(UI.optionSource, None):
            path = str(graph.value(prop, SH.path))
            source_node = graph.value(prop, UI.optionSource)
            registry[path] = str(graph.value(source_node, UI.query) or "")

        for overlay_path, _, path_iri, source in overlay_option_sources():
            with self.subTest(overlay=overlay_path.name, path=path_iri):
                self.assertIn(
                    path_iri,
                    registry,
                    f"{path_iri} is register-backed in {overlay_path.name} but "
                    "has no source in dataRequirements/fluree/option-sources.ttl",
                )
                query = registry[path_iri]
                self.assertIn("$FLUREE_LEDGER", query)
                for parameter in source.get("constraints", {}):
                    self.assertIn(
                        f"${parameter}",
                        query,
                        f"query for {path_iri} lacks the ${parameter} placeholder "
                        "its overlay constraint expects",
                    )

    def test_registry_queries_are_valid_json(self):
        graph = Graph()
        graph.parse(OPTION_SOURCES, format="turtle")
        queries = list(graph.objects(None, UI.query))
        self.assertTrue(queries, "no queries in the serve-options registry")
        for query in queries:
            # $placeholders sit in JSON string values, so the raw text is
            # already valid JSON.
            json.loads(str(query))
            self.assertNotIn(
                "localhost", str(query), "queries must not embed connection details"
            )


if __name__ == "__main__":
    unittest.main()
