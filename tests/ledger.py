"""The ledger's view of the standard's own Turtle, for the tests that
evaluate data the way the platform would.

On the platform the standard and its register entries are published under
official IRIs (catalog/official-iris.ttl), and every reference to them — an
activity's indicator and methodology, a methodology's indicator, the
standard's shapes and its workflows' tests — names them by those IRIs. The
registers in this repository keep the standard's own IRIs, so a test that
loads them as background "publishes" them first: every register IRI the map
covers is replaced by its official IRI, as subject and as object.
"""

from pathlib import Path

from rdflib import Graph, OWL

REPO_ROOT = Path(__file__).resolve().parent.parent
OFFICIAL_IRIS = REPO_ROOT / "catalog" / "official-iris.ttl"


def official_iris():
    """Register IRI -> official IRI."""
    graph = Graph()
    graph.parse(OFFICIAL_IRIS, format="turtle")
    return {register: official for register, official in graph.subject_objects(OWL.sameAs)}


OFFICIAL = official_iris()
REGISTER = {official: register for register, official in OFFICIAL.items()}


def published(graph):
    """A copy of the graph with every mapped register IRI replaced by its official IRI."""
    out = Graph()
    for prefix, namespace in graph.namespaces():
        out.bind(prefix, namespace, override=False)
    for s, p, o in graph:
        out.add((OFFICIAL.get(s, s), p, OFFICIAL.get(o, o)))
    return out
