"""Every form a workflow YAML declares is backed by a real sh:NodeShape in its
declared UI bundle, every canonical shape source exists, and the referenced
process graph exists."""

import unittest
from pathlib import Path

import yaml
from rdflib import Graph, RDF, Namespace

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / "dataRequirements" / "shape2form" / "workflows"
SH = Namespace("http://www.w3.org/ns/shacl#")
TPTS_UI = "https://independentimpact.org/standards/tpts/shape2form/"


class WorkflowShapeBackingTest(unittest.TestCase):
    def workflows(self):
        paths = sorted(WORKFLOW_DIR.glob("*.yaml"))
        self.assertTrue(paths, "no workflow definitions found")
        for path in paths:
            yield path, yaml.safe_load(path.read_text())

    def test_forms_backed_by_node_shapes(self):
        for path, workflow in self.workflows():
            bundle_path = REPO_ROOT / workflow["canonical_bundle"]["ui_shape_bundle"]
            self.assertTrue(bundle_path.exists(), f"{path.name}: missing bundle {bundle_path}")
            graph = Graph()
            graph.parse(bundle_path, format="turtle")
            node_shapes = {
                str(s).rsplit("/", 1)[-1]
                for s in graph.subjects(RDF.type, SH.NodeShape)
                if str(s).startswith(TPTS_UI)
            }
            for step in workflow["steps"]:
                with self.subTest(workflow=path.name, step=step["id"]):
                    self.assertIn(
                        step["form"],
                        node_shapes,
                        f"{path.name}: step {step['id']} names form {step['form']} "
                        f"with no backing sh:NodeShape in {bundle_path.name}",
                    )

    def test_canonical_sources_exist(self):
        for path, workflow in self.workflows():
            for source in workflow["canonical_bundle"]["canonical_shape_sources"]:
                with self.subTest(workflow=path.name, source=source):
                    self.assertTrue(
                        (REPO_ROOT / source).exists(),
                        f"{path.name}: canonical source {source} does not exist",
                    )

    def test_process_graphs_exist(self):
        for path, workflow in self.workflows():
            with self.subTest(workflow=path.name):
                self.assertTrue(
                    (REPO_ROOT / workflow["process_graph"]).exists(),
                    f"{path.name}: process graph {workflow['process_graph']} does not exist",
                )


if __name__ == "__main__":
    unittest.main()
