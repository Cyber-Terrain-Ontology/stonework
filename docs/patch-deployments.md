# Design: recording a patch deployment and how it went

*Proposed 2026-12-29 as proposal 35; in the ontology since 0.23.0, with categories 0.9.0.
Follows proposal 34 ([assessment-links.md](assessment-links.md)).*

## What exists already

An endpoint manager such as HCL BigFix deploys a patch (a Fixlet) to many computers and
reports, for each one, how it went. STONEWORK can say almost all of it today:

| What the deployment says | Term |
|---|---|
| A deployment to one computer | `stonework:SecurityActuation` ⊑ `CyberActivity` |
| The system that did it | `stonework:madeByActuator` → a `SecurityActuator` (its scope note already names patch-management systems) |
| The patch | `stonework:appliesCountermeasure` → the `CourseOfAction` (a `CourseOfAction` is a `Mitigation`, so a `Countermeasure`) |
| The computer | `stonework:actsOn` → the `Host` (SecurityActuation's scope note says to use it for each affected entity) |
| When | `stonework:startedAtTime`, `stonework:endedAtTime` |
| How it ended | `stonework:hasOutcome` → succeeded, failed, timed out, interrupted |
| The vendor's own status and error | `stonework:outcomeDetail` |
| The deployment's ID | `stonework:externalId` |

So no new property is needed to record a deployment. What's missing is one outcome and
some guidance.

## How a patch manager's statuses map

BigFix's per-computer action statuses, from its documentation (not yet checked against a
real export):

| BigFix | STONEWORK |
|---|---|
| Fixed | `executionOutcomeSucceeded` |
| Failed | `executionOutcomeFailed` |
| Pending Restart | `executionOutcomeInterrupted`: it paused for something more and continues in another record, as that outcome's definition says |
| Running, Waiting, Evaluating, Pending Downloads | No outcome yet: a `startedAtTime` and no `endedAtTime` |
| Not Relevant | No actuation: the computer didn't need it, which says nothing about whether it's patched (proposal 34) |
| Not Reported | No actuation yet: the computer hasn't answered |
| Expired, Locked, Constrained, Canceled before it ran | `executionOutcomeNotStarted` (new in 0.23.0) |

`outcomeDetail` keeps the vendor's own status word in every case, so nothing is lost in
the mapping.

## Added in 0.23.0

1. **A new ExecutionOutcome, `stonework:executionOutcomeNotStarted`**: "The activity was
   due but never began, such as a deployment that expired before it ran, was cancelled,
   or found its target locked." STONEWORK otherwise records a step that didn't run by its
   absence, but for a deployment that can't tell "never sent to this computer" from "sent,
   and never ran on it". The second is what a patch manager most needs to see: 37
   computers the patch never reached is a different problem from 3 where it failed.
   `executionOutcomeTimedOut` stays for an activity that ran too long.
2. **One actuation per computer.** A scope note on `SecurityActuation`: a deployment to
   many entities whose outcomes differ is recorded as one SecurityActuation per entity,
   each with the deployment's `externalId`. No grouping term is needed for this. If one
   is wanted later, it's a general part-of between activities, since `partOfExecution` is
   about runs of a Plan.
3. **From a deployment to "fixed".** A scope note on `affectedStatusFixed`: when a
   successful deployment is what shows the entity fixed, the deployment `hasOutput` the
   VulnerabilityAssessment that records it. This answers proposal 34's rule that "fixed"
   comes from a record that the patch was applied and worked, not from a patch no longer
   applying.

## Example: the patch reached one computer and not another

```turtle
ex:deploy-ws-billing a stonework:SecurityActuation ;
    stonework:madeByActuator ex:bigfix ;
    stonework:appliesCountermeasure ex:fixlet-winrar-712 ;
    stonework:actsOn ex:host-ws-billing ;
    stonework:externalId "action 4471" ;
    stonework:startedAtTime "2026-12-29T14:02:00Z"^^xsd:dateTime ;
    stonework:endedAtTime "2026-12-29T14:05:41Z"^^xsd:dateTime ;
    stonework:hasOutcome stonework:executionOutcomeSucceeded ;
    stonework:outcomeDetail "Fixed" ;
    stonework:hasOutput ex:assessment-ws-billing-fixed .

ex:assessment-ws-billing-fixed a stonework:VulnerabilityAssessment ;
    stonework:assessmentOf ex:host-ws-billing ;
    stonework:createdBy ex:bigfix ;
    stonework:assessesVulnerability ex:CVE-2023-38831 , ex:CVE-2025-6218 ;
    stonework:hasAffectedStatus stonework:affectedStatusFixed .

ex:deploy-ws-frontdesk a stonework:SecurityActuation ;
    stonework:madeByActuator ex:bigfix ;
    stonework:appliesCountermeasure ex:fixlet-winrar-712 ;
    stonework:actsOn ex:host-ws-frontdesk ;
    stonework:externalId "action 4471" ;
    stonework:hasOutcome stonework:executionOutcomeNotStarted ;
    stonework:outcomeDetail "Expired" .
```

## Open questions

1. A SHACL warning when a deployment that succeeded `hasOutput` an assessment that still
   says affected?
2. Should "Pending Restart" stay `interrupted`, or is a patch waiting for a reboot worth
   its own outcome? Until the computer restarts it is still vulnerable.
