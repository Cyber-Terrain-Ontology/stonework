# Design: what a vulnerability assessment is about, and what it calls for

*Proposed 2026-12-29 as proposal 34; in the ontology since 0.23.0.*

## The gap

A `stonework:VulnerabilityAssessment` says what was assessed (`stonework:assessmentOf`, a
host, service or product) and what was judged (`stonework:hasAffectedStatus`: affected,
unaffected, fixed, under investigation, unknown). It can't say which vulnerability the
judgment is about, or what would remedy it:

- **A scanner's finding.** Tenable reports that a service on a host has a vulnerability a
  check tests for. The host's `stonework:isVulnerableTo` says the host has it, but the
  assessment, the record of who judged it, when and how, isn't linked to the
  vulnerability.
- **A patch that's still needed.** An endpoint manager such as HCL BigFix reports, for
  each computer, which patches still apply to it, and each patch names the CVEs it fixes.
  The patch is a `stonework:CourseOfAction` that `stonework:mitigatesVulnerability` those
  CVEs, but nothing says that this computer's assessment calls for that patch.

## The terms

| Term | Kind | |
|---|---|---|
| `stonework:assessesVulnerability` | VulnerabilityAssessment → Vulnerability | The vulnerability the assessed entity was judged against |
| `stonework:callsForCourseOfAction` | VulnerabilityAssessment → CourseOfAction | A course of action that would remedy what the assessment found |

Neither is functional: one check can test for several vulnerabilities, and one finding
can be remedied by more than one course of action (a patch, or a workaround).

`assessesVulnerability` is not a subproperty of `assessmentOf`. The entity is what's
assessed; the vulnerability is what it's measured against. (CVSS's `cvssMetricFor` is a
subproperty of `assessmentOf` because there the vulnerability *is* what's assessed.)

`callsForCourseOfAction` says the course of action applies to this entity, not that it
was carried out. Carrying it out is a `stonework:SecurityActuation` that
`stonework:appliesCountermeasure`. Whether the entity is still affected is the
assessment's `hasAffectedStatus`.

The name isn't `remediableBy`, because `stonework:remediates` already exists (anything →
Vulnerability or Weakness), and `remediableBy` would read as its inverse, which it isn't.

## Example: one computer, one patch

WinRAR 6.22 on a computer that BigFix says still needs WinRAR 7.12. (IRIs are examples;
in the CTI Encyclopedia the CVEs are its own Vulnerability IRIs.)

```turtle
ex:fixlet-winrar-712 a stonework:CourseOfAction ;
    skos:prefLabel "UPDATE: WinRAR 7.12"@en ;
    stonework:externalId "9100112" ;   # the Fixlet's ID (made up)
    stonework:mitigatesVulnerability ex:CVE-2023-38831 , ex:CVE-2025-6218 .

ex:assessment-ws-billing-712 a stonework:VulnerabilityAssessment ;
    stonework:assessmentOf ex:host-ws-billing ;
    stonework:createdBy ex:bigfix ;
    stonework:hasAffectedStatus stonework:affectedStatusAffected ;
    stonework:assessesVulnerability ex:CVE-2023-38831 , ex:CVE-2025-6218 ;
    stonework:callsForCourseOfAction ex:fixlet-winrar-712 .

ex:host-ws-billing stonework:isVulnerableTo ex:CVE-2023-38831 , ex:CVE-2025-6218 .
```

A patch the computer no longer needs isn't stated at all: "not applicable" can mean the
patch is installed or that the product isn't there, so it isn't evidence of
`affectedStatusFixed`. "Fixed" comes from a record that the patch was applied and worked.

## Shapes

- `AssessesVulnerabilityShape` and `CallsForCourseOfActionShape`: what each names is a
  `Vulnerability` and a `CourseOfAction` (violations).
- `CallsForCourseOfActionAgreementShape` (a warning): the assessment calls for a course of
  action that mitigates none of the vulnerabilities it names, when both name some. Either
  side may be wrong or incomplete, such as vendor patch content that lists different CVEs.
  Fixtures: `shacl-valid.ttl` (agreeing), `shacl-warning-calls-for-course-of-action.ttl`,
  `shacl-invalid-assessment-links.ttl`.

## Decided

- `stonework:mitigatesVulnerability` is a subproperty of `stonework:remediates` (0.23.0).
- Recording the deployment itself, and how it went: proposal 35,
  [patch-deployments.md](patch-deployments.md).
