# Design: the versions a vulnerability affects

*Proposed 2026-12-23 as proposal 33; in the ontology since 0.22.0, with the CVE module
0.3.0. The CTI Encyclopedia doesn't write these terms yet.*

## The gap

`stonework:affected` relates a vulnerability to one product version. NVD rarely lists
versions one by one. It names a product with a wildcard version and bounds:
`cpe:2.3:a:lighttpd:lighttpd:*:*:*:*:*:*:*:*`, up to but excluding 1.4.16. STONEWORK had no
term for the bounds, so the Encyclopedia kept only the wildcard and linked the CVE to the
`stonework:Product` with `stonework:affected`:

- **The bounds were lost.** A 2007 lighttpd CVE that ends at 1.4.16 reads as affecting
  1.4.58, released in 2020. For two web servers on a home network, 30 of the 31 CVEs
  listed were of this kind, many of them for versions long gone.
- **It broke the ontology's own range.** `stonework:affected` ranges over
  `stonework:VersionedProduct`, which is disjoint from `stonework:Product`.

## The terms

| Term | Kind | |
|---|---|---|
| `stonework:VersionRange` | class ⊑ `CyberEntity` | A span of one product's versions |
| `stonework:affectedVersionRange` | Vulnerability → VersionRange | A span the vulnerability affects |
| `stonework:rangeOf` | VersionRange → Product, functional | The product whose versions it spans |
| `stonework:versionStartIncluding` | string, functional | The first version in it |
| `stonework:versionStartExcluding` | string, functional | It starts after this one |
| `stonework:versionEndIncluding` | string, functional | The last version in it |
| `stonework:versionEndExcluding` | string, functional | It ends before this one |
| `stonework:matchCriteria` | string, functional | The source's full CPE match string |

The bounds take NVD's names, so an ingest copies them field for field. The class isn't
called *Affected*VersionRange: the CVE List also states ranges that are unaffected, so being
affected belongs to the link from the vulnerability, not to the range.

    ctienc:_Vulnerability_CVE-2007-3946
        stonework:affectedVersionRange [
            a stonework:VersionRange ;
            stonework:rangeOf ctienc:_Product_lighttpd_lighttpd ;
            stonework:matchCriteria "cpe:2.3:a:lighttpd:lighttpd:*:*:*:*:*:*:*:*" ;
            stonework:versionEndExcluding "1.4.16"
        ] .

## Decisions

1. **Every version is a range with no bounds.** When a source names a product with no
   version and no bounds, the vulnerability affects every version it knows of: a
   `VersionRange` with only `rangeOf`. `stonework:affected` then always means a specific
   version, and nothing links a vulnerability to a `Product` with it.
2. **Bounds are strings, ordered as their source orders them.** Versions don't share one
   ordering (`1.4.58`, `8.2p1`, `2024.1-rc2`). STONEWORK records them as given and doesn't
   say how they compare; whether an installed version lies in a range is worked out by the
   consumer (for NVD: segment by segment, numerically where both segments are numbers), not
   asserted.
3. **The match string is kept.** A wildcard version can come with other fields fixed
   (`…:*:*:*:*:*:node.js:*:*`, the Node.js build only). `matchCriteria` keeps them, so a
   consumer can narrow the range further.
4. **Configurations are out of scope.** NVD's "vulnerable only when running on X" (an AND
   of match nodes) isn't represented, as it wasn't before.
5. **The CVE module aligns with it.** `cve:VersionRange` ⊑ `stonework:VersionRange`, and
   `cve:greaterEqual`, `cve:greaterThan`, `cve:lessEqual` and `cve:lessThan` are
   subproperties of the four STONEWORK bounds, so the ranges the CVE List states are
   visible in STONEWORK's terms too. `cve:version` isn't aligned: in CVE JSON 5 it is a
   range's start when `lessThan` or `lessThanOrEqual` is present and a single version
   otherwise, which a subproperty can't say.

## Shapes

`VersionRangeShape`: at most one product, and it is a `Product`; each bound and the match
string one plain string; not both lower bounds, and (`VersionRangeUpperBoundShape`) not both
upper ones. A range that names no product is a warning: the CVE List's ranges name theirs
only as text. `AffectedVersionRangeShape`: what `affectedVersionRange` names is a
`VersionRange`.

## Using it

The Encyclopedia's loader writes one range for each vulnerable match NVD gives with a
wildcard version, with the bounds it gives, and stops writing `stonework:affected` to a
`Product`. A consumer that listed a product's CVEs through `stonework:versionOf` and
`stonework:affected` reads the ranges of that product instead, and classifies each one
against the installed version: within it, outside it (not affected), or a range with no
bounds (every version, as the source says).
