"""Release manifest integrity: every listed artifact exists on disk, load
orders are unique, and every loadable Turtle/JSON-LD artifact in the corpus is
listed in the manifest."""

import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "dataRequirements" / "releases" / "0.3.0" / "release-manifest.jsonld"

# Corpus files that are deliberately not release artifacts: the manifest
# itself, and test fixtures
EXCLUDED_PREFIXES = (
    "dataRequirements/releases/",
    "tests/",
)


class ReleaseManifestTest(unittest.TestCase):
    def artifacts(self):
        manifest = json.loads(MANIFEST.read_text())
        return [
            node
            for node in manifest["@graph"]
            if node.get("@type") == "ccts:ReleaseArtifact"
        ]

    def test_every_listed_artifact_exists(self):
        for artifact in self.artifacts():
            with self.subTest(path=artifact["ccts:relativePath"]):
                self.assertTrue(
                    (REPO_ROOT / artifact["ccts:relativePath"]).exists(),
                    f"missing artifact {artifact['ccts:relativePath']}",
                )

    def test_dependency_orders_unique(self):
        orders = [
            artifact["ccts:dependencyOrder"]
            for artifact in self.artifacts()
            if "ccts:dependencyOrder" in artifact
        ]
        self.assertEqual(len(orders), len(set(orders)), "duplicate dependency orders")

    def test_every_corpus_artifact_listed(self):
        listed = {artifact["ccts:relativePath"] for artifact in self.artifacts()}
        corpus = {
            rel
            for pattern in ("*.ttl", "*.jsonld")
            for path in REPO_ROOT.rglob(pattern) if "_to_delete" not in path.parts
            if not (rel := path.relative_to(REPO_ROOT).as_posix()).startswith(
                EXCLUDED_PREFIXES
            )
        }
        missing = sorted(corpus - listed)
        self.assertEqual(missing, [], f"corpus artifacts missing from manifest: {missing}")


if __name__ == "__main__":
    unittest.main()
