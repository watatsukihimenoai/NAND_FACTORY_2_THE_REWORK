# NAND Factory 2.0 — Known Issues and Limitations

Record confirmed bugs, current limitations, and temporary workarounds here. Do not use this file as a general idea list; put future features in `ROADMAP.md`.

## Status definitions

- **Open:** Confirmed and unresolved.
- **Investigating:** Cause or scope is being examined.
- **Workaround:** A temporary workaround exists.
- **Resolved:** Fixed and verified; retain the record for history.

## Current entries

No confirmed implementation bugs have been recorded yet.

## Design limitations to resolve before the relevant milestone

These are open design questions, not confirmed software defects:

| Topic | Current limitation / question | Needed by |
|---|---|---|
| Feedback simulation | Evaluation and stable-state rules are not yet defined. | Stateful simulation |
| Signal uncertainty | Behavior for unresolved or conflicting signals is undecided. | Simulation |
| Version upgrades | Exact migration and compatibility workflow is not defined. | Packet library |
| Missing dependencies | Pending status is agreed, but recovery and UI behavior are not defined. | Library |
| Simulation snapshots | Optional persistence format is undecided. | Project persistence / simulation |

## Issue template

### [ISSUE-ID] Short description

- **Status:** Open
- **Discovered:** YYYY-MM-DD
- **Affected area:** Module or behavior
- **Expected behavior:**
- **Actual behavior:**
- **Reproduction steps:**
- **Workaround:**
- **Resolution / verification:**


## Packet definition implementation limitations

- `PacketDefinition` is a frozen dataclass, but its nested `Circuit` is mutable. `create_packet_definition` deep-copies the source circuit to create an isolated snapshot; consumers must treat published definitions as immutable.
- Boundary display labels are currently read from `Component.parameters["label"]`; there is not yet a UI or dedicated label-editing API.
- Persistent library storage is not implemented yet; packet definitions currently exist only in the in-memory manager.\n- Hierarchical simulation/flattening of nested packet instances is not implemented yet.\n- Packet definitions contain a mutable nested Circuit; manager deep-copy boundaries reduce accidental mutation but do not provide recursive immutability.
