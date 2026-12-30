# Design: device types, and ATT&CK for ICS's assets

*Proposed and agreed 2026-12-29 as proposal 36 (#132); in categories 0.11.0, with core
0.24.1 and the ATT&CK module 0.2.0.*

## The gap

ATT&CK for ICS has a concept Enterprise doesn't: **assets** (STIX `x-mitre-asset`, IDs
A0001 to A0018), such as a programmable logic controller, a human-machine interface or a
data historian. ICS techniques target them. The ATT&CK module declared `attack:Asset` with
no STONEWORK parent ("OPEN: no general STONEWORK asset class exists yet").

An ATT&CK asset is a **kind** of device: A0003 is PLCs in general, not a PLC. So it isn't a
`PhysicalArtifact`, and it isn't `stonework:Actuator` either, which is a class of particular
devices that act on a physical process (Jeff's suggestion on the issue). Only about a third
of the 18 assets act on a process at all: the HMI, the historian, the servers, the jump host
and the network devices don't.

## The terms

| Term | | |
|---|---|---|
| `stonework:DeviceType` | Category, `deviceTypeScheme` | A kind of device or system, by the role it plays in an environment |
| `stonework:hasDeviceType` | Infrastructure or PhysicalArtifact → DeviceType | Not functional: a workstation can also be the HMI, a firewall the VPN server |
| 18 concepts | `deviceTypeWorkstation` … `deviceTypePAC` | One per ATT&CK ICS asset, worded generally; each `rdfs:seeAlso` ATT&CK's page for its asset |

The concepts: workstation (A0001), HMI (A0002), PLC (A0003), RTU (A0004), IED (A0005), data
historian (A0006), control server (A0007), application server (A0008), data gateway
(A0009), safety controller (A0010), VPN server (A0011), jump host (A0012), field I/O
(A0013), router (A0014), switch (A0015), firewall (A0016), DCS controller (A0017) and PAC
(A0018), from ATT&CK v20.2.

**Class and type are complementary.** The class says what a particular device is, the type
what kind: a PLC on a pump is an `Actuator`, usually a `Host` too, with `hasDeviceType` PLC.
The scope notes of `Actuator` and `PhysicalArtifact` say so.

**Why "device type".** It's the field OT asset inventories (Claroty, Nozomi, Dragos and the
like) report, with these same values, so an OT inventory lands on STONEWORK terms. "Asset"
already means more in STONEWORK: `affectsAsset` covers data assets too.

**Alignment.**

- `attack:Asset` ⊑ `stonework:DeviceType`: an ATT&CK asset is itself a device type. Each
  STONEWORK concept cites ATT&CK's page for its asset (`rdfs:seeAlso`), the URL the asset's
  STIX object gives, so the interpretation step can link an asset to its concept by
  `skos:exactMatch`.
  Under reasoning, the ATT&CK assets are then in `deviceTypeScheme` too (0.11.1 says so).
  That is intended: data typed with an ATT&CK asset passes the device-type check. A tool
  listing the scheme for people to choose from should show STONEWORK's own concepts.
- `stonework:InfrastructureType` (from STIX's vocabulary) overlaps on three:
  `deviceTypeFirewall` and `deviceTypeWorkstation` are a `skos:closeMatch` of their
  infrastructure types, and `deviceTypeRouter` and `deviceTypeSwitch` of
  `infraTypeRoutersSwitches`. Each scheme keeps its purpose: an infrastructure type is a
  role in an operation, a device type a kind of device.
- `stonework:ProductType` is unchanged: it classifies product lines by CPE part (hardware,
  firmware, application), a different axis.
- An ICS technique targeting a kind of device is `stonework:targets`, whose domain and range
  are deliberately unset. No new property.
- EMB3D's device properties stay in its module: they're qualities of a device (a debug
  port, a network stack), not kinds of device.

## Example

```turtle
ex:pump-3-plc a stonework:Actuator , stonework:Host ;
    stonework:hasDeviceType stonework:deviceTypePLC .

ex:eng-ws-1 a stonework:Host ;
    stonework:hasDeviceType stonework:deviceTypeWorkstation , stonework:deviceTypeHMI .
```

## Shapes

`HasDeviceTypeShape`: a device's type is a `DeviceType`, not another vocabulary's concept
(fixture `shacl-invalid-device-type.ttl`; a valid PLC in `shacl-valid.ttl`).
