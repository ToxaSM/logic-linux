import itertools
import tempfile
import unittest
from collections import deque
from pathlib import Path

from logic_linux.core import Circuit, Game, GATES, Node, Simulator, Wire, read_legacy

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def gate_circuit(kind):
    inputs, outputs = GATES[kind][1:]
    nodes = [Node(f"s{i}", "switch", 0, i*50) for i in range(inputs)]
    nodes += [Node("gate", kind, 100, 50)]
    nodes += [Node(f"o{i}", "output", 250, i*50) for i in range(outputs)]
    wires = [Wire(f"s{i}", 0, "gate", i) for i in range(inputs)]
    wires += [Wire("gate", i, f"o{i}", 0) for i in range(outputs)]
    return Circuit(nodes, wires)


class SimulationTests(unittest.TestCase):
    def test_all_combinational_truth_tables(self):
        funcs = {
            "not": lambda a: (not a,), "and": lambda a,b: (a and b,),
            "or": lambda a,b: (a or b,), "xor": lambda a,b: (a != b,),
            "nand": lambda a,b: (not (a and b),), "nor": lambda a,b: (not (a or b),),
            "imp": lambda a,b: (not a or b,), "eq": lambda a,b: (a == b,),
            "half": lambda a,b: (a != b, a and b),
            "full": lambda a,b,c: ((a+b+c) % 2 == 1, a+b+c >= 2),
        }
        for kind, func in funcs.items():
            for bits in itertools.product((False, True), repeat=GATES[kind][1]):
                with self.subTest(kind=kind, bits=bits):
                    sim = Simulator(gate_circuit(kind))
                    sim.switches.update({f"s{i}": v for i,v in enumerate(bits)})
                    sim.evaluate()
                    self.assertTrue(sim.stable)
                    self.assertEqual(sim.outputs(), list(func(*bits)))

    def test_rs_memory_and_forbidden_state(self):
        sim = Simulator(gate_circuit("rs"))
        for bits, expected in [((1,0), [True,False]), ((0,0), [True,False]),
                               ((0,1), [False,True]), ((0,0), [False,True])]:
            sim.switches.update(zip(("s0", "s1"), bits))
            sim.evaluate()
            self.assertEqual(sim.outputs(), expected)
        sim.switches.update(s0=True, s1=True)
        sim.evaluate()
        self.assertEqual(sim.invalid_rs, {"gate"})

    def test_oscillation_is_reported(self):
        c = Circuit([Node("n", "not", 0, 0)], [Wire("n", 0, "n", 0)])
        self.assertFalse(Simulator(c).stable)

    def test_wire_order_does_not_change_combinational_result(self):
        c = Circuit.load(EXAMPLES / "level9.ls")
        expected = Simulator(c).outputs()
        c.nodes.reverse()
        c.wires.reverse()
        self.assertEqual(Simulator(c).outputs(), expected)

    def test_json_roundtrip_and_reject_duplicate_driver(self):
        c = Circuit.load(EXAMPLES / "level6.ls")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "схема.json"
            c.save(path)
            restored = Circuit.load(path)
            self.assertEqual(Simulator(c).outputs(), Simulator(restored).outputs())
            self.assertEqual(len(c.wires), len(restored.wires))
        c.wires.append(c.wires[0])
        with self.assertRaises(ValueError):
            c.validate()

    def test_legacy_errors_are_readable(self):
        with self.assertRaisesRegex(ValueError, "Строка 1"):
            read_legacy("g missing")
        with self.assertRaisesRegex(ValueError, "Строка 2"):
            read_legacy("s 0 0 s1\n@ a unknown")

    def test_all_supplied_circuits_settle_for_every_input(self):
        for path in EXAMPLES.glob("*.ls"):
            c = Circuit.load(path)
            switches = [n.id for n in c.of_kind("switch")]
            for bits in itertools.product((False, True), repeat=len(switches)):
                sim = Simulator(c)
                sim.switches.update(zip(switches, bits))
                sim.evaluate()
                self.assertTrue(sim.stable, (path.name, bits))

    def test_both_legacy_feedback_latches_remember(self):
        # The cross-coupled NAND example has active-low inputs; NOR has active-high.
        for filename, set_bits, hold, reset_bits in [
            ("triggerand.ls", (0,1), (1,1), (1,0)),
            ("triggeror.ls", (1,0), (0,0), (0,1)),
        ]:
            c = Circuit.load(EXAMPLES / filename)
            sim = Simulator(c)
            keys = [n.id for n in c.of_kind("switch")]
            states = []
            for bits in [set_bits, hold, reset_bits, hold]:
                sim.switches.update(zip(keys, bits))
                sim.evaluate()
                self.assertTrue(sim.stable)
                states.append(sim.outputs())
            self.assertEqual(states[0], states[1])
            self.assertEqual(states[2], states[3])
            self.assertNotEqual(states[0], states[2])


class GameTests(unittest.TestCase):
    def test_must_not_skip_a_platform(self):
        g = Game(launched=True)
        self.assertTrue(g.needs_fall([False, True]))
        self.assertEqual(g.land([False, True]), "broken")
        self.assertEqual(g.lives, 4)
        self.assertFalse(g.launched)

    def test_successful_two_platform_descent(self):
        g = Game(launched=True)
        self.assertEqual(g.land([True, False]), "landed")
        self.assertFalse(g.needs_fall([True, True]))
        self.assertTrue(g.needs_fall([False, True]))
        self.assertEqual(g.land([False, True]), "landed")
        self.assertTrue(g.needs_fall([False, False]))
        self.assertEqual(g.land([False, False]), "complete")
        self.assertEqual(g.score, 120)
        self.assertEqual(g.lives, 5)
        self.assertFalse(g.needs_fall([False, False]))

    def test_all_ten_levels_have_a_safe_solution_with_single_switch_clicks(self):
        for level in range(1, 11):
            c = Circuit.load(EXAMPLES / f"level{level}.ls")
            keys = [n.id for n in c.of_kind("switch")]
            states = {}
            for mask in range(1 << len(keys)):
                sim = Simulator(c)
                sim.switches.update({key: bool(mask & (1 << i)) for i,key in enumerate(keys)})
                sim.evaluate()
                states[mask] = sim.outputs()
            # Start ledge lets the player prepare any reachable input configuration.
            pending = deque([(-1, 0)])
            visited = set(pending)
            solved = False
            while pending:
                pos, mask = pending.popleft()
                out = states[mask]
                if pos == len(out):
                    solved = True
                    break
                neighbors = []
                if pos == -1 and out[0]:
                    neighbors.append((0, mask))
                if pos == -1:
                    neighbors += [(-1, mask ^ (1 << i)) for i in range(len(keys))]
                else:
                    for i in range(len(keys)):
                        nxt = mask ^ (1 << i)
                        if states[nxt][pos]:
                            neighbors.append((pos, nxt))
                        elif pos+1 == len(out) or states[nxt][pos+1]:
                            neighbors.append((pos+1, nxt))
                for item in neighbors:
                    if item not in visited:
                        visited.add(item)
                        pending.append(item)
            self.assertTrue(solved, f"Уровень {level} непроходим")


if __name__ == "__main__":
    unittest.main()
