import unittest

from core.simulation import SimulationState


class SimulationStateTests(unittest.TestCase):
    def test_state_starts_empty(self):
        state = SimulationState()
        self.assertEqual(state.signals, {})
        self.assertEqual(state.component_states, {})


if __name__ == "__main__":
    unittest.main()
