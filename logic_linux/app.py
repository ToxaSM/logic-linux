"""Tk desktop interface. All circuit calculations live in core.py."""
from __future__ import annotations

import copy
import itertools
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .core import Circuit, Game, GATES, Node, Simulator, Wire

ROOT = Path(__file__).resolve().parent.parent
BG, PANEL, INK, MUTED = "#101827", "#192538", "#edf4ff", "#9aacc5"
ON, OFF, ACCENT = "#5ce2ad", "#53657f", "#8caeff"


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.window_icon = tk.PhotoImage(master=root, file=str(Path(__file__).with_name("icon.png")))
        root.iconphoto(True, self.window_icon)
        root.title("Логика · тренажёр логических схем")
        root.geometry("1280x850")
        root.minsize(1000, 700)
        root.configure(bg=BG)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=("DejaVu Sans", 10))
        style.configure("TButton", font=("DejaVu Sans", 10), padding=(10, 7),
                        background=PANEL, foreground=INK, borderwidth=0)
        style.map("TButton", background=[("active", "#304768"), ("disabled", BG)],
                  foreground=[("disabled", OFF)])
        style.configure("TCombobox", padding=6)
        self.mode = "game"
        self.game = Game()
        self.selected = None
        self.pending = None
        self.drag = None
        self.undo_stack = []
        self.falling = None
        self.fall_frame = 0
        self.offset = (40, 30)
        self.scale = 1.0
        self.path = None
        self.custom_circuit = None
        self.levels = [ROOT / "examples" / f"level{i}.ls" for i in range(1, 11)]
        self.circuit = Circuit.load(self.levels[0])
        self.sim = Simulator(self.circuit)

        top = ttk.Frame(root, padding=(22, 16))
        top.pack(fill="x")
        ttk.Label(top, text="ЛОГИКА", font=("DejaVu Sans", 22, "bold")).pack(side="left")
        ttk.Label(top, text="   Лаборатория логических схем", foreground=MUTED).pack(side="left")
        ttk.Button(top, text="Справка", command=self.help).pack(side="right")
        ttk.Button(top, text="Таблица истинности", command=self.truth_table).pack(side="right", padx=8)
        modes = ttk.Frame(root, padding=(22, 0, 22, 12))
        modes.pack(fill="x")
        self.game_button = ttk.Button(modes, text="◈  Игра", command=lambda: self.set_mode("game"))
        self.game_button.pack(side="left")
        self.editor_button = ttk.Button(modes, text="✎  Конструктор", command=lambda: self.set_mode("editor"))
        self.editor_button.pack(side="left", padx=8)
        self.level_var = tk.StringVar(value="Уровень 1")
        self.level_box = ttk.Combobox(modes, textvariable=self.level_var, state="readonly", width=13,
                                     values=[f"Уровень {i}" for i in range(1, 11)])
        self.level_box.pack(side="left", padx=14)
        self.level_box.bind("<<ComboboxSelected>>", self.choose_level)
        self.stats = ttk.Label(modes, foreground=ON)
        self.stats.pack(side="right")

        self.game_bar = ttk.Frame(root, padding=(22, 0, 22, 12))
        self.game_bar.pack(fill="x")
        self.launch_button = ttk.Button(self.game_bar, text="▶  Пустить кристалл", command=self.launch)
        self.launch_button.pack(side="left")
        ttk.Button(self.game_bar, text="Повторить уровень", command=self.retry).pack(side="left", padx=8)
        self.next_button = ttk.Button(self.game_bar, text="Следующий уровень →", command=self.next_level)
        self.next_button.pack(side="left")
        ttk.Button(self.game_bar, text="Новая игра", command=self.new_game).pack(side="right")

        self.editor_bar = ttk.Frame(root, padding=(22, 0, 22, 12))
        for text, cmd in [("Новая схема", self.new_circuit), ("Открыть…", self.open_file),
                          ("Сохранить…", self.save_file), ("Отменить", self.undo),
                          ("Удалить", self.delete_selected), ("Сбросить сигналы", self.reset_signals)]:
            ttk.Button(self.editor_bar, text=text, command=cmd).pack(side="left", padx=(0, 6))
        ttk.Button(self.editor_bar, text="▶ Играть в схему", command=self.play_custom).pack(side="left")
        self.palette = ttk.Frame(root, padding=(22, 0, 22, 10))
        for kind, (label, _, _) in GATES.items():
            ttk.Button(self.palette, text=label, width=6,
                       command=lambda k=kind: self.add_node(k)).pack(side="left", padx=(0, 3))

        self.description = ttk.Label(root, padding=(24, 4, 24, 12), foreground=MUTED)
        self.description.pack(fill="x")
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=16)
        bottom = ttk.Frame(root, padding=(24, 12))
        bottom.pack(fill="x")
        self.status = ttk.Label(bottom, foreground=ON, wraplength=1000)
        self.status.pack(side="left", fill="x", expand=True)
        ttk.Label(bottom, text="0 — нет тока    1 — есть ток", foreground=MUTED).pack(side="right")
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<B1-Motion>", self.motion)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Button-3>", self.disconnect)
        root.bind("<Delete>", lambda e: self.delete_selected())
        root.bind("<Escape>", lambda e: self.cancel_connection())
        root.bind("<Control-z>", lambda e: self.undo())
        root.bind("<Control-s>", lambda e: self.save_file() if self.mode == "editor" else None)
        self.update_mode()
        self.say("Включите первую площадку и нажмите «Пустить кристалл».")
        root.after(40, self.tick)

    def say(self, text):
        self.status.configure(text=text)

    def update_mode(self):
        editor = self.mode == "editor"
        self.game_bar.pack_forget()
        self.editor_bar.pack_forget()
        self.palette.pack_forget()
        if editor:
            self.editor_bar.pack(fill="x", before=self.description)
            self.palette.pack(fill="x", before=self.description)
        else:
            self.game_bar.pack(fill="x", before=self.description)
        self.level_box.configure(state="disabled" if editor else "readonly")
        self.game_button.configure(state="normal" if editor else "disabled")
        self.editor_button.configure(state="disabled" if editor else "normal")
        self.description.configure(text=(
            "Добавьте элемент кнопкой. Перетаскивайте за корпус. Провод: выход справа → вход слева. "
            "Вход переключается щелчком по центру."
            if editor else
            "Щёлкайте по входам слева. Спускайте кристалл по одной площадке: включите следующую, затем уберите текущую."
        ))
        self.draw()

    def set_mode(self, mode):
        if mode == self.mode:
            return
        if mode == "editor":
            self.game_snapshot = (self.circuit, self.sim, self.game)
            self.circuit = copy.deepcopy(self.circuit)
            self.sim = Simulator(self.circuit)
            self.undo_stack = []
        else:
            if not messagebox.askyesno("Вернуться в игру", "Вернуться в игру? Несохранённые изменения конструктора будут потеряны."):
                return
            self.circuit, self.sim, self.game = self.game_snapshot
        self.mode = mode
        self.selected = self.pending = self.falling = None
        self.update_mode()
        self.say("Конструктор: неподключённые входы равны 0." if mode == "editor" else "Игра продолжена.")

    def load_level(self):
        self.circuit = (copy.deepcopy(self.custom_circuit) if self.custom_circuit is not None
                        else Circuit.load(self.levels[self.game.level]))
        self.sim = Simulator(self.circuit)
        self.game.reset_level()
        self.falling = None
        self.selected = self.pending = None
        self.level_var.set(f"Уровень {self.game.level + 1}")
        self.say("Подготовьте первую площадку. Кристалл ждёт на стартовой площадке.")
        self.draw()

    def choose_level(self, event=None):
        self.custom_circuit = None
        self.game = Game(level=self.level_box.current())
        self.load_level()

    def new_game(self):
        self.custom_circuit = None
        self.game = Game()
        self.load_level()

    def retry(self):
        if self.game.lives <= 0:
            self.new_game()
        else:
            if self.game.launched or self.game.finished:
                self.game.lives -= 1
            self.load_level()
            if self.game.lives == 0:
                self.say("Кристаллы закончились. Нажмите «Новая игра».")

    def next_level(self):
        if not self.game.finished or self.custom_circuit is not None:
            return
        if self.game.level == 9:
            self.say("Все 10 уровней пройдены! Можно начать новую игру.")
            return
        self.game.level += 1
        self.load_level()

    def launch(self):
        if self.game.lives and not self.game.launched and self.sim.stable:
            self.game.launched = True
            self.say("Перед каждым спуском проверяйте следующую площадку.")
            self.draw()

    def tick(self):
        if self.mode == "game" and self.sim.stable:
            outputs = self.sim.outputs()
            if self.falling is None and self.game.needs_fall(outputs):
                self.falling = self.game.position
                self.fall_frame = 0
            if self.falling is not None:
                self.fall_frame += 1
                if self.fall_frame >= 16:
                    result = self.game.land(outputs)
                    self.falling = None
                    if result == "broken":
                        self.sim = Simulator(self.circuit)
                        self.say("Кристалл разбился: следующая площадка убрана. Подготовьте её и повторите запуск."
                                 if self.game.lives else "Кристаллы закончились. Нажмите «Новая игра».")
                    elif result == "complete":
                        self.say("Своя схема пройдена! Вернитесь в конструктор или выберите уровень."
                                 if self.custom_circuit is not None else
                                 "Победа! Все 10 уровней пройдены. ★" if self.game.level == 9 else
                                 "Уровень пройден! Нажмите «Следующий уровень».")
                    else:
                        self.say("Кристалл на площадке. Включите следующую, затем уберите текущую.")
                self.draw()
        self.root.after(40, self.tick)

    def world(self, x, y):
        return ((x - self.offset[0]) / self.scale, (y - self.offset[1]) / self.scale)

    def xy(self, x, y):
        return (x * self.scale + self.offset[0], y * self.scale + self.offset[1])

    def draw(self):
        c = self.canvas
        c.delete("all")
        width, height = max(c.winfo_width(), 900), max(c.winfo_height(), 350)
        nodes = self.circuit.nodes
        outputs = self.circuit.of_kind("output")
        points = [(n.x + 80, n.y + 70) for n in nodes]
        wire_points = [p for w in self.circuit.wires for p in w.points]
        all_points = points + wire_points
        min_x = min([n.x for n in nodes] + [0]) - 25
        min_y = min([n.y for n in nodes] + [0]) - 45
        max_x = max([p[0] for p in all_points] + [550]) + (145 if self.mode == "game" else 40)
        max_y = max([p[1] for p in all_points] + [420]) + 50
        if self.drag is None:
            self.scale = min((width - 50) / (max_x - min_x), (height - 40) / (max_y - min_y), 1.8)
            self.offset = ((width - (max_x - min_x) * self.scale) / 2 - min_x * self.scale,
                           20 - min_y * self.scale)
        s = self.scale
        font = ("DejaVu Sans", max(8, round(11 * s)))

        def line(points, **kw):
            coords = [v for p in points for v in self.xy(*p)]
            c.create_line(*coords, **kw)

        for wire in self.circuit.wires:
            start = self.circuit.node(wire.source).pin(wire.port, True)
            end = self.circuit.node(wire.target).pin(wire.pin)
            route = wire.points or [start, (end[0] - 15, start[1]), (end[0] - 15, end[1]), end]
            route = [start] + list(route) + [end]
            line(route, fill=ON if self.sim.values.get((wire.source, wire.port)) else OFF,
                 width=max(1.5, 2 * s), joinstyle="round")
        for n in nodes:
            label, ni, no = GATES[n.kind]
            x, y = n.x, n.y
            h = max(26, (max(ni, no) - 1) * 26 + 26)
            border = ACCENT if n.id == self.selected else "#3b4f6c"
            c.create_rectangle(*self.xy(x, y - 13), *self.xy(x + 60, y - 13 + h),
                               fill=PANEL, outline=border, width=2)
            if n.kind == "switch":
                val = self.sim.values.get((n.id, 0), False)
                text, color = str(int(val)), ON if val else MUTED
            elif n.kind == "output":
                val = self.sim.inputs.get((n.id, 0), False)
                text, color = str(int(val)), ON if val else MUTED
            else:
                text, color = label, INK
            c.create_text(*self.xy(x + 30, y - 13 + h / 2), text=text, fill=color,
                          font=("DejaVu Sans", max(9, round(12 * s)), "bold"))
            label_x, label_y = (x - 9, y) if n.kind == "switch" else (x + 30, y - 23)
            c.create_text(*self.xy(label_x, label_y), text=n.label or n.id, fill=MUTED,
                          anchor="e" if n.kind == "switch" else "center",
                          font=("DejaVu Sans", max(7, round(8 * s))))
            for output, count in [(False, ni), (True, no)]:
                for pin in range(count):
                    px, py = n.pin(pin, output)
                    val = (self.sim.values if output else self.sim.inputs).get((n.id, pin), False)
                    radius = 4.5 * s
                    sx, sy = self.xy(px, py)
                    c.create_oval(sx-radius, sy-radius, sx+radius, sy+radius,
                                  fill=ON if val else OFF, outline=BG)
                    if max(ni, no) > 1 and n.kind in ("rs", "half", "full"):
                        names = (["Q", "¬Q"] if n.kind == "rs" else ["S", "C"]) if output else (
                            ["S", "R"] if n.kind == "rs" else ["A", "B", "C"])
                        c.create_text(*self.xy(px + (-9 if output else 9), py), text=names[pin],
                                      fill=MUTED, font=("DejaVu Sans", max(6, round(7*s))))
        if self.mode == "game":
            gx = max([n.x + 60 for n in nodes] + [550]) + 42
            ys = [min([n.y for n in outputs] + [100]) - 60] + [n.y + 10 for n in outputs]
            ys.append(max([n.y for n in outputs] + [350]) + 75)
            line([(gx + 35, ys[0] - 25), (gx + 35, ys[-1] + 15)], fill="#263750", width=2)
            states = [True] + self.sim.outputs() + [True]
            for i, (y, active) in enumerate(zip(ys, states)):
                if i not in (0, len(ys)-1):
                    n = outputs[i-1]
                    line([(n.x+60, n.y), (gx+35, n.y), (gx+35, y)], fill=ON if active else OFF, width=2*s)
                line([(gx if active else gx+25, y), (gx+45, y)],
                     fill=ON if active else OFF, width=5*s)
            index = self.game.position + 1
            cy = ys[index] - 13
            if self.falling is not None:
                progress = (self.fall_frame / 16) ** 2
                cy += (ys[index+1] - ys[index]) * progress
            if self.game.lives > 0:
                coords = [v for p in [(gx+13,cy-11), (gx+22,cy), (gx+13,cy+11), (gx+4,cy)] for v in self.xy(*p)]
                c.create_polygon(*coords, fill=ACCENT, outline="#d0e0ff", width=2)
            c.create_text(*self.xy(gx+20, ys[-1]+25), text="ФИНИШ", fill=MUTED, font=font)
            heading = "Своя схема" if self.custom_circuit is not None else f"Уровень {self.game.level+1} / 10"
            self.stats.configure(text=f"{heading}     ◈ {self.game.lives}     Очки: {self.game.score}")
            self.launch_button.configure(state="normal" if self.game.lives and not self.game.launched else "disabled")
            self.next_button.configure(state="normal" if self.game.finished and self.game.level < 9
                                       and self.custom_circuit is None else "disabled")
            if self.game.finished:
                c.create_text(width/2, 26, text="★  Все уровни пройдены!" if self.game.level == 9 else "✓  Уровень пройден!",
                              fill=ON, font=("DejaVu Sans", 18, "bold"))
        else:
            self.stats.configure(text=f"Элементов: {len(nodes)}     Проводов: {len(self.circuit.wires)}")
        if not self.sim.stable:
            self.say("Схема не установилась: обратная связь вызывает колебания. Измените соединения или входы.")
        elif self.sim.invalid_rs:
            self.say("RS-триггер: S=R=1 — запрещённое состояние. Снимите один из сигналов.")

    def click(self, event):
        x, y = self.world(event.x, event.y)
        if self.mode == "editor":
            for n in reversed(self.circuit.nodes):
                for output, count in [(True, GATES[n.kind][2]), (False, GATES[n.kind][1])]:
                    for pin in range(count):
                        px, py = n.pin(pin, output)
                        if abs(px-x) < 9 and abs(py-y) < 9:
                            if output:
                                self.pending = (n.id, pin)
                                self.say(f"Источник: {n.id}, контакт {pin+1}. Выберите вход слева. Esc — отмена.")
                            elif self.pending:
                                self.remember()
                                self.circuit.wires = [w for w in self.circuit.wires if (w.target,w.pin) != (n.id,pin)]
                                self.circuit.wires.append(Wire(*self.pending, n.id, pin))
                                self.pending = None
                                self.changed()
                                self.say("Провод подключён. Прежний провод этого входа заменён.")
                            else:
                                self.selected = n.id
                                self.say(f"Вход {n.id}:{pin+1}. Начните соединение с выхода справа.")
                            self.draw()
                            return
        for n in reversed(self.circuit.nodes):
            height = max(26, (max(GATES[n.kind][1:])-1)*26+26)
            if n.x <= x <= n.x+60 and n.y-13 <= y <= n.y-13+height:
                if self.mode == "editor":
                    self.selected = n.id
                    self.drag = (n.id, x, y, n.x, n.y, False)
                elif n.kind == "switch":
                    self.sim.toggle(n.id)
                self.draw()
                return
        self.selected = None
        self.draw()

    def motion(self, event):
        if self.mode != "editor" or self.drag is None:
            return
        key, x, y, nx, ny, moved = self.drag
        px, py = self.world(event.x, event.y)
        if not moved and abs(px-x)+abs(py-y) < 5:
            return
        if not moved:
            self.remember()
        self.drag = (key, x, y, nx, ny, True)
        n = self.circuit.node(key)
        n.x, n.y = max(-15, nx+px-x), max(30, ny+py-y)
        # Legacy routes are fixed coordinates. Regenerate connected wires after moving a node.
        for w in self.circuit.wires:
            if key in (w.source, w.target):
                w.points = []
        self.draw()

    def release(self, event):
        if self.drag:
            key, *_, moved = self.drag
            if not moved and self.circuit.node(key).kind == "switch":
                self.sim.toggle(key)
                self.draw()
        self.drag = None
        self.draw()

    def cancel_connection(self):
        self.pending = None
        self.say("Соединение отменено.")

    def disconnect(self, event):
        if self.mode != "editor":
            return
        x, y = self.world(event.x, event.y)
        for n in self.circuit.nodes:
            for pin in range(GATES[n.kind][1]):
                px, py = n.pin(pin)
                if abs(px-x) < 10 and abs(py-y) < 10:
                    self.remember()
                    self.circuit.wires = [w for w in self.circuit.wires if (w.target,w.pin) != (n.id,pin)]
                    self.changed()
                    self.say("Провод от входа отключён.")
                    return

    def play_custom(self):
        if not self.circuit.of_kind("output"):
            messagebox.showinfo("Добавьте выход", "Для игры нужен хотя бы один выход: он управляет площадкой.")
            return
        if not self.sim.stable or self.sim.invalid_rs:
            messagebox.showinfo("Проверьте схему", "Устраните колебания и запрещённое состояние RS-триггера перед игрой.")
            return
        self.custom_circuit = copy.deepcopy(self.circuit)
        self.game = Game()
        self.mode = "game"
        self.load_level()
        self.update_mode()

    def remember(self):
        self.undo_stack.append(copy.deepcopy(self.circuit))
        self.undo_stack = self.undo_stack[-50:]

    def changed(self):
        switches = self.sim.switches
        self.sim = Simulator(self.circuit)
        self.sim.switches.update({k: v for k,v in switches.items() if k in self.sim.switches})
        self.sim.evaluate()
        self.draw()

    def undo(self):
        if self.mode == "editor" and self.undo_stack:
            self.circuit = self.undo_stack.pop()
            self.selected = self.pending = None
            self.changed()
            self.say("Изменение отменено.")

    def add_node(self, kind):
        self.remember()
        index = 1
        while any(n.id == f"{kind}{index}" for n in self.circuit.nodes):
            index += 1
        key = f"{kind}{index}"
        if kind == "switch": x = 0
        elif kind == "output": x = 600
        else: x = 120 + ((index-1) % 4)*100
        y = 70
        while any(abs(n.x-x)<65 and abs(n.y-y)<80 for n in self.circuit.nodes):
            y += 80
        self.circuit.nodes.append(Node(key, kind, x, y, key))
        self.selected = key
        self.changed()
        self.say(f"Добавлен {GATES[kind][0]}. Перетащите элемент и подключите контакты.")

    def delete_selected(self):
        if self.mode != "editor" or self.selected is None:
            return
        self.remember()
        key = self.selected
        self.circuit.nodes = [n for n in self.circuit.nodes if n.id != key]
        self.circuit.wires = [w for w in self.circuit.wires if key not in (w.source, w.target)]
        self.selected = self.pending = None
        self.changed()
        self.say("Элемент и его провода удалены. Ctrl+Z — отмена.")

    def new_circuit(self):
        if not messagebox.askyesno("Новая схема", "Создать пустую схему? Сохраните текущую схему перед продолжением."):
            return
        self.remember()
        self.circuit = Circuit()
        self.path = self.selected = self.pending = None
        self.changed()
        self.say("Добавьте входы, логические элементы и выходы.")

    def open_file(self):
        name = filedialog.askopenfilename(title="Открыть схему", initialdir=ROOT / "examples",
                                          filetypes=[("Схемы", "*.json *.ls"), ("Все файлы", "*")])
        if not name:
            return
        try:
            circuit = Circuit.load(Path(name))
        except (OSError, ValueError, TypeError, KeyError) as exc:
            messagebox.showerror("Не удалось открыть схему", str(exc))
            return
        self.remember()
        self.circuit, self.path = circuit, Path(name)
        self.selected = self.pending = None
        self.changed()
        self.say(f"Открыта схема: {Path(name).name}")

    def save_file(self):
        name = filedialog.asksaveasfilename(title="Сохранить схему", defaultextension=".json",
                                           initialfile=(self.path.stem if self.path else "scheme") + ".json",
                                           filetypes=[("Схема Логика", "*.json")])
        if not name:
            return
        try:
            self.circuit.save(Path(name))
            self.path = Path(name)
            self.say(f"Сохранено: {name}")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Ошибка сохранения", str(exc))

    def reset_signals(self):
        self.sim = Simulator(self.circuit)
        self.say("Сигналы и память триггеров сброшены.")
        self.draw()

    def truth_table(self):
        inputs = self.circuit.of_kind("switch")
        outputs = self.circuit.of_kind("output")
        if len(inputs) > 10:
            messagebox.showinfo("Таблица истинности", "Для таблицы допускается не более 10 входов.")
            return
        if not outputs:
            messagebox.showinfo("Таблица истинности", "Добавьте хотя бы один выход.")
            return
        # A cycle makes the result depend on previous states, so a truth table is misleading.
        edges = {n.id: [] for n in self.circuit.nodes}
        indegree = {key: 0 for key in edges}
        for w in self.circuit.wires:
            edges[w.source].append(w.target)
            indegree[w.target] += 1
        queue = [key for key in edges if indegree[key] == 0]
        count = 0
        while queue:
            key = queue.pop()
            count += 1
            for target in edges[key]:
                indegree[target] -= 1
                if not indegree[target]: queue.append(target)
        if count != len(edges) or any(n.kind == "rs" for n in self.circuit.nodes):
            messagebox.showinfo("Схема с памятью", "У схемы с обратной связью или RS-триггером нет обычной таблицы истинности. Проверяйте её переключением входов.")
            return
        win = tk.Toplevel(self.root)
        win.title("Таблица истинности")
        win.geometry("720x520")
        ttk.Label(win, text="Входы → Выходы. Неподключённые входы равны 0.", padding=12).pack(fill="x")
        frame = ttk.Frame(win)
        frame.pack(fill="both", expand=True)
        columns = [f"i{i}" for i in range(len(inputs))] + [f"o{i}" for i in range(len(outputs))]
        table = ttk.Treeview(frame, columns=columns, show="headings")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        table.pack(fill="both", expand=True)
        for col, node in zip(columns, inputs+outputs):
            table.heading(col, text=("↓ " if col.startswith("i") else "↑ ") + (node.label or node.id))
            table.column(col, width=65, minwidth=40, anchor="center")
        for bits in itertools.product((False, True), repeat=len(inputs)):
            sim = Simulator(self.circuit)
            sim.switches.update(zip([n.id for n in inputs], bits))
            sim.evaluate()
            table.insert("", "end", values=[int(b) for b in (*bits, *sim.outputs())])

    def help(self):
        win = tk.Toplevel(self.root)
        win.title("Как пользоваться")
        win.geometry("790x620")
        text = tk.Text(win, wrap="word", bg=PANEL, fg=INK, padx=24, pady=20,
                       font=("DejaVu Sans", 11), relief="flat")
        scroll = ttk.Scrollbar(win, command=text.yview)
        scroll.pack(side="right", fill="y")
        text.configure(yscrollcommand=scroll.set)
        text.pack(fill="both", expand=True)
        text.insert("1.0", """ЛОГИКА ДЛЯ LINUX

Игра
Спустите кристалл со старта до финиша. Щёлкайте по переключателям слева: зелёный провод означает 1, серый — 0. Зелёный выход выдвигает площадку.

Сначала включите первую площадку и нажмите «Пустить кристалл». Затем включите следующую площадку и отключите ту, на которой стоит кристалл. Пропуск площадки разбивает кристалл. Во время падения можно переключать входы. На всю игру даётся 5 кристаллов. Приземление приносит 10 очков, финиш — 100; разбитый кристалл отнимает 25 очков. Повтор запущенного уровня расходует кристалл. Выбор уровня начинает отдельную игру с 5 кристаллами.

Конструктор
Можно редактировать копию текущего уровня или создать пустую схему. Добавляйте элементы кнопками, перетаскивайте их за корпус. Щелчок по центру входа переключает сигнал. Чтобы соединить элементы, щёлкните по круглому выходу справа, затем по входу слева. Новый провод заменяет прежний провод этого входа. Esc отменяет соединение. Delete удаляет выбранный элемент вместе с проводами. Ctrl+Z отменяет правку. Сохранение — Ctrl+S.

Открываются старые .ls и новые .json. Сохранение выполняется в .json. Исходные схемы доступны в папке examples. Неподключённые входы считаются нулевыми. Сигналы рассчитываются сразу после переключения.

Элементы
НЕ: инверсия. И: оба входа равны 1. ИЛИ: хотя бы один вход равен 1. XOR: входы различаются. И-НЕ и ИЛИ-НЕ: инверсия И и ИЛИ. Импликация → равна 0 только при A=1, B=0. Эквивалентность ↔ равна 1 при равных входах.

Полусумматор и сумматор: выход S — сумма, C — перенос. У сумматора третий вход — входящий перенос.

RS-триггер: активные единицей S и R; S устанавливает Q, R сбрасывает Q. S=R=0 хранит состояние; S=R=1 запрещено. Второй выход — инверсия Q. Для схем с памятью таблица истинности недоступна. Колеблющаяся обратная связь помечается предупреждением; задержки реальных микросхем не моделируются.

О проекте
Это независимая реализация по мотивам тренажёра «Логика» К. Ю. Полякова, а не официальный порт. Описание оригинала: https://kpolyakov.spb.ru/prog/logic.htm
Схемы .ls взяты из предоставленного пользователем архива ls.zip. Код и графика исходной Windows-программы не использованы.
""")
        text.configure(state="disabled")


def main():
    try:
        root = tk.Tk(className="LogicLinux")
    except tk.TclError as exc:
        raise SystemExit(f"Не удалось открыть окно: {exc}\nЗапускайте приложение в графическом сеансе Linux (X11/Wayland).") from exc
    try:
        App(root)
    except (OSError, ValueError) as exc:
        messagebox.showerror("Ошибка запуска", f"Не удалось загрузить схемы из examples:\n{exc}")
        root.destroy()
        return
    root.mainloop()
