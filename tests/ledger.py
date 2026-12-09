"""The ledger's view of the standard's own Turtle, for the tests that
evaluate data the way the platform would.

On the platform the standard and its register entries are published under
official IRIs (ii:<UUIDv4>, the identifiers the platform assigns them), and
every reference to them — an activity's indicator and methodology, a
methodology's indicator, the standard's shapes and its workflows' tests —
names them by those IRIs. The registers in this repository keep the
standard's own IRIs, so a test that loads them as background "publishes"
them first: every register IRI the map below covers is replaced by its
official IRI, as subject and as object.

CCTS is not yet published, so the official IRIs are PLACEHOLDERS of the form
ii:00000000-0000-4000-8000-0000000000NN, which no platform issues. The map is
test scaffolding, not an artifact of the standard: the shapes and the
workflows' tests name the placeholders directly, and when CCTS and its
registers are published each placeholder is replaced by the IRI the platform
returned — here and at every use, which tests/test_official_iris.py finds
(docs/platform-assumptions.md entry 18).
"""

from pathlib import Path

from rdflib import Graph, Namespace, URIRef

REPO_ROOT = Path(__file__).resolve().parent.parent

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_IND = Namespace("https://independentimpact.org/standards/ccts/indicators/")
CCTS_M = Namespace("https://independentimpact.org/standards/ccts/methodologies/")
II = Namespace("https://data.independentimpact.org/")

# Register IRI -> official (placeholder) IRI: the standard itself, its two
# methodologies and its two indicators.
OFFICIAL = {
    URIRef(CCTS): II["00000000-0000-4000-8000-000000000001"],
    CCTS_M["ccts-m001"]: II["00000000-0000-4000-8000-000000000011"],
    CCTS_M["ccts-m002"]: II["00000000-0000-4000-8000-000000000012"],
    CCTS_IND["trees-surviving-12m"]: II["00000000-0000-4000-8000-000000000021"],
    CCTS_IND["area-cleaned-sqm"]: II["00000000-0000-4000-8000-000000000022"],
}
REGISTER = {official: register for register, official in OFFICIAL.items()}


def published(graph):
    """A copy of the graph with every mapped register IRI replaced by its official IRI."""
    out = Graph()
    for prefix, namespace in graph.namespaces():
        out.bind(prefix, namespace, override=False)
    for s, p, o in graph:
        out.add((OFFICIAL.get(s, s), p, OFFICIAL.get(o, o)))
    return out
