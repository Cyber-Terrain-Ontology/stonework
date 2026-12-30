# STONEWORK

An OWL 2 cyber ontology for reasoning across threats, weaknesses, controls, assets and
evidence. It builds on STONES (`stones:`, a faithful OWL rendering of STIX 2.1), and aligns
CTI frameworks (ATT&CK, CAPEC, CWE, CVE, CPE, NIST SP 800-53, OCSF, D3FEND, UCO and others)
to it through adapter modules in `ontologies/frameworks/`. The README describes the
modules, the tooling and the modelling conventions.
[docs/runbook-release.md](docs/runbook-release.md) is the procedure for a change and a
release.

## Rules

- **Discuss before modelling.** Every new term or changed meaning is proposed (an issue, or
  a note in `docs/`) and agreed with the maintainers before any Turtle is written. The
  maintainers track the ontology closely.
- **STONEWORK is the complete, organized ground truth.** Every essential framework concept
  gets a well-placed STONEWORK term, fitted into the existing structure, not added beside
  it. Non-cyber concepts are questioned before they're added.
- **STONES and STONEWORK were built from the STIX 2.1 specification.** Cite other cyber
  ontologies as separate prior work, never as their origin.
- **Classes for kinds of thing, SKOS concepts for classifications.** See the README's
  "Modeling convention". Category classes, schemes and `categorizedBy` subproperties
  follow the pattern in the runbook.
- **Every change bumps the versions of the modules it touches**, including the catalog's
  lines. The catalog is read-only on purpose: `chmod u+w`, edit only the version lines.
- **Run both checks before a pull request**: `tools/check-ontology.py` and
  `tools/check-shacl.py`, which needs Java 21.
- **This repository is public.** Don't put private project details, people's contact
  details or anything confidential in commits, issues or docs.

Workflow: a feature branch off `develop`, a pull request into `develop` reviewed by
another person, and releases as pull requests from `develop` into `main`, tagged with the
core version.
