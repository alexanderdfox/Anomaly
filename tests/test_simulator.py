import unittest

from security_automata_app.models import SimulationConfig
from security_automata_app.simulator import SecurityAutomataSimulator


class SimulatorTests(unittest.TestCase):
    def test_ant_injection_detects_anomalies(self) -> None:
        cfg = SimulationConfig(steps=10, corrupt_every=5, injection_mode="ant", render_every=10)
        result = SecurityAutomataSimulator(cfg).run(quiet=True)
        self.assertGreaterEqual(result.total_injections, 2)
        self.assertGreaterEqual(result.total_anomalies_detected, 1)

    def test_random_mode_deterministic_with_seed(self) -> None:
        cfg = SimulationConfig(
            steps=12,
            corrupt_every=3,
            injection_mode="random",
            seed=99,
            render_every=12,
        )
        r1 = SecurityAutomataSimulator(cfg).run(quiet=True).to_dict()
        r2 = SecurityAutomataSimulator(cfg).run(quiet=True).to_dict()
        self.assertEqual(r1["injections"], r2["injections"])


if __name__ == "__main__":
    unittest.main()
