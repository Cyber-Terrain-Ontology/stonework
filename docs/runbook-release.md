# Runbook: changing and releasing STONEWORK

How a change gets into STONEWORK, and how a release goes out. The tooling (hooks, checks,
the merged file) is described in the README's "Developer Setup". This page is the
procedure, written from the 0.23.0 to 0.24.2 releases of December 2026.

## A change, from idea to `develop`

1. **Discuss before modelling.** A new term or a changed meaning starts as an issue or a
   proposal note in `docs/`, numbered in `docs/bec-worked-example.md`'s list. The note
   settles its open questions before any Turtle is written. STONEWORK aims to be the
   complete, organized ground truth for its domain: every essential framework concept gets
   a well-placed STONEWORK term, and each new term is checked against what's already
   there, not bolted on.
2. **A feature branch off `develop`**, named for the work (`alert-class`, `device-types`).
3. **Follow the file conventions:**
   - subjects in ASCII order, tab indentation, and `skos:definition`, `skos:prefLabel` and
     `skos:scopeNote` with `@en`. The pre-commit hook canonicalizes formatting;
   - **classes for kinds of thing, SKOS concepts for classifications** (the README's
     "Modeling convention"). A category class is `⊑ stonework:Category` plus an
     `owl:Restriction` saying `skos:inScheme` has the value of its scheme. Its scheme is
     `dcterms:isPartOf stonework:categoryScheme`, and its property is
     `rdfs:subPropertyOf stonework:categorizedBy`;
   - **a SHACL shape and fixtures for each new constraint.** Valid examples go in
     `tests/fixtures/shacl-valid.ttl`. Each new failure gets a `shacl-invalid-….ttl` or
     `shacl-warning-….ttl` fixture, registered in `tools/check-shacl.py`. A
     `sh:severity sh:Warning` must sit inside the property shape: on the node shape it
     doesn't reach the property shapes;
   - shipped individuals, such as CVSS's severity mappings, must pass the strict profile
     too, since the checks validate the ontology files themselves as data.
4. **Bump the versions** of every module the change touches. Each has an `owl:versionIRI`
   and an `owl:versionInfo`, plus two lines in `ontologies/catalog-v001.xml`. The catalog is
   kept read-only so Protégé can't overwrite it: `chmod u+w` it, edit only the version
   lines, and the hook sets it read-only again. Shapes have no version of their own and
   ship with the core.
   - **patch** (0.24.1 → 0.24.2): scope notes, messages, a warning made more accurate;
   - **minor** (0.23 → 0.24): new terms, or a changed definition or domain.
5. **Update the CHANGELOG** (a section per change, with "Added" and "Changed"), the README's
   version line, and the proposal note: mark what was settled, and in which version.
6. **Run the checks.** The hook runs `check-ontology` on commit. Run `check-shacl` too:
   ```bash
   python3 tools/check-ontology.py
   python3 tools/check-shacl.py      # Java 21; about 5 minutes; four profiles
   ```
   On Windows, `check-shacl.py` needs a small wrapper, because it calls Jena's shell
   scripts. The wrapper points it at Jena's `bat\shacl.bat` and `bat\riot.bat`, sets
   `JENA_HOME`, and passes file paths as `file:///C:/…` URIs (Jena refuses backslashes).
   To check one fixture quickly, validate it together with `stonework.ttl` and
   `categories.ttl` as data. Without those you get dozens of false violations.
7. **A pull request into `develop`.** The `validate` workflow runs the same checks, and a
   Discord notice goes to the team. Another person reviews it, and it's merged when
   `validate` passes.

## A release

1. **A pull request from `develop` into `main`**, titled
   `Release STONEWORK <core> (core), categories <x>, …`, listing each version since the last
   release with its pull requests, proposals and issues. Fixes from the review go on a
   branch into `develop`, and the release pull request picks them up on its own. Retitle
   it if the version moved.
2. **Merge it once `validate` passes.** Then tag the merge commit with the core version and
   publish the GitHub release:
   ```bash
   gh release create v0.24.2 --repo Cyber-Terrain-Ontology/stonework --target <merge commit sha> \
     --title "STONEWORK 0.24.2 (core), categories 0.11.1: <what it's about>" --notes-file notes.md --latest
   ```
   The notes follow the CHANGELOG's form, "Added" and "Changed", and end with the module
   versions and the design notes. The tag name is the core version, even when only a
   module changed.
3. **Publish the namespace files** on cyberterrain.org: `ns/stonework.ttl` (the merged
   file from `tools/build-merged.sh`), its WIDOCO documentation, and the namespace page's
   version. That's done in the cyberterrain-website repository; see its
   `docs/runbook-deploy.md`. It isn't automatic: merging to `main` here doesn't touch
   the website.
4. **Tell downstream users that the release is out.** Each pins a release. The CTI
   Encyclopedia, for example, loads STONEWORK from a pinned submodule and reloads its
   ontology graphs after moving the pin.

## After a release

`develop` and `main` are equal. Delete merged feature branches if you like.
