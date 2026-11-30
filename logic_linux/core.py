"""Circuit model, legacy .ls reader, simulation, and game rules (no GUI)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path


# label, input count, output count
GATES = {
    "switch": ("Вход", 0, 1), "output": ("Выход", 1, 0),
    "not": ("НЕ", 1, 1), "and": ("И", 2, 1), "or": ("ИЛИ", 2, 1),
    "xor": ("XOR", 2, 1), "nand": ("И-НЕ", 2, 1),
    "nor": ("ИЛИ-НЕ", 2, 1), "imp": ("→", 2, 1),
    "eq": ("↔", 2, 1), "half": ("½ Σ", 2, 2),
    "full": ("Σ", 3, 2), "rs": ("RS", 2, 2),
}


@dataclass
class Node:
    id: str
    kind: str
    x: float
    y: float
    label: str = ""

    def pin(self, index: int, output: bool = False) -> tuple[float, float]:
        count = GATES[self.kind][2 if output else 1]
        if not 0 <= index < count:
            raise ValueError(f"Нет контакта {index + 1} у {self.id}")
        return self.x + (60 if output else 0), self.y + index * 26


@dataclass
class Wire:
    source: str
    port: int
    target: str
    pin: int
    points: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class Circuit:
    nodes: list[Node] = field(default_factory=list)
    wires: list[Wire] = field(default_factory=list)
    title: str = "Новая схема"

    def node(self, key: str) -> Node:
        return next(n for n in self.nodes if n.id == key)

    def of_kind(self, kind: str) -> list[Node]:
        return sorted((n for n in self.nodes if n.kind == kind), key=lambda n: (n.y, n.x))

    def validate(self) -> None:
        if len(self.nodes) > 500 or len(self.wires) > 2000:
            raise ValueError("Слишком большая схема (максимум 500 элементов / 2000 проводов)")
        ids = [n.id for n in self.nodes]
        if len(set(ids)) != len(ids):
            raise ValueError("Имена элементов должны быть уникальными")
        import math
        for n in self.nodes:
            if n.kind not in GATES:
                raise ValueError(f"Неизвестный элемент: {n.kind}")
            if not all(isinstance(v, (int, float)) and math.isfinite(v) and abs(v) <= 100000
                       for v in (n.x, n.y)):
                raise ValueError("Некорректные координаты элемента")
        occupied = set()
        for w in self.wires:
            try:
                self.node(w.source).pin(w.port, True)
                self.node(w.target).pin(w.pin)
            except (StopIteration, ValueError) as exc:
                raise ValueError("Провод ссылается на отсутствующий контакт") from exc
            if (w.target, w.pin) in occupied:
                raise ValueError("К одному входу подключены несколько проводов")
            occupied.add((w.target, w.pin))
            for point in w.points:
                if len(point) != 2 or not all(isinstance(v, (int, float)) and math.isfinite(v)
                                             and abs(v) <= 100000 for v in point):
                    raise ValueError("Некорректные координаты провода")

    def save(self, path: Path) -> None:
        self.validate()
        path.write_text(json.dumps({"format": "logic-linux", "version": 1,
                                    "title": self.title,
                                    "nodes": [asdict(n) for n in self.nodes],
                                    "wires": [asdict(w) for w in self.wires]},
                                   ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> Circuit:
        if path.stat().st_size > 2_000_000:
            raise ValueError("Файл слишком большой (максимум 2 МБ)")
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1251")
        if path.suffix.lower() == ".ls":
            return read_legacy(text, path.stem)
        data = json.loads(text)
        if not isinstance(data, dict) or data.get("format") != "logic-linux" or data.get("version") != 1:
            raise ValueError("Неизвестный формат схемы")
        circuit = cls([Node(**n) for n in data["nodes"]],
                      [Wire(**w) for w in data["wires"]], str(data.get("title", path.stem)))
        circuit.validate()
        return circuit


def read_legacy(text: str, title: str = "Схема .ls") -> Circuit:
    """Read the turtle-style .ls commands shipped with Polyakov's trainer.

    @ creates a gate at the current input pin; # connects to another input;
    $ resumes at a gate output; j/g save and restore a branch point.
    """
    circuit = Circuit(title=title)
    junctions = {}
    x, y = 0.0, 0.0
    source = None
    points = []
    aliases = {"impl": "imp", "equ": "eq", "equiv": "eq",
               "ha": "half", "fa": "full", "trigger": "rs"}

    def connect(target, pin):
        if source is None:
            raise ValueError("У провода нет источника")
        circuit.wires.append(Wire(source[0], source[1], target, pin, list(points)))

    for line_number, line in enumerate(text.splitlines(), 1):
        parts = line.split()
        if not parts or parts[0].startswith(";"):
            continue
        cmd, *args = parts
        try:
            if cmd == "s":
                x, y = float(args[0]) + 45, float(args[1]) + 65
                key = args[2]
                circuit.nodes.append(Node(key, "switch", x - 60, y, key))
                source, points = (key, 0), [(x, y)]
            elif cmd in ("r", "l", "u", "d"):
                amount = float(args[0])
                x += amount * ({"r": 1, "l": -1}.get(cmd, 0))
                y += amount * ({"d": 1, "u": -1}.get(cmd, 0))
                points.append((x, y))
            elif cmd == "@":
                key, kind = args[:2]
                kind = aliases.get(kind.lower(), kind.lower())
                pin = int(args[2]) - 1 if len(args) > 2 else 0
                node = Node(key, kind, x, y - 26 * pin)
                node.pin(pin)
                circuit.nodes.append(node)
                connect(key, pin)
                x, y = node.pin(0, True)
                source, points = (key, 0), [(x, y)]
            elif cmd == "#":
                pin = int(args[1]) - 1 if len(args) > 1 else 0
                x, y = circuit.node(args[0]).pin(pin)
                points.append((x, y))
                connect(args[0], pin)
            elif cmd == "$":
                port = int(args[1]) - 1 if len(args) > 1 else 0
                x, y = circuit.node(args[0]).pin(port, True)
                source, points = (args[0], port), [(x, y)]
            elif cmd == "j":
                junctions[args[0]] = (x, y, source, list(points))
            elif cmd == "g":
                x, y, source, saved = junctions[args[0]]
                points = list(saved)
            elif cmd == "t":
                key = args[0]
                circuit.nodes.append(Node(key, "output", x, y, key))
                connect(key, 0)
            else:
                raise ValueError(f"Неизвестная команда {cmd}")
        except (ValueError, IndexError, KeyError, StopIteration) as exc:
            raise ValueError(f"Строка {line_number}: {line}: {exc}") from exc
    circuit.validate()
    return circuit


class Simulator:
    def __init__(self, circuit: Circuit):
        self.circuit = circuit
        self.switches = {n.id: False for n in circuit.of_kind("switch")}
        self.values = {(n.id, p): False for n in circuit.nodes for p in range(GATES[n.kind][2])}
        self.inputs = {}
        self.stable = True
        self.invalid_rs = set()
        self.evaluate()

    def toggle(self, key: str):
        self.switches[key] = not self.switches[key]
        self.evaluate()

    def evaluate(self):
        incoming = {(w.target, w.pin): (w.source, w.port) for w in self.circuit.wires}
        self.invalid_rs = set()
        # In-place propagation preserves feedback memory. The limit catches oscillators.
        for _ in range(max(32, len(self.circuit.nodes) * 4)):
            before = self.values.copy()
            for n in self.circuit.nodes:
                bits = [self.values.get(incoming.get((n.id, i)), False)
                        for i in range(GATES[n.kind][1])]
                k = n.kind
                a = bits[0] if bits else False
                b = bits[1] if len(bits) > 1 else False
                if k == "switch": result = [self.switches[n.id]]
                elif k == "output": result = []
                elif k == "not": result = [not a]
                elif k == "and": result = [a and b]
                elif k == "or": result = [a or b]
                elif k == "xor": result = [a != b]
                elif k == "nand": result = [not (a and b)]
                elif k == "nor": result = [not (a or b)]
                elif k == "imp": result = [not a or b]
                elif k == "eq": result = [a == b]
                elif k == "half": result = [a != b, a and b]
                elif k == "full":
                    total = sum(bits)
                    result = [bool(total % 2), total >= 2]
                elif k == "rs":
                    if a and b:
                        self.invalid_rs.add(n.id)
                        result = [False, False]
                    else:
                        q = a or (not b and self.values[(n.id, 0)])
                        result = [q, not q]
                for p, value in enumerate(result):
                    self.values[n.id, p] = bool(value)
            if before == self.values:
                self.stable = True
                break
        else:
            self.stable = False
        self.inputs = {(n.id, i): self.values.get(incoming.get((n.id, i)), False)
                       for n in self.circuit.nodes for i in range(GATES[n.kind][1])}

    def outputs(self) -> list[bool]:
        return [self.inputs[n.id, 0] for n in self.circuit.of_kind("output")]


@dataclass
class Game:
    """A fall spans exactly one platform. Intermediate missing platforms cost a life."""
    lives: int = 5
    score: int = 0
    level: int = 0
    position: int = -1  # -1: fixed starting ledge, N: fixed finish
    launched: bool = False
    finished: bool = False

    def reset_level(self):
        self.position, self.launched, self.finished = -1, False, False

    def needs_fall(self, outputs: list[bool]) -> bool:
        return (self.launched and not self.finished and self.lives > 0
                and (self.position == -1 or not outputs[self.position]))

    def land(self, outputs: list[bool]) -> str:
        target = self.position + 1
        if target == len(outputs):
            self.position = target
            self.finished = True
            self.score += 100
            return "complete"
        if not outputs[target]:
            self.lives -= 1
            self.score = max(0, self.score - 25)
            self.reset_level()
            return "broken"
        self.position = target
        self.score += 10
        return "landed"
