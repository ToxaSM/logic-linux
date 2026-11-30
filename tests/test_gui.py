"""Optional graphical smoke test: requires a display (or xvfb-run on Linux)."""
import tkinter as tk
import unittest
from types import SimpleNamespace

from logic_linux.app import App


class GuiTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = App(self.root)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_levels_editor_and_custom_game(self):
        a = self.app
        for i in range(10):
            a.game.level = i
            a.load_level()
            self.root.update_idletasks()
            self.assertTrue(a.canvas.find_all())
        a.set_mode("editor")
        old = len(a.circuit.nodes)
        a.add_node("xor")
        self.assertEqual(len(a.circuit.nodes), old+1)
        a.undo()
        self.assertEqual(len(a.circuit.nodes), old)
        a.add_node("half")
        a.delete_selected()
        self.assertEqual(len(a.circuit.nodes), old)
        a.play_custom()
        self.assertEqual(a.mode, "game")
        self.assertIsNotNone(a.custom_circuit)
        a.launch()
        for _ in range(18):
            a.tick()
        self.assertEqual(a.game.position, 0)
        a.new_game()
        self.assertIsNone(a.custom_circuit)
        self.assertEqual(a.game.level, 0)

    def test_editor_pins_connect_and_disconnect(self):
        a = self.app
        a.set_mode("editor")
        a.add_node("switch")
        source = a.circuit.node(a.selected)
        a.add_node("output")
        target = a.circuit.node(a.selected)

        def click_pin(node, output):
            x,y = a.xy(*node.pin(0, output))
            a.click(SimpleNamespace(x=x, y=y))

        click_pin(source, True)
        click_pin(target, False)
        self.assertEqual(a.circuit.wires[-1].source, source.id)
        self.assertEqual(a.circuit.wires[-1].target, target.id)
        x,y = a.xy(*target.pin(0))
        a.disconnect(SimpleNamespace(x=x, y=y))
        self.assertFalse(any(w.target == target.id for w in a.circuit.wires))


if __name__ == "__main__":
    unittest.main()
