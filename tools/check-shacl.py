#!/usr/bin/env python3
"""Exercise the STONEWORK SHACL validation profiles against fixture data.

STONEWORK's shape graphs are a *validation profile*, not the interoperability
contract. The contract is the ontology; shapes describe what a well-formed
record looks like for a given consumer. This harness therefore composes shape
graphs into named profiles and gates only on ``sh:Violation`` results --
``sh:Warning`` results are reported but do not fail the build.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JENA_HOME = ROOT / "tools" / "apache-jena-6.2.0"
SHACL = JENA_HOME / "bin" / "shacl"
RIOT = JENA_HOME / "bin" / "riot"
SHAPES_DIR = ROOT / "ontologies" / "shapes"
FIXTURES = ROOT / "tests" / "fixtures"

CORE_SHAPES = SHAPES_DIR / "stonework-shapes.ttl"
FINANCIAL_SHAPES = SHAPES_DIR / "frameworks" / "financial-shapes.ttl"
STRICT_SHAPES = SHAPES_DIR / "stonework-strict-shapes.ttl"
FINANCIAL_EXAMPLE = ROOT / "examples" / "financial-follow-the-money.ttl"
BEC_EXAMPLE = ROOT / "examples" / "bec-t1114-003.ttl"
OPERATION_EXAMPLE = ROOT / "examples" / "operation-plan-t1003-001.ttl"

# The ontology schemas are loaded as data so that sh:targetClass resolves
# through rdfs:subClassOf.
SCHEMAS = [ROOT / "ontologies" / "stonework.ttl", ROOT / "ontologies" / "categories.ttl"]

# Named profiles. Adapter-specific shape graphs are opt-in: a consumer that
# does not ingest financial records never loads the financial contract.
PROFILES: dict[str, list[Path]] = {
    "core": [CORE_SHAPES],
    "financial": [CORE_SHAPES, FINANCIAL_SHAPES],
    "strict": [CORE_SHAPES, STRICT_SHAPES],
    "financial-strict": [CORE_SHAPES, FINANCIAL_SHAPES, STRICT_SHAPES],
}

RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
SHACL_NS = "http://www.w3.org/ns/shacl#"
VALIDATION_RESULT = f"{SHACL_NS}ValidationResult"
RESULT_SEVERITY = f"{SHACL_NS}resultSeverity"
RESULT_MESSAGE = f"{SHACL_NS}resultMessage"
RESULT_PATH = f"{SHACL_NS}resultPath"
FOCUS_NODE = f"{SHACL_NS}focusNode"

VIOLATION = "Violation"
WARNING = "Warning"

# Jena's shacl command always exits 0 when it can produce a report, including
# non-conforming data. Non-zero means the engine itself failed.
_NT_TRIPLE = re.compile(r"^(\S+)\s+(\S+)\s+(.*)\s+\.\s*$")


@dataclass
class Finding:
    severity: str
    message: str
    focus: str
    path: str = ""

    def __str__(self) -> str:
        return f"    [{self.severity}] {self.focus}\n      {self.message}"


class ValidatorError(RuntimeError):
    """The engine could not produce a report (bad shapes, bad data, crash)."""


def _jena_env() -> dict[str, str]:
    env = os.environ.copy()
    env["JENA_HOME"] = str(JENA_HOME)
    return env


def _unquote_iri(term: str) -> str:
    return term[1:-1] if term.startswith("<") and term.endswith(">") else term


def _literal_text(term: str) -> str:
    """Pull the lexical form out of an N-Triples literal."""
    if not term.startswith('"'):
        return term
    out: list[str] = []
    i = 1
    while i < len(term):
        ch = term[i]
        if ch == "\\":
            if i + 1 >= len(term):
                break
            nxt = term[i + 1]
            escapes = {"t": "\t", "n": "\n", "r": "\r", '"': '"', "\\": "\\"}
            out.append(escapes.get(nxt, nxt))
            i += 2
            continue
        if ch == '"':
            break
        out.append(ch)
        i += 1
    return "".join(out)


def _parse_ntriples(report: str) -> list[Finding]:
    """Collect sh:ValidationResult rows from a Jena N-Triples report."""
    triples: dict[str, dict[str, list[str]]] = {}
    for raw in report.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _NT_TRIPLE.match(line)
        if match is None:
            raise ValidatorError(f"unreadable N-Triples line: {line}")
        subject, predicate, obj = (
            _unquote_iri(match.group(1)),
            _unquote_iri(match.group(2)),
            match.group(3),
        )
        triples.setdefault(subject, {}).setdefault(predicate, []).append(obj)

    findings: list[Finding] = []
    for props in triples.values():
        types = [_unquote_iri(value) for value in props.get(RDF_TYPE, [])]
        if VALIDATION_RESULT not in types:
            continue
        severity_raw = props.get(RESULT_SEVERITY, [""])[0]
        messages = props.get(RESULT_MESSAGE, [])
        focus_raw = props.get(FOCUS_NODE, ["?"])[0]
        path_raw = props.get(RESULT_PATH, [""])[0]
        findings.append(
            Finding(
                severity=_unquote_iri(severity_raw).rsplit("#", 1)[-1],
                message=_literal_text(messages[-1]) if messages else "(no message)",
                focus=_unquote_iri(focus_raw),
                # sh:resultPath is only present for property-shape violations;
                # node-shape-level results (e.g. sh:closed) leave it unset.
                path=_unquote_iri(path_raw).rsplit("#", 1)[-1] if path_raw else "",
            )
        )
    return findings


def validate(data: Path, profile: str) -> list[Finding]:
    shapes = PROFILES[profile]
    with tempfile.NamedTemporaryFile(
        "w", suffix=".ttl", delete=False, encoding="utf-8"
    ) as union:
        # Profiles are composed by concatenating Turtle. Repeating @prefix
        # directives is valid, and a single --shapes argument keeps the
        # union graph explicit in the report's sourceShape.
        for shape_file in shapes:
            union.write(shape_file.read_text(encoding="utf-8"))
            union.write("\n")
        union_path = Path(union.name)

    try:
        env = _jena_env()
        command = [
            str(SHACL),
            "validate",
            "--shapes",
            str(union_path),
        ]
        for schema in SCHEMAS:
            command.extend(["--data", str(schema)])
        command.extend(["--data", str(data)])
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            env=env,
        )
        if proc.returncode != 0:
            raise ValidatorError(
                f"{data.name} under profile '{profile}': engine failed "
                f"(exit {proc.returncode})\n{proc.stderr.strip() or proc.stdout.strip()}"
            )
        riot = subprocess.run(
            [str(RIOT), "--syntax=ttl", "--output=ntriples"],
            input=proc.stdout,
            capture_output=True,
            text=True,
            env=env,
        )
        if riot.returncode != 0:
            raise ValidatorError(
                f"{data.name} under profile '{profile}': riot could not "
                f"canonicalize the report\n{riot.stderr.strip()}"
            )
        return _parse_ntriples(riot.stdout)
    finally:
        union_path.unlink(missing_ok=True)


def _report(label: str, findings: list[Finding]) -> None:
    for finding in findings:
        print(f"  {label}", file=sys.stderr)
        print(finding, file=sys.stderr)


def _advise(fixture: str, profile: str, warnings: list[Finding]) -> None:
    """Surface advisory findings without gating on them."""
    if not warnings:
        return
    print(f"  advisory ({profile}, {fixture}):")
    for warning in warnings:
        print(f"    {warning.message}")


def check_engine() -> int:
    if SHACL.is_file() and RIOT.is_file():
        return 0
    print(
        f"Apache Jena not found at {JENA_HOME.relative_to(ROOT)}.\n"
        "Run once to download it: bash tools/download-jena.sh",
        file=sys.stderr,
    )
    return 1


def check_no_closed_shapes() -> int:
    """STONEWORK never ships sh:closed.

    A closed shape rejects any predicate the shape author did not enumerate,
    which turns every downstream extension into a validation failure. Shapes
    constrain the properties they care about and ignore the rest.
    """
    needles = ("sh:closed", "<http://www.w3.org/ns/shacl#closed>")
    offenders = [
        path.relative_to(ROOT)
        for path in sorted(SHAPES_DIR.rglob("*.ttl"))
        if any(needle in path.read_text(encoding="utf-8") for needle in needles)
    ]
    if not offenders:
        return 0
    print("Shipped shape graphs must not use sh:closed:", file=sys.stderr)
    for path in offenders:
        print(f"  {path}", file=sys.stderr)
    print(
        "  Closing a shape rejects unknown predicates and breaks every "
        "downstream extension. Constrain the properties you care about and "
        "ignore the rest.",
        file=sys.stderr,
    )
    return 1


def expect_clean(fixture: str, profile: str, why: str) -> int:
    """Fixture must produce no violations under this profile.

    Warnings are surfaced but do not gate, consistent with the severity
    contract: a conforming record may still be incomplete.
    """
    findings = validate(_path(fixture), profile)
    violations = [f for f in findings if f.severity == VIOLATION]
    _advise(fixture, profile, [f for f in findings if f.severity == WARNING])
    if not violations:
        return 0
    print(f"{why} (profile '{profile}', {fixture}):", file=sys.stderr)
    _report("unexpected violation:", violations)
    return 1


def expect_silent(fixture: str, profile: str, why: str) -> int:
    """Fixture must produce no findings, including warnings.

    Used for a worked example that is meant to be complete, so a new
    advisory on it fails the run.
    """
    findings = validate(_path(fixture), profile)
    if not findings:
        return 0
    print(f"{why} (profile '{profile}', {fixture}):", file=sys.stderr)
    _report("unexpected finding:", findings)
    return 1


def expect_violation(fixture: str, profile: str, why: str) -> int:
    findings = validate(_path(fixture), profile)
    if any(f.severity == VIOLATION for f in findings):
        return 0
    print(f"{why} (profile '{profile}', {fixture}):", file=sys.stderr)
    print("  expected at least one sh:Violation, got:", file=sys.stderr)
    if findings:
        _report("", findings)
    else:
        print("    (nothing)", file=sys.stderr)
    return 1


def expect_violation_paths(
    fixture: str, profile: str, expected_paths: tuple[str, ...], why: str
) -> int:
    """Every expected property path must independently produce a violation.

    Used where a fixture is built to exercise several unrelated shapes at
    once (e.g. one per cardinality-restricted property) -- checking for
    "any violation" would pass even if most of those shapes stopped firing.
    """
    findings = validate(_path(fixture), profile)
    violated = {f.path for f in findings if f.severity == VIOLATION}
    missing = [path for path in expected_paths if path not in violated]
    if not missing:
        return 0
    print(f"{why} (profile '{profile}', {fixture}):", file=sys.stderr)
    print(f"  no violation reported for path(s): {', '.join(missing)}", file=sys.stderr)
    return 1


def expect_warning(fixture: str, profile: str, why: str) -> int:
    """Fixture is incomplete, not malformed: warnings only, no violations."""
    findings = validate(_path(fixture), profile)
    violations = [f for f in findings if f.severity == VIOLATION]
    warnings = [f for f in findings if f.severity == WARNING]
    if warnings and not violations:
        _advise(fixture, profile, warnings)
        return 0
    print(f"{why} (profile '{profile}', {fixture}):", file=sys.stderr)
    if violations:
        print("  expected warnings only, but got violations:", file=sys.stderr)
        _report("", violations)
    else:
        print("  expected at least one sh:Warning, got nothing", file=sys.stderr)
    return 1


def _path(fixture: str) -> Path:
    candidate = FIXTURES / fixture
    return candidate if candidate.exists() else ROOT / fixture


def main() -> int:
    if check_engine():
        return 1

    failures = check_no_closed_shapes()

    try:
        # Conforming records must raise no violations under the profile that
        # governs them.
        failures += expect_clean(
            "shacl-valid.ttl", "core", "Conforming fixture was rejected"
        )
        failures += expect_clean(
            "shacl-valid-external-relationship.ttl",
            "core",
            "Core profile rejected an external relationship without normalized provenance",
        )
        failures += expect_clean(
            "shacl-valid-financial.ttl",
            "financial",
            "Conforming financial fixture was rejected",
        )
        failures += expect_clean(
            str(FINANCIAL_EXAMPLE.relative_to(ROOT)),
            "financial",
            "Financial worked example failed the financial profile",
        )
        failures += expect_clean(
            str(BEC_EXAMPLE.relative_to(ROOT)),
            "financial",
            "BEC worked example failed the financial profile",
        )
        failures += expect_clean(
            str(BEC_EXAMPLE.relative_to(ROOT)),
            "financial-strict",
            "BEC worked example failed the strict profile",
        )
        failures += expect_silent(
            str(OPERATION_EXAMPLE.relative_to(ROOT)),
            "core",
            "Credential-dump trace raised a shape finding",
        )
        failures += expect_silent(
            "shacl-valid-competes-with.ttl",
            "core",
            "A confirmed hypothesis competing with a pending one should be silent",
        )

        # Malformed records: the value is wrong, not merely absent.
        for fixture in (
            "shacl-invalid.ttl",
            "shacl-invalid-ordering.ttl",
            "shacl-invalid-actuator.ttl",
            "shacl-invalid-multiple-actuators.ttl",
            "shacl-invalid-monetary-amount.ttl",
            "shacl-invalid-variable-binding.ttl",
            "shacl-invalid-deviation.ttl",
            "shacl-invalid-review.ttl",
            "shacl-invalid-start-bounds.ttl",
            "shacl-invalid-invokes-plan.ttl",
            "shacl-invalid-hypothesis-lineage.ttl",
            "shacl-invalid-assesses-exploitation.ttl",
            "shacl-invalid-merged-into.ttl",
            "shacl-invalid-competes-with.ttl",
            "shacl-invalid-competes-with-self.ttl",
            "shacl-invalid-competes-with-subject.ttl",
        ):
            failures += expect_violation(
                fixture, "core", "Malformed fixture was accepted"
            )
        failures += expect_violation(
            "shacl-invalid-normalized-valuation.ttl",
            "financial",
            "Malformed fixture was accepted",
        )

        # This fixture exercises every property the FunctionalProperty ->
        # SHACL cardinality migration touched at once; confirm each shape
        # still fires independently rather than just "some" violation.
        failures += expect_violation_paths(
            "shacl-invalid-hypothesis-lineage.ttl",
            "core",
            ("absorbedInto", "obsoletes", "splitFrom"),
            "Hypothesis lineage fixture did not violate every lineage shape",
        )
        failures += expect_violation_paths(
            "shacl-invalid-functional-records.ttl",
            "core",
            (
                "absorbedInto",
                "assertionObject",
                "assertionRelationType",
                "assertionSubject",
                "authenticatedBy",
                "authenticatedDomain",
                "bindingOf",
                "boundIn",
                "boundTo",
                "boundToLiteral",
                "controlledIdentity",
                "controllingAgent",
                "defaultTransition",
                "deletesMessage",
                "deviationKind",
                "deviationRun",
                "emailSubject",
                "fromDisplayName",
                "fromStep",
                "guardLiteralValue",
                "guardOperator",
                "guardType",
                "guardValue",
                "guardVariable",
                "hasEmailAuthenticationMethod",
                "hasAuthenticationVerdict",
                "hasExploitMaturity",
                "hasExploitationReportKind",
                "hasFromAddress",
                "hasInvestigationOutcome",
                "hasInvestigationStatus",
                "hasLoadOutcome",
                "hasMappingRole",
                "hasOutcome",
                "hasPriority",
                "hasReturnPathAddress",
                "hasReviewFinding",
                "hasSenderAddress",
                "hiddenFromUser",
                "installationOf",
                "installedOn",
                "joinKind",
                "leadInvestigator",
                "marksAsRead",
                "mergedInto",
                "messageId",
                "movesToFolder",
                "outcomeVariable",
                "partOfExecution",
                "predictedLiteral",
                "predictedType",
                "predictedValue",
                "predictsVariable",
                "ruleEnabled",
                "ruleOfMailbox",
                "sentAtTime",
                "sightedObject",
                "splitFrom",
                "splitKind",
                "toStep",
                "versionOf",
            ),
            "Functional-record fixture did not violate every expected shape",
        )

        for fixture, paths, why in (
            (
                "shacl-invalid-technique-mapping.ttl",
                ("assertionObject", "assertionSubject", "hasMappingRole", "hasProvenance"),
                "A technique mapping with wrong ends, no role and no source was accepted",
            ),
            (
                "shacl-invalid-technique-mapping-opinion.ttl",
                ("createdBy", "hasProvenance"),
                "An opinion of a technique mapping with no author or source was accepted",
            ),
            (
                "shacl-invalid-load-record.ttl",
                ("hasLoadOutcome", "sourceRelease"),
                "A load with a wrong outcome and a tagged release was accepted",
            ),
            (
                "shacl-invalid-version-range.ttl",
                ("affectedVersionRange", "matchCriteria", "rangeOf"),
                "A version range with two bounds at each end, a tagged criteria, a version for a product, "
                "named by a vulnerability as a range when it isn't one, was accepted",
            ),
            (
                "shacl-invalid-alert.ttl",
                ("hasAlertSeverity", "raisedByRule", "hasAlertDisposition"),
                "An alert with two severities and an indicator as its rule, triaged with an outcome as its disposition, was accepted",
            ),
            (
                "shacl-invalid-severity-mapping.ttl",
                ("severityLowerBound", "severityUpperBound"),
                "A severity mapping with an upper bound of 150, and one with its bounds reversed, was accepted",
            ),
            (
                "shacl-invalid-device-type.ttl",
                ("hasDeviceType",),
                "A device typed with an infrastructure-type concept instead of a DeviceType was accepted",
            ),
            (
                "shacl-invalid-assessment-links.ttl",
                ("assessesVulnerability", "callsForCourseOfAction"),
                "An assessment naming a product as its vulnerability and a host as its course of action was accepted",
            ),
        ):
            failures += expect_violation_paths(fixture, "core", paths, why)

        # Incomplete records: advisory, so they must not gate the build.
        failures += expect_warning(
            "shacl-warning-actuation-target.ttl",
            "core",
            "An actuation with no resolved target should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-investigation-outcome.ttl",
            "core",
            "An outcome on an Investigation that isn't closed should warn, not fail",
        )
        for fixture in ("shacl-invalid-version-range-bounds.ttl",):
            failures += expect_violation(
                fixture, "core", "A version range with two lower and two upper bounds was accepted")
        failures += expect_warning(
            "shacl-warning-version-range.ttl",
            "core",
            "A version range that names no product should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-alert-triage-without-alert.ttl",
            "core",
            "A triage naming no alert should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-deployment-succeeded-still-affected.ttl",
            "core",
            "A deployment that succeeded but left the entity affected should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-deployment-not-started-fixed.ttl",
            "core",
            "A deployment that never started but says the entity is fixed should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-deployment-interrupted-fixed.ttl",
            "core",
            "A deployment pending restart (interrupted) that says the entity is fixed should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-calls-for-course-of-action.ttl",
            "core",
            "An assessment calling for a fix that mitigates none of its vulnerabilities should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-review.ttl",
            "core",
            "A Review with no analyst or end time should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-execution-support.ttl",
            "core",
            "An execution resting on no record or evidence should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-revision-version.ttl",
            "core",
            "A revised Plan with no planVersion should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-hypothesis-lineage.ttl",
            "core",
            "A pending Hypothesis set aside by its lineage should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-competes-with.ttl",
            "core",
            "Two confirmed rivals should warn, not fail",
        )
        failures += expect_warning(
            "shacl-warning-currency-exchange.ttl",
            "financial",
            "A partially mapped currency exchange should warn, not fail",
        )

        # The strict overlay is additive: it is unioned with the core profile
        # rather than replacing it.
        failures += expect_clean(
            "shacl-valid.ttl",
            "strict",
            "Conforming fixture was rejected by the strict profile",
        )
        failures += expect_clean(
            "shacl-valid-financial.ttl",
            "financial-strict",
            "Conforming financial fixture was rejected by the strict profile",
        )
        failures += expect_clean(
            str(FINANCIAL_EXAMPLE.relative_to(ROOT)),
            "financial-strict",
            "Financial worked example failed the strict provenance profile",
        )
        failures += expect_violation(
            "shacl-valid-external-relationship.ttl",
            "strict",
            "Strict profile accepted a qualified assertion without provenance",
        )
    except ValidatorError as exc:
        print(f"SHACL engine error: {exc}", file=sys.stderr)
        return 1

    if failures:
        print(f"\n{failures} SHACL profile check(s) failed.", file=sys.stderr)
        return 1

    print(
        f"SHACL validation checks passed ({len(PROFILES)} profiles: "
        f"{', '.join(PROFILES)}; violations gate, warnings advise)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
