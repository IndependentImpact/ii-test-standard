# Releases

One directory per semantic release, each holding the release manifest: every
artifact of the standard with its role and load order. The catalog entry
(`catalog/catalog-entry.ttl`) names the current release as the standard's
distribution.

**Only the current release's manifest describes the working tree.** The
earlier manifests are frozen snapshots: each enumerates the tree as it was at
the commit that last wrote it, and that is deliberate — a release stays
loadable as it was published, and the paths it lists are not updated when the
repository moves on. So `releases/0.2.0/` names files that no longer exist on `main`
(`dataRequirements/`, `vvr/`, `knowledgeDomains/`, `questionRegister/`) and
`releases/0.3.0/` the UI bundles of the old model; to load one of them, check out the commit that
wrote it (`git log -1 -- releases/<version>/release-manifest.jsonld`) and load
from that tree. The test suite holds only the current manifest to the working
tree (`tests/test_release_manifest.py`).

Making a release: write the new manifest, point the catalog entry's
distribution at it, update this note and the `releases/` row of the README,
and tag the commit (`v<version>`) so that the frozen tree is findable without
the log.
