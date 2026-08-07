"""Both halves of the ADR-0001-style split, validated with pyshacl.

Half 1 — the neutral core alone: an artifact without an anchoring record
conforms (anchors are optional, syntax-free apart from being non-blank).

Half 2 — core + Independent Impact binding profile: the anchor becomes
mandatory and must be a Hedera topic ID in shard.realm.num form with a
consensus timestamp. Core + profile together restore full platform
enforcement.
"""

import unittest
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, URIRef, XSD

REPO_ROOT = Path(__file__).resolve().parent.parent
SH = Namespace("http://www.w3.org/ns/shacl#")
TPTS = Namespace("https://independentimpact.org/standards/tpts/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
EX = Namespace("https://example.org/")

CORE = REPO_ROOT / "dataRequirements" / "artifact-identity-contract-shapes.ttl"
PROFILE = (
    REPO_ROOT
    / "dataRequirements"
    / "bindings"
    / "independent-impact"
    / "artifact-anchoring-shapes.ttl"
)


def shapes_graph(*paths, target):
    graph = Graph()
    for path in paths:
        graph.parse(path, format="turtle")
    graph.add((TPTS.SubmittedArtifactIdentityShape, SH.targetNode, target))
    return graph


def artifact(anchored):
    graph = Graph()
    node = EX.artifact1
    graph.add((node, TPTS.artifactContentCid, Literal("bafy-test-cid")))
    graph.add((node, TPTS.artifactAuthor, URIRef("https://example.org/agents/dev1")))
    graph.add((node, IIPLAT.workflowSubject, URIRef("https://example.org/activities/a1")))
    if anchored:
        graph.add((node, TPTS.submissionTopicId, Literal("0.0.12345")))
        graph.add(
            (
                node,
                TPTS.submissionConsensusTimestamp,
                Literal("2026-08-07T10:00:00Z", datatype=XSD.dateTimeStamp),
            )
        )
    return graph, node


class BindingProfileTest(unittest.TestCase):
    def test_core_alone_accepts_unanchored_artifact(self):
        data, node = artifact(anchored=False)
        conforms, _, report = validate(data, shacl_graph=shapes_graph(CORE, target=node))
        self.assertTrue(conforms, f"neutral core must accept an unanchored artifact:\n{report}")

    def test_core_plus_profile_rejects_unanchored_artifact(self):
        data, node = artifact(anchored=False)
        conforms, _, _ = validate(
            data, shacl_graph=shapes_graph(CORE, PROFILE, target=node)
        )
        self.assertFalse(
            conforms, "core + profile must require the Hedera anchor"
        )

    def test_core_plus_profile_accepts_anchored_artifact(self):
        data, node = artifact(anchored=True)
        conforms, _, report = validate(
            data, shacl_graph=shapes_graph(CORE, PROFILE, target=node)
        )
        self.assertTrue(conforms, f"core + profile must accept a well-anchored artifact:\n{report}")

    def test_profile_fixes_anchor_syntax(self):
        data, node = artifact(anchored=False)
        data.add((node, TPTS.submissionTopicId, Literal("not-a-topic-id")))
        data.add(
            (
                node,
                TPTS.submissionConsensusTimestamp,
                Literal("2026-08-07T10:00:00Z", datatype=XSD.dateTimeStamp),
            )
        )
        conforms_core, _, _ = validate(data, shacl_graph=shapes_graph(CORE, target=node))
        self.assertTrue(
            conforms_core, "the neutral core does not constrain anchor syntax"
        )
        conforms_both, _, _ = validate(
            data, shacl_graph=shapes_graph(CORE, PROFILE, target=node)
        )
        self.assertFalse(
            conforms_both, "the profile must reject a non-shard.realm.num anchor"
        )


if __name__ == "__main__":
    unittest.main()
