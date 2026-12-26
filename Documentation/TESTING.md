# NAND Factory 2.0 — Testing Strategy

**Status:** Active
**Last updated:** 2026-12-26

Automated tests cover the core circuit model, packet definitions, packet management, persistence, simulation, and related behavior.

Graphical behavior is additionally verified through manual application testing.

## 1. Purpose

Tests are evidence that each milestone works.

A milestone is not complete merely because code runs or a feature appears to work manually.

The core must be testable without launching the graphical interface.

## 2. Testing principles

- Test core behavior independently of the UI.
- Prefer small unit tests for individual domain rules.
- Add integration tests when multiple systems interact.
- Test invalid inputs and failure cases, not only successful paths.
- Test serialization with round trips.
- Keep regression tests for every fixed bug.
- Make tests deterministic.
- Avoid depending on timing or GUI interaction unless specifically testing those behaviors.
- Run the complete test suite after each implementation milestone.

## 3. Running the tests

From the `NAND_Factory/` directory:

```bash
python -m unittest discover -s tests -v
```

4. Automated test coverage
4.1 Core model
Tests should cover:
- Creating a circuit.
- Adding INPUT, NAND, and OUTPUT components.
- Stable component identities.
- Primitive port lookup.
- Packet-aware port lookup.
- Connecting compatible ports.
- Allowing one output to drive multiple inputs.
- Rejecting multiple drivers on one input.
- Rejecting input-to-input connections.
- Rejecting output-to-output connections.
- Rejecting invalid or nonexistent endpoints.
- Preserving stable port identities independently of labels.
- Allowing structurally valid feedback connections.
4.2 Component rotation and orientation
Tests should cover:
- Default component rotation.
- Rotation normalization.
- Rotation by 90-degree increments.
- Rotating port sides.
- Opposite-side calculations.
- Default INPUT boundary orientation.
- Default OUTPUT boundary orientation.
- Public interface side derived from boundary component rotation.
- Component rotation serialization and restoration.
- Interface side serialization and restoration.
- Backward-compatible defaults for older stored data.
4.3 NAND simulation
Verify the NAND truth table:
A	B	NAND
0	0	1
0	1	1
1	0	1
1	1	0
Also test:
- Unknown input propagation.
- INPUT behavior.
- OUTPUT observation.
- Connected input-to-NAND-to-output circuits.
- Topological evaluation.
- Detection of unsupported combinational loops.
- Simulation state signal lookup.
- Component output value tracking.
4.4 Packet definitions
Tests should cover:
- Creating a packet definition from a circuit.
- Snapshotting the source circuit.
- Generating a public interface from every INPUT boundary.
- Generating a public interface from every OUTPUT boundary.
- Mapping public interface ports to internal boundary ports.
- Preserving stable boundary-derived port IDs.
- Preserving public interface labels.
- Allowing duplicate public labels.
- Preserving interface orientation.
- Extracting exact packet dependencies.
- Rejecting invalid interface mappings.
- Ensuring source circuit edits do not alter an already-created snapshot.
4.5 Packet manager
Tests should cover:
- Registering a definition.
- Exact-version lookup.
- Latest-version lookup.
- Sequential version creation.
- Rejecting invalid version sequences.
- Rejecting missing exact dependencies.
- Rejecting circular packet dependencies.
- Calculating dependency height.
- Validating dependency height.
- Preserving manager-owned snapshots through deep-copy boundaries.
4.6 Packet storage
Tests should cover:
- Saving one definition version to its own JSON file.
- Loading a stored definition.
- Preserving definition ID and version.
- Preserving component IDs and types.
- Preserving component positions and rotations.
- Preserving packet references.
- Preserving circuit connections.
- Preserving packet public interface labels and sides.
- Refusing accidental overwrite of an existing definition version.
- Atomic save behavior.
- Loading multiple definitions.
- Dependency-height-based load ordering.
- Reporting missing dependencies.
- Reporting malformed files.
- Reporting pending definitions.
- Handling older data with default rotation and orientation values.
4.7 Hierarchical packet composition
Integration tests should cover actual connected circuits:
- NOT implemented with one NAND whose two inputs share the same INPUT signal.
- AND implemented using a NAND followed by a NOT packet instance.
- OR implemented using two NOT packet instances followed by a NAND.
- A combined parent packet containing AND and OR packet instances.
- Exact dependency references.
- Dependency heights across nested packet levels.
- Packet interface lookup through exact definition versions.
- Preservation of older definition versions when a newer version is registered.
- Existing dependencies remaining pinned to their original versions.
4.8 Hierarchical simulation
Tests should cover:
- Creating a packet from a NAND-based circuit.
- Instantiating that packet in another circuit.
- Resolving the exact referenced definition version.
- Propagating inputs into the nested circuit.
- Propagating nested outputs back to the parent.
- Supporting multiple levels of nested packets.
- Preserving independent runtime state for separate instances.
- Detecting missing packet references during evaluation.
4.9 Project persistence
When implemented, tests should cover:
- Saving a circuit.
- Loading a circuit.
- Reconstructing component instances.
- Reconstructing connections.
- Preserving packet references.
- Preserving component rotation and presentation properties.
- Rejecting unsupported format versions.
- Rejecting malformed data.
- Verifying simulation behavior before and after loading is equivalent.
4.10 Stateful behavior
Future tests should cover:
- Separate instances having independent state.
- Latch retention.
- Reset behavior.
- Stable-state feedback evaluation.
- Unresolved or oscillating feedback behavior according to the simulation rules eventually selected.
- Project reopening resetting runtime state by default.
- Optional simulation snapshot restoration.
5. Manual graphical testing
The graphical interface requires manual verification in addition to automated tests.
5.1 Component interactions
Verify:
- Components can be placed.
- Components can be selected.
- Components can be deleted.
- Deleting a component removes attached wires.
- Deleting a component does not delete its packet definition.
5.2 Connections
Verify:
- Dragging from an output dot begins a connection.
- A temporary wire follows the cursor.
- Releasing on a valid input creates a connection.
- Releasing on an invalid target does not create a connection.
- Output-to-output connections are rejected.
- Input-to-input connections are rejected.
- Multiple wires cannot drive the same input.
- One output can drive multiple inputs.
- Existing wires can be disconnected.
5.3 Simulation visualization
Verify:
- INPUT values update correctly.
- NAND outputs update correctly.
- OUTPUT components display the observed value.
- Active signals are visually distinguishable from inactive signals.
- Wire visualization updates with simulation changes.
- Nested packet signals propagate correctly.
5.4 Packet workflow
Verify:
- A circuit can be saved as a packet.
- The packet is written to the library.
- The packet is available after application restart.
- Nested packet references remain exact.
- Saving a new version does not overwrite an older version.
- The packet's public interface reflects its INPUT/OUTPUT boundary components.
- Boundary component rotation affects the public packet interface orientation.
5.5 Future editor interaction tests
When implemented, verify:
- Q and E rotate the selected component in opposite directions.
- On-canvas rotation controls work.
- Port positions rotate with their component.
- Wires remain attached to the correct ports.
- Custom labels do not alter component identity.
- Right-click properties open and close correctly.
- Component geometry adapts to label and port count.
- Ports distribute evenly on each side.
- Camera panning and zooming preserve world coordinates.
- Shift snapping works for placement and movement.
- Placement preview matches actual component geometry.
6. Regression testing
Whenever a bug is fixed:
1. Reproduce the bug.
2. Add a test that fails before the fix when practical.
3. Implement the correction.
4. Run the focused test.
5. Run the complete test suite.
6. Manually verify the affected graphical behavior when applicable.
7. Milestone acceptance
A milestone is complete only when:
- Its agreed behavior is implemented.
- Relevant automated tests pass.
- Existing tests continue to pass.
- Manual graphical verification is completed where applicable.
- Documentation is updated.

