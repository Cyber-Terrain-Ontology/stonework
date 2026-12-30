# Design: chain of custody, and the file a record was read from

*Proposal 31, drafted 2026-12-30. Four of its five questions were settled the same day
(Ryan); one waits on Keven. Nothing is written in the ontology yet. Findings, first
planned as part of 31, are now proposal 37.*

## The gap

An investigation's record is defensible when anyone can follow each finding back to the
original evidence, and can see that the evidence wasn't altered while it was held. STONEWORK
can say what a piece of evidence is (`stonework:File`, `EmailMessage`, a
`SoftwareBillOfMaterials`), that an investigation collected it (`stonework:collects`), and
what its hash is (`hasHash`). It can't say:

1. **who held the evidence, when, where and why.** Custody is a series of holdings: collected
   by one person, logged into an evidence room or an evidence store, checked out to an
   analyst, sent to a lab, returned. Each holding has a custodian answerable for the item.
   Today, an application that imports evidence keeps this in its own records, if it keeps it
   at all, and it's lost when the case is exported;
2. **whether the chain is intact:** every holding accounted for, with no gaps, and the item
   unchanged from one holding to the next;
3. **which file a record was read from.** An SBOM or a STIX bundle arrives as a file, and is
   parsed into STONEWORK. The parsed record and the file are different things: the file is
   the original evidence, with a hash, and the record is what was read from it. Nothing
   links them. `generatedFrom` is only for activities, and `derivedFrom` only for detection
   rules.

Settled in the November discussion of proposal 31 (Jeff, Keven, Ryan):

- **Custody is a qualified record of one holding,** like `IdentityControl` (an agent
  controlled an identity during an interval). So it's a `QualifiedAssertion`.
- **A chain of custody is its own record for one item,** with a judgment of whether it's
  intact. It's **not** a `Provenance`: provenance is the sources you cite.
- **The custodian is the person or organization answerable for the item.** The evidence
  room, the locker or the evidence store is the *place* it's held.
- **Custody and derivation are two axes.** A working copy, an extract or a carved file is
  derived from the original (Keven's tiers: original evidence, derived evidence, exhibits),
  and each starts a chain of custody of its own. Derivation is outside this proposal.

## The terms

| Term | | |
|---|---|---|
| `stonework:Custody` | ⊑ `QualifiedAssertion` | One holding of one item by one custodian, during an interval |
| `stonework:custodyOf` | Custody → DigitalArtifact or PhysicalArtifact | The item held. Functional: a holding is of one item |
| `stonework:custodian` | Custody → Person or Organization | Answerable for the item during the holding. Functional |
| `validFrom`, `validUntil` | existing | When the holding began and ended. With no `validUntil`, it's still held |
| `stonework:heldAt` | Custody → Location or Infrastructure | Where it was held: an evidence room, or the system storing a digital item |
| `stonework:verifiedHash` | Custody → Hash | The item's hash as checked when the holding began. Digital items only |
| `stonework:hasCustodyPurpose` | Custody → CustodyPurpose | Why it was held: a new category scheme (see below) |
| `stonework:handlingNote` | Custody → string | How it was handled, in the custodian's words: sealed, imaged, kept cold |
| `stonework:ChainOfCustody` | ⊑ `QualifiedAssertion` | The custody record for one item: its holdings, and whether the chain is intact |
| `stonework:chainOfCustodyOf` | ChainOfCustody → DigitalArtifact or PhysicalArtifact | The item. Functional, and one chain per item |
| `stonework:hasCustody` | ChainOfCustody → Custody | Its holdings, ordered by `validFrom` |
| `stonework:hasCustodyIntegrity` | ChainOfCustody → CustodyIntegrity | The judgment: a new category scheme, with `intact`, `broken` and `unverified` |
| `stonework:readFrom` | anything → File | The file a record was read from, such as the SBOM document parsed from an uploaded JSON file. `rdfs:seeAlso` `prov:wasDerivedFrom` |

**`CustodyPurpose`:** `collection`, `storage`, `analysis`, `transfer`, `presentation`
(court or review), `return` and `disposal`. These are the purposes real custody forms ask
for on each change of hands.

**Who judged the chain** and when, is said the way it is for any qualified assertion:
`hasProvenance`, `confidence`, and its own interval. A chain judged `intact` today can be
judged `broken` after a gap is found.

**A transfer** is the end of one holding and the start of the next. The releasing and
receiving custodians are the two holdings' custodians, so no separate transfer class is
needed. A form's two signatures are the two `Custody` records.

## Checks (SHACL, warnings)

1. A `Custody` with no `custodian`, `custodyOf` or `validFrom`.
2. A custodian that isn't a Person or Organization, such as an `AIAgent` or a piece of
   software. A system can be where an item is held (`heldAt`), but it isn't answerable for it.
3. Holdings of one chain that overlap, or leave a gap between one `validUntil` and the next
   `validFrom`, when the chain is judged `intact`.
4. Two holdings of one digital item whose `verifiedHash` values differ, when the chain is
   judged `intact`.
5. A `ChainOfCustody` whose holdings aren't all of its item.

## Example: an SBOM imported into an investigation

```turtle
ex:inv a stonework:Investigation ;
    stonework:collects ex:sbom-file .

ex:sbom-file a stonework:File ;
    stonework:fileName "sbom-billing-api.json" ;
    stonework:hasHash ex:sbom-file-sha256 .

ex:sbom-file-sha256 a stonework:Hash ;
    stonework:hashAlgorithm "SHA-256" ;
    stonework:hashValue "637a8ee6…" .

ex:sbom a stonework:SoftwareBillOfMaterials ;
    stonework:bomFormat "CycloneDX" ;
    stonework:readFrom ex:sbom-file .

ex:held-1 a stonework:Custody ;
    stonework:custodyOf ex:sbom-file ;
    stonework:custodian ex:analyst ;            # a stonework:Person
    stonework:heldAt ex:case-evidence-store ;   # a stonework:Infrastructure
    stonework:validFrom "2026-12-30T16:47:00Z"^^xsd:dateTime ;
    stonework:verifiedHash ex:sbom-file-sha256 ;
    stonework:hasCustodyPurpose stonework:custodyPurposeAnalysis .

ex:chain a stonework:ChainOfCustody ;
    stonework:chainOfCustodyOf ex:sbom-file ;
    stonework:hasCustody ex:held-1 ;
    stonework:hasCustodyIntegrity stonework:custodyIntegrityIntact .
```

## Example: a seized laptop

The same terms carry a physical chain. A laptop is collected by an officer, logged into an
evidence room, then checked out to a forensic examiner, who images it. That's three
`Custody` records: the officer for `collection`, the evidence clerk for `storage`, held at
the evidence room, and the examiner for `analysis`. The disk image is derived from the
laptop. It has a chain of its own, starting with the examiner's custody of it, and its
`verifiedHash` is the image's hash.

## Settled (2026-12-30)

1. **`ChainOfCustody` is a `QualifiedAssertion`:** a judgment with provenance and a time.
2. **`CustodyPurpose` is a category scheme,** with `handlingNote` for whatever it doesn't
   cover.
3. **`readFrom`** stays, as named and shaped above.
4. **Custody keeps number 31; findings take number 37.**

## Open

5. **Does this match real custody records?** Keven's question from November: whether these
   fields are what a law-enforcement or corporate chain-of-custody form records. Open
   until he answers. Nothing is built before then.
