import asyncio
import random
import sqlite3
import json
import uuid
import tkinter as tk
from tkinter import messagebox


#Пресеты целей для разных уровней сложности
#При выборе сложности один из пресетов выбираем случайный
GAME_PRESETS = {
    "Лёгкая": [
        {
            "name": "Первые материалы",
            "requirements": {"Камень": 100, "Гравий": 50, "Доска": 20}
        },
        {
            "name": "Начинающий завод",
            "requirements": {"Камень": 150, "Песок": 30, "Бревно": 50}
        }
    ],
    "Средняя": [
        {
            "name": "Металлургия",
            "requirements": {"Медь": 100, "Пластина": 50, "Провод": 100}
        },
        {
            "name": "Бумажное производство",
            "requirements": {"Бумага": 100, "Чертёж": 50, "Научная работа": 20}
        }
    ],
    "Сложная": [
        {
            "name": "Микроэлектроника",
            "requirements": {
                "Гравированный кристалл": 50,
                "Пластик": 100,
                "Микросхема": 10
            }
        },
        {
            "name": "Высокие технологии",
            "requirements": {
                "Кристалл": 100,
                "Научная работа": 100,
                "Микросхема": 20
            }
        }
    ]
}


class SaveDatabase: #здесь создание субдшки и всё что с ней связано
    """Работа с SQLite: создание таблицы и запись сохранения."""

    def __init__(self, database_name="factory_saves.db"):
        self.connection = sqlite3.connect(database_name)
        self.create_tables()

    def create_tables(self):
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS saves (
                save_code TEXT PRIMARY KEY,
                game_mode TEXT NOT NULL,
                difficulty TEXT,
                preset_index INTEGER,
                inventory_json TEXT NOT NULL,
                buildings_json TEXT NOT NULL,
                elapsed_seconds INTEGER NOT NULL,
                game_completed INTEGER NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.connection.commit()

    def save(self, save_code, game_mode, difficulty, preset_index,
             inventory, buildings, elapsed_seconds, game_completed):
        #создаём или обновляем сохранение
        self.connection.execute(
            """
            INSERT INTO saves (
                save_code, game_mode, difficulty, preset_index,
                inventory_json, buildings_json, elapsed_seconds, game_completed, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(save_code) DO UPDATE SET
                game_mode = excluded.game_mode,
                difficulty = excluded.difficulty,
                preset_index = excluded.preset_index,
                inventory_json = excluded.inventory_json,
                buildings_json = excluded.buildings_json,
                elapsed_seconds = excluded.elapsed_seconds,
                game_completed = excluded.game_completed,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                save_code, game_mode, difficulty, preset_index,
                json.dumps(inventory, ensure_ascii=False),
                json.dumps(buildings, ensure_ascii=False),
                int(elapsed_seconds), int(game_completed),
            ),
        )
        self.connection.commit()

    def load(self, save_code):
        #ищем сохранение и загружаем данные
        cursor = self.connection.execute(
            """
            SELECT game_mode, difficulty, preset_index,
                   inventory_json, buildings_json,
                   elapsed_seconds, game_completed
            FROM saves
            WHERE save_code = ?
            """,
            (save_code,),
        )
        row = cursor.fetchone()

        if row is None:
            return None

        return {
            "game_mode": row[0],
            "difficulty": row[1],
            "preset_index": row[2],
            "inventory": json.loads(row[3]),
            "buildings": json.loads(row[4]),
            "elapsed_seconds": row[5],
            "game_completed": bool(row[6]),
        }

    def close(self):
        self.connection.close()


class Game:

    def __init__(
        self,
        root,
        game_mode="Задания",
        difficulty="Лёгкая",
        preset_index=None,
        save_code=None,
        saved_state=None,
    ):
        self.root = root

        # Код сохранения: новый генерируется автоматически,
        # а при загрузке используется введённый игроком код.
        self.save_code = save_code or uuid.uuid4().hex[:8].upper()
        self.save_database = SaveDatabase()

        # Если сохранение найдено, берём режим и сложность из него.
        if saved_state is not None:
            game_mode = saved_state["game_mode"]
            difficulty = saved_state["difficulty"] or "Лёгкая"
            preset_index = saved_state["preset_index"]

        # Настройки текущей игры
        self.game_mode = game_mode
        self.difficulty = difficulty

        # В песочнице цель отсутствует. В режиме заданий используем
        # сохранённый пресет или случайно выбираем новый для новой игры.
        if self.game_mode == "Песочница":
            self.preset_index = None
            self.current_preset = None
            self.goal_requirements = {}
        else:
            available_presets = GAME_PRESETS[self.difficulty]
            if preset_index is None:
                self.preset_index = random.randrange(len(available_presets))
            else:
                self.preset_index = preset_index

            self.current_preset = available_presets[self.preset_index]
            self.goal_requirements = self.current_preset["requirements"].copy()

        #здесь восстанавливаем состояние сохранения
        self.game_completed = bool(saved_state["game_completed"]) if saved_state else False
        self.elapsed_seconds = int(saved_state["elapsed_seconds"]) if saved_state else 0
        self.timer_started_at = None
        self.timer_label = None
        self.timer_task = None
        self.goal_labels = {}
        self.root.title("Симулятор завода")
        self.root.geometry("1024x1024")
        self.root.resizable(False, False)
        self.root.configure(bg="#263D2B")

        self.colors = { #цвета для гуишки
            "background": "#263D2B",
            "grass": "#578B45",
            "grass_dark": "#416D36",
            "soil": "#A87543",
            "soil_light": "#C18C54",
            "built": "#D6E8B5",
            "text": "#FFFFFF",
            "dark_text": "#263D2B",
            "inventory_bg": "#1E2F22",
            "inventory_slot": "#3A5540",
            "error": "#B85C4A",
            "working": "#A8D5A2",
            "waiting": "#E8C97A",
        }

        self.resources = { #ресурсы
            "Камень": {"icon": "🪨", "price": 2},
            "Гравий": {"icon": "🪨", "price": 4},
            "Песок": {"icon": "⏳", "price": 5},
            "Кремний": {"icon": "⚪", "price": 25},
            "Кристалл": {"icon": "💎", "price": 35},
            "Гравированный кристалл": {"icon": "🧇", "price": 50},
            "Бревно": {"icon": "🪵", "price": 1},
            "Доска": {"icon": "🪵", "price": 3},
            "Бумага": {"icon": "📄", "price": 6},
            "Чертёж": {"icon": "📝", "price": 6},
            "Научная работа": {"icon": "🗂️", "price": 15},
            "Руда": {"icon": "🪨", "price": 2},
            "Чистая руда": {"icon": "🫧", "price": 4},
            "Медь": {"icon": "🟠", "price": 7},
            "Пластина": {"icon": "🟧", "price": 10},
            "Провод": {"icon": "➰", "price": 2},
            "Сырая нефть": {"icon": "🛢️", "price": 5},
            "Топливо": {"icon": "⛽", "price": 20},
            "Кислота": {"icon": "☣️", "price": 5},
            "Резина": {"icon": "⚫", "price": 10},
            "Пластик": {"icon": "⬛", "price": 15},
            "Вода": {"icon": "💧", "price": 0},
            "Микросхема": {"icon":"🏼","price":200}
        }
        self.inventory = {name: 0 for name in self.resources}
        #инвентарь по дефолту
        self.inventory["Камень"] = 20

        self.slots_count = 9
        self.buildings = [None] * self.slots_count

        # При загрузке заменяем стартовые значения данными из SQLite.
        if saved_state is not None:
            self.inventory.update(saved_state["inventory"])
            loaded_buildings = saved_state["buildings"]
            self.buildings = (loaded_buildings + [None] * self.slots_count)[:self.slots_count]

        self.inventory_labels = {}
        self.inventory_window = None

        # ---- asyncio event loop ----
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

        self.create_interface()
        self._restore_buildings()
        self.refresh_inventory()

        #здесь продолжаем отсчёт после загрузки сохранения
        self.timer_started_at = self.loop.time() - self.elapsed_seconds
        self.timer_label.config(
            text=f"⏱ Время игры: {self.format_time(self.elapsed_seconds)}"
        )
        if not self.game_completed:
            self.timer_task = self.loop.create_task(self._game_timer())
        elif self.goal_result_label is not None:
            self.goal_result_label.config(
                text="ИГРА УЖЕ ЗАВЕРШЕНА",
                fg=self.colors["working"],
            )

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._pump_asyncio()
        self._refresh_building_indicators()

    def _restore_buildings(self):
        """Восстанавливает кнопки построек и запускает их производство."""
        for slot_index, building in enumerate(self.buildings):
            if building is None:
                continue

            # У сохранённого здания нет действующей asyncio-задачи.
            building["task"] = self.loop.create_task(
                self._production_loop(slot_index)
            )
            self.slot_buttons[slot_index].config(
                text=f'{building["icon"]}\n{building["name"]}',
                bg=self.colors["built"],
                fg=self.colors["dark_text"],
                activebackground=self.colors["built"],
                activeforeground=self.colors["dark_text"],
                relief="sunken",
                state="normal",
                command=lambda index=slot_index: self.building_menu(index),
            )

    # ------------------------------------------------------------------
    # ИНТЕГРАЦИЯ ASYNCIO С TKINTER
    # ------------------------------------------------------------------
    def _pump_asyncio(self):
        """Прокручиваем event loop на один шаг.
        Все корутины и таймеры (asyncio.sleep) живут в главном потоке,
        поэтому UI можно обновлять прямо из них."""
        try:
            self.loop.call_soon(self.loop.stop)
            self.loop.run_forever()
        except (RuntimeError, asyncio.CancelledError):
            return
        try:
            if self.root.winfo_exists():
                self.root.after(50, self._pump_asyncio)
        except tk.TclError:
            pass

    def _on_close(self):
        # Сначала фиксируем время, затем останавливаем задачи производства.
        if self.timer_started_at is not None and not self.game_completed:
            self.elapsed_seconds = int(self.loop.time() - self.timer_started_at)

        try:
            tasks = [t for t in asyncio.all_tasks(self.loop) if not t.done()]
            for task in tasks:
                task.cancel()
            if tasks:
                self.loop.run_until_complete(
                    asyncio.gather(*tasks, return_exceptions=True)
                )
        except Exception:
            pass

        # Сохраняем после остановки задач: если производство было в процессе,
        # его входные ресурсы успеют вернуться в инвентарь.
        try:
            self.save_game()
        except Exception as error:
            messagebox.showerror("Ошибка сохранения", str(error))

        try:
            self.loop.close()
        except Exception:
            pass
        try:
            self.save_database.close()
        except Exception:
            pass
        self.root.destroy()

    def save_game(self):
        """Собирает состояние игры и передаёт его классу SaveDatabase."""
        buildings_data = []
        for building in self.buildings:
            if building is None:
                buildings_data.append(None)
            else:
                # asyncio.Task нельзя записать в JSON, поэтому сохраняем только данные здания.
                saved_building = {
                    key: value for key, value in building.items()
                    if key != "task"
                }
                # При загрузке производство будет запущено заново.
                saved_building["status"] = "starting"
                saved_building.pop("cycle_start", None)
                saved_building.pop("cycle_duration", None)
                buildings_data.append(saved_building)

        self.save_database.save(
            self.save_code,
            self.game_mode,
            self.difficulty if self.game_mode == "Задания" else None,
            self.preset_index,
            self.inventory,
            buildings_data,
            self.elapsed_seconds,
            self.game_completed,
        )

    # ------------------------------------------------------------------
    # СЕКУНДОМЕР ИГРЫ
    # ------------------------------------------------------------------
    async def _game_timer(self):
        """Обновляет время игры, не блокируя интерфейс Tkinter."""
        while not self.game_completed:
            await asyncio.sleep(1)

            # loop.time() использует монотонные часы: системное время
            # пользователя не влияет на продолжительность прохождения.
            self.elapsed_seconds = int(self.loop.time() - self.timer_started_at)

            if self.timer_label is not None:
                self.timer_label.config(
                    text=f"⏱ Время игры: {self.format_time(self.elapsed_seconds)}"
                )

    @staticmethod
    def format_time(total_seconds):
        """Преобразует секунды в формат ЧЧ:ММ:СС."""
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    # ------------------------------------------------------------------
    # ПРОИЗВОДСТВЕННЫЙ ЦИКЛ ЗДАНИЯ
    # ------------------------------------------------------------------
    async def _production_loop(self, slot_index):
        """Бесконечный цикл производства для здания в слоте slot_index."""
        while True:
            building = self.buildings[slot_index]
            if building is None:
                return

            # берём ресурсы которые идут на вход и выход
            inputs = {a: b for a, b in (building.get("input") or {}).items()}
            outputs = {a: b for a, b in (building.get("output") or {}).items()}
            duration = float(building.get("time", 1) or 1)

            # проверяем входы раз в секунду
            if inputs:
                ok, missing, need = self.has_resources(inputs)
                if not ok:  
                    building["status"] = f"waiting:{missing}"
                    await asyncio.sleep(1)
                    continue

            # цикл производства
            building["status"] = "working"
            building["cycle_start"] = self.loop.time()
            building["cycle_duration"] = duration

            if inputs:
                self.spend_resources(inputs)

            try:
                await asyncio.sleep(duration)
            except asyncio.CancelledError:
                if inputs:
                    self.add_resources(inputs)
                raise

            current = self.buildings[slot_index]
            if current is None:
                if inputs:
                    self.add_resources(inputs)
                return
            self.add_resources(outputs)

    def _refresh_building_indicators(self):
        """Красим кнопки зданий по статусу (работает/ждёт/стартует)."""
        try:
            for i, b in enumerate(self.buildings):
                if b is None:
                    continue
                st = b.get("status", "")
                base = f'{b["icon"]}\n{b["name"]}'
                if st == "working":
                    extra, bg = "\n▶️ Работает", self.colors["working"]
                elif isinstance(st, str) and st.startswith("waiting:"):
                    res = st.split(":", 1)[1]
                    extra, bg = f"\n⏸ Ждёт {res}", self.colors["waiting"]
                else:
                    extra, bg = "\n🚀 Запуск...", self.colors["built"]
                self.slot_buttons[i].config(
                    text=base + extra,
                    bg=bg,
                    activebackground=bg,
                )
            self.root.after(400, self._refresh_building_indicators)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # ИНТЕРФЕЙС
    # ------------------------------------------------------------------
    def create_interface(self):
        header = tk.Frame(self.root, bg=self.colors["background"])
        header.pack(fill="x", pady=10)

        tk.Label(
            header, text="СИМУЛЯТОР ЗАВОДА",
            font=("Comic Sans MS", 20, "bold"),
            bg=self.colors["background"], fg=self.colors["text"],
        ).pack(pady=4)

        if self.game_mode == "Песочница":
            mode_text = "Режим: Песочница — игра без заданий"
        else:
            mode_text = (
                f"Режим: Задания | Сложность: {self.difficulty}\n"
                f"Задание: {self.current_preset['name']}"
            )
        tk.Label(
            header, text=mode_text,
            font=("Comic Sans MS", 11, "bold"),
            bg=self.colors["background"], fg=self.colors["waiting"],
            justify="center",
        ).pack(pady=4)

        self.timer_label = tk.Label(
            header,
            text=f"⏱ Время игры: {self.format_time(self.elapsed_seconds)}",
            font=("Comic Sans MS", 12, "bold"),
            bg=self.colors["background"],
            fg=self.colors["working"],
        )
        self.timer_label.pack(pady=3)

        tk.Label(
            header,
            text=f"Код сохранения: {self.save_code} (запомни его)",
            font=("Comic Sans MS", 10, "bold"),
            bg=self.colors["background"],
            fg=self.colors["text"],
        ).pack(pady=2)

        if self.game_mode == "Задания":
            goal_text = "Цель: " + " | ".join(
                f"{name}: {amount}" for name, amount in self.goal_requirements.items()
            )
            tk.Label(
                header, text=goal_text, wraplength=950,
                font=("Comic Sans MS", 9),
                bg=self.colors["background"], fg=self.colors["text"],
            ).pack(pady=3)

        self.game_field = tk.Frame(
            self.root, bg=self.colors["grass"], padx=25, pady=25,
            highlightbackground=self.colors["grass_dark"], highlightthickness=5
        )
        self.game_field.pack(pady=10)

        self.slot_buttons = []
        for i in range(self.slots_count):
            button = tk.Button(
                self.game_field, text="+", font=("Comic Sans MS", 13, "bold"),
                width=17, height=5,
                bg=self.colors["soil"], fg=self.colors["text"],
                activebackground=self.colors["soil_light"],
                activeforeground=self.colors["text"],
                relief="raised", bd=4, cursor="hand2",
                command=lambda index=i: self.build_menu(index),
            )
            button.grid(row=i // 3, column=i % 3, padx=12, pady=12)
            self.slot_buttons.append(button)

        #панель целей, в песочнице не нужна
        if self.game_mode == "Задания":
            goals_frame = tk.Frame(
                self.root,
                bg=self.colors["inventory_bg"],
                padx=12,
                pady=8,
            )
            goals_frame.pack(fill="x", padx=25, pady=(0, 8))

            tk.Label(
                goals_frame,
                text="ЦЕЛИ ЗАДАНИЯ",
                font=("Comic Sans MS", 11, "bold"),
                bg=self.colors["inventory_bg"],
                fg=self.colors["waiting"],
            ).pack(anchor="w")

            for resource_name, required_amount in self.goal_requirements.items():
                goal_label = tk.Label(
                    goals_frame,
                    text="",
                    font=("Comic Sans MS", 10),
                    bg=self.colors["inventory_bg"],
                    fg=self.colors["text"],
                    anchor="w",
                )
                goal_label.pack(anchor="w")
                self.goal_labels[resource_name] = goal_label

            self.goal_result_label = tk.Label(
                goals_frame,
                text="Задание ещё не выполнено",
                font=("Comic Sans MS", 10, "bold"),
                bg=self.colors["inventory_bg"],
                fg=self.colors["waiting"],
            )
            self.goal_result_label.pack(anchor="w", pady=(4, 0))
        else:
            self.goal_result_label = None

        footer = tk.Frame(self.root, bg=self.colors["background"])
        footer.pack(fill="x", padx=15, pady=10)

        # Нижняя панель: кнопка открытия инвентаря и общая стоимость ресурсов.
        footer_header = tk.Frame(footer, bg=self.colors["background"])
        footer_header.pack(fill="x", pady=(0, 6))

        tk.Button(
            footer_header,
            text="🎒 ОТКРЫТЬ ИНВЕНТАРЬ",
            font=("Comic Sans MS", 12, "bold"),
            bg=self.colors["inventory_slot"],
            fg=self.colors["text"],
            activebackground=self.colors["grass_dark"],
            activeforeground=self.colors["text"],
            relief="raised",
            cursor="hand2",
            command=self.open_inventory,
        ).pack(side="left")

        self.total_worth_label = tk.Label(
            footer_header, text="💰 0",
            font=("Comic Sans MS", 12, "bold"),
            bg=self.colors["background"], fg=self.colors["waiting"],
        )
        self.total_worth_label.pack(side="right")

    def open_inventory(self):
        """Открывает отдельное окно со всеми ресурсами игрока."""
        # Если окно уже открыто, просто выводим его на передний план.
        if self.inventory_window is not None and self.inventory_window.winfo_exists():
            self.inventory_window.deiconify()
            self.inventory_window.lift()
            self.refresh_inventory()
            return

        self.inventory_window = tk.Toplevel(self.root)
        self.inventory_window.title("Инвентарь")
        self.inventory_window.geometry("1100x600")
        self.inventory_window.resizable(False, False)
        self.inventory_window.configure(bg=self.colors["background"])

        self.inventory_window.protocol(
            "WM_DELETE_WINDOW",
            self.close_inventory,
        )

        tk.Label(
            self.inventory_window,
            text="🎒 ИНВЕНТАРЬ",
            font=("Comic Sans MS", 18, "bold"),
            bg=self.colors["background"],
            fg=self.colors["text"],
        ).pack(pady=(12, 4))

        tk.Label(
            self.inventory_window,
            text="Наведите курсор на ресурс, чтобы увидеть его стоимость",
            font=("Comic Sans MS", 9),
            bg=self.colors["background"],
            fg=self.colors["waiting"],
        ).pack(pady=(0, 10))

        inventory_frame = tk.Frame(
            self.inventory_window,
            bg=self.colors["inventory_bg"],
            padx=10,
            pady=10,
        )
        inventory_frame.pack(fill="both", expand=True, padx=15, pady=10)

        columns = 4
        # Создаём отдельную ячейку для каждого типа ресурса.
        for idx, (res_name, res_data) in enumerate(self.resources.items()):
            cell = tk.Frame(
                inventory_frame,
                bg=self.colors["inventory_slot"],
                padx=8,
                pady=7,
                highlightbackground=self.colors["grass_dark"],
                highlightthickness=1,
            )
            cell.grid(
                row=idx // columns,
                column=idx % columns,
                padx=5,
                pady=5,
                sticky="nsew",
            )

            tk.Label(
                cell,
                text=res_data["icon"],
                font=("Comic Sans MS", 13),
                bg=self.colors["inventory_slot"],
                fg=self.colors["text"],
            ).pack(side="left", padx=(0, 6))

            tk.Label(
                cell,
                text=res_name,
                font=("Comic Sans MS", 9),
                bg=self.colors["inventory_slot"],
                fg=self.colors["text"],
            ).pack(side="left", padx=(0, 5))

            count_label = tk.Label(
                cell,
                text="0",
                font=("Comic Sans MS", 11, "bold"),
                bg=self.colors["inventory_slot"],
                fg=self.colors["waiting"],
            )
            count_label.pack(side="right")

            cell.bind(
                "<Enter>",
                lambda event, name=res_name, widget=cell: self._show_tooltip(widget, name),
            )
            count_label.bind(
                "<Enter>",
                lambda event, name=res_name, widget=cell: self._show_tooltip(widget, name),
            )

            self.inventory_labels[res_name] = count_label

        for column in range(columns):
            inventory_frame.grid_columnconfigure(column, weight=1)

        self.refresh_inventory()

    def close_inventory(self):
        """Закрывает окно инвентаря и очищает ссылки на его элементы."""
        if self.inventory_window is not None:
            self.inventory_window.destroy()
            self.inventory_window = None
            self.inventory_labels.clear()
    # tooltip когда наводишься на предмет в инвентаре
    def _show_tooltip(self, widget, text):
        x = widget.winfo_rootx()
        y = widget.winfo_rooty() + widget.winfo_height() + 4
        price = self.resources.get(text, {}).get("price", 0)
        count = self.inventory.get(text, 0)
        total = price * count
        tooltip_text = f"{text}\nЦена: {price} 💰\nВсего: {count} × {price} = {total} 💰"

        tooltip = tk.Toplevel(self.root)
        tooltip.wm_overrideredirect(True)
        tooltip.wm_geometry(f"+{x}+{y}")
        tk.Label(
            tooltip, text=tooltip_text, font=("Comic Sans MS", 9),
            bg="#263D2B", fg="white", padx=6, pady=2,
            relief="solid", bd=1, justify="left",
        ).pack()
        self._tooltip_window = tooltip
        self.root.after(1500, lambda: tooltip.winfo_exists() and tooltip.destroy()) 

    # ------------------------------------------------------------------
    # ИНВЕНТАРЬ
    # ------------------------------------------------------------------

    def update_total_worth(self):
        total = sum(
            self.resources[name]["price"] * self.inventory.get(name, 0)
            for name in self.resources
        )
        if self.total_worth_label is not None:
            self.total_worth_label.config(text=f"💰 {total}")

    def refresh_inventory(self):
        for res_name, label in list(self.inventory_labels.items()):
            try:
                label.config(text=str(self.inventory[res_name]))
            except tk.TclError:
                # На случай, если окно было закрыто средствами оконной системы.
                self.inventory_labels.pop(res_name, None)
        self.update_total_worth()
        self.update_goal_progress()

    def update_goal_progress(self):
        """Обновляет прогресс целей и проверяет, выполнено ли всё задание."""
        # В песочнице нет целей и победного условия.
        if self.game_mode == "Песочница":
            return

        if self.game_completed:
            if self.goal_result_label is not None:
                self.goal_result_label.config(
                    text="ИГРА УЖЕ ЗАВЕРШЕНА",
                    fg=self.colors["working"],
                )
            return

        all_goals_completed = True

        for resource_name, required_amount in self.goal_requirements.items():
            current_amount = self.inventory.get(resource_name, 0)
            completed = current_amount >= required_amount

            if not completed:
                all_goals_completed = False

            label = self.goal_labels.get(resource_name)
            if label is not None:
                status = "✓" if completed else "…"
                color = self.colors["working"] if completed else self.colors["text"]
                label.config(
                    text=f"{status} {resource_name}: {current_amount} / {required_amount}",
                    fg=color,
                )

        # Победа наступает только при выполнении всех требований.
        if all_goals_completed:
            self.game_completed = True
            if self.goal_result_label is not None:
                self.goal_result_label.config(
                    text="ПОБЕДА! Все необходимые ресурсы собраны.",
                    fg=self.colors["working"],
                )
            messagebox.showinfo(
                "Победа!",
                "Поздравляем! Ты собрал все необходимые ресурсы!",
            )

    def has_resources(self, cost):
        for res, amount in cost.items():
            if self.inventory.get(res, 0) < int(amount):
                return False, res, int(amount)
        return True, None, None

    def spend_resources(self, cost):
        for res, amount in cost.items():
            self.inventory[res] -= int(amount)
        self.refresh_inventory()

    def add_resources(self, gain):
        for res, amount in gain.items():
            self.inventory[res] = self.inventory.get(res, 0) + int(amount)
        self.refresh_inventory()

    # ------------------------------------------------------------------
    # ДАННЫЕ ЗДАНИЙ
    # ------------------------------------------------------------------
    def get_buildings_catalog(self):
        return { #тут здания
            "mine_1": {
                "icon": "⛏️🪨", "name": "Базовая шахта",
                "input": {}, "output": {"Камень": 1}, "time": 1,
                "cost": {"Камень": 5},
            },
            "crusher_1": {
                "icon": "🔨🪨", "name": "Дробилка",
                "input": {"Камень": 1}, "output": {"Гравий": 1}, "time": 1,
                "cost": {"Камень": 20,"Вода":10},
            },
            "crusher_2": {
                "icon": "🛠️🪨", "name": "Улучшенная дробилка",
                "input": {"Гравий": 1}, "output": {"Песок": 1}, "time": 2,
                "cost": {"Гравий": 20,"Камень":20},
            },
            "arc_1": {
                "icon": "⚡♨️", "name": "Дуговая печь",
                "input": {"Песок": 10}, "output": {"Кремний": 1}, "time": 25,
                "cost": {"Песок": 20,"Гравий":20,"Медь":10},
            },
            "crystal_1": {
                "icon": "💎💎", "name": "Наращиватель кристаллов",
                "input": {"Кремний":2}, "output": {"Кристалл": 5}, "time": 20,
                "cost": {"Чертёж": 5,"Пластина":10},
            },
            "crystal_2": {
                "icon": "💿💎", "name": "Гравировщик",
                "input": {"Кристалл":1}, "output": {"Гравированный кристалл": 1}, "time": 10,
                "cost": {"Научная работа":1,"Кристалл":5,"Провод":20},
            },
            "forest_1": {
                "icon": "🌳🌳", "name": "Плантация",
                "input": {"Вода":5}, "output": {"Бревно": 20}, "time": 20,
                "cost": {"Камень": 10},
            },
            "sawmill_1": {
                "icon": "🪚🪵", "name": "Лесопилка",
                "input": {"Бревно":1}, "output": {"Доска": 2}, "time": 2.5,
                "cost": {"Медь": 5,"Гравий":20},
            },
            "ppress_1": {
                "icon": "🏭📄", "name": "Бумажный комбинат",
                "input": {"Доска":5}, "output": {"Бумага": 5}, "time": 10,
                "cost": {"Пластина": 2,"Медь":5},
            },
            "ppress_2": {
                "icon": "🏭📝", "name": "Вторичный БК",
                "input": {"Бумага":5}, "output": {"Чертёж": 2}, "time": 10,
                "cost": {"Провод":10,"Сырая нефть":100,"Бумага":25},
            },
            "ppress_3": {
                "icon": "🏭🗂️", "name": "Продвинутый БК",
                "input": {"Чертёж":10}, "output": {"Научная работа": 1}, "time": 1,
                "cost": {"Провод": 100,"Чертёж":25},
            },
            "rf_1": {
                "icon": "🔬📄", "name": "Базовый исследовательский центр",
                "input": {}, "output": {"Гравий": 1}, "time": 20,
                "cost": {"Камень": 10},
            },
            "rf_2": {
                "icon": "🔬📝", "name": "Продвинутый ИЦ",
                "input": {}, "output": {"Гравий": 1}, "time": 10,
                "cost": {"Камень": 10},
            },
            "rf_3": {
                "icon": "🔬🗂️", "name": "Сверхтехнологичный ИЦ",
                "input": {}, "output": {"Гравий": 1}, "time": 5,
                "cost": {"Камень": 10},
            },
            "mine_2": {
                "icon": "⛏️💎", "name": "Продвинутая шахта",
                "input": {}, "output": {"Камень": 1, "Руда": 2}, "time": 2,
                "cost": {"Гравий": 10,"Бревно":5},
            },
            "crusher_3": {
                "icon": "🫧💎", "name": "Промывочная станция",
                "input": {"Руда":5, "Вода":10}, "output": {"Песок":4,"Чистая руда": 1}, "time": 5,
                "cost": {"Песок": 20,"Руда":10},
            },
            "furnace_1": {
                "icon": "🔥♨️", "name": "Доменная печь",
                "input": {"Чистая руда": 5, "Бревно":10}, "output": {"Медь": 5}, "time": 10,
                "cost": {"Камень": 100,"Бревно":100},
            },
            "metallurg_1": {
                "icon": "🗜️💎", "name": "Металлургический пресс",
                "input": {"Медь":1}, "output": {"Пластина": 1}, "time": 0.5,
                "cost": {"Медь": 20, "Доска":40},
            },
            "metallurg_2": {
                "icon": "✂️➰", "name": "Продольный нарезчик",
                "input": {"Пластина":1}, "output": {"Провод": 8}, "time": 5,
                "cost": {"Бумага": 10, "Кремний":10,"Медь":10},
            },
            "oil_1": {
                "icon": "⚙️🛢️", "name": "Нефтекачка",
                "input": {}, "output": {"Сырая нефть": 20}, "time": 2.5,
                "cost": {"Медь": 10},
            },
            "oil_2": {
                "icon": "🏭🛢️", "name": "Мульти-НПЗ",
                "input": {"Бревно":1,"Сырая нефть": 25}, "output": {"Топливо": 5,"Кислота":3,"Резина":2}, "time": 15,
                "cost": {"Провод": 40, "Чертёж":10},
            },
            "oil_3": {
                "icon": "🏭⬛", "name": "Пластиковый экструдер",
                "input": {"Резина":10,"Кислота":5,"Вода":10}, "output": {"Пластик": 1}, "time": 10,
                "cost": {"Научная работа": 5,"Провод":80,"Кристалл":5},
            },
            "water_1": {
                "icon": "🚰💧", "name": "Водосборник",
                "input": {}, "output": {"Вода": 5}, "time": 5,
                "cost": {"Камень": 10},
            },
            "assembler_1": {
                "icon": "⚙️🏼", "name": "Сборщик микросхем",
                "input": {"Провод":40,"Гравированный кристалл": 5, "Пластик": 10}, "output": {"Микросхема": 1}, "time": 25,
                "cost": {"Научная работа": 25, "Провод":160,"Пластик":25,"Пластина":25,"Гравированный кристалл":20},
            },
        }

    # ------------------------------------------------------------------
    # МЕНЮ СТРОИТЕЛЬСТВА
    # ------------------------------------------------------------------
    def build_menu(self, slot_index):
        if self.buildings[slot_index] is not None:
            return

        build_window = tk.Toplevel(self.root)
        build_window.title("Строительство")
        build_window.geometry("900x1200")
        build_window.resizable(False, False)
        build_window.configure(bg="#E5EEDC")
        build_window.transient(self.root)
        build_window.grab_set()

        tk.Label(
            build_window, text="Выберите здание",
            font=("Comic Sans MS", 16, "bold"),
            bg="#E5EEDC", fg="#263D2B",
        ).pack(pady=18)

        buildings_catalog = self.get_buildings_catalog()
        building_type = tk.StringVar(value=next(iter(buildings_catalog)))

        for building_id, data in buildings_catalog.items():
            cost_text = ", ".join(f"{k}×{v}" for k, v in data["cost"].items())
            label_text = f'{data["icon"]}  {data["name"]}  ({cost_text})'

            ok, _, _ = self.has_resources(data["cost"])
            state = "normal" if ok else "disabled"

            tk.Radiobutton(
                build_window, text=label_text, variable=building_type,
                value=building_id, font=("Comic Sans MS", 10),
                bg="#E5EEDC", fg="#263D2B", activebackground="#E5EEDC",
                selectcolor="#B9D2A9", state=state,
                anchor="w", justify="left",
            ).pack(anchor="w", padx=35, pady=4, fill="x")

        def confirm_build():
            selected_id = building_type.get()
            data = buildings_catalog.get(selected_id)
            if not data:
                return

            ok, missing_res, missing_amount = self.has_resources(data["cost"])
            if not ok:
                messagebox.showerror(
                    "Недостаточно ресурсов",
                    f"Не хватает: {missing_res} × {missing_amount}\n"
                    f"У вас: {self.inventory.get(missing_res, 0)}",
                )
                return

            self.spend_resources(data["cost"])

            # сохраняем полный словарь здания + id
            building = {"id": selected_id, **data,
                        "status": "starting", "task": None}
            self.buildings[slot_index] = building

            # запускаем корутину-производитель
            building["task"] = self.loop.create_task(
                self._production_loop(slot_index)
            )

            self.slot_buttons[slot_index].config(
                text=f'{data["icon"]}\n{data["name"]}',
                bg=self.colors["built"],
                fg=self.colors["dark_text"],
                activebackground=self.colors["built"],
                activeforeground=self.colors["dark_text"],
                relief="sunken",
                state="normal",
                command=lambda index=slot_index: self.building_menu(index),
            )

            self.update_status()
            build_window.destroy()

        tk.Button(
            build_window, text="ПОСТРОИТЬ",
            font=("Comic Sans MS", 12, "bold"),
            bg="#578B45", fg="white",
            activebackground="#416D36", activeforeground="white",
            relief="flat", cursor="hand2", command=confirm_build,
        ).pack(pady=20, ipadx=20, ipady=7)

    # ------------------------------------------------------------------
    # МЕНЮ ПОСТРОЕННОГО ЗДАНИЯ
    # ------------------------------------------------------------------
    def building_menu(self, slot_index):
        building = self.buildings[slot_index]
        if building is None:
            return

        menu_window = tk.Toplevel(self.root)
        menu_window.title("Здание")
        menu_window.geometry("380x500")
        menu_window.resizable(False, False)
        menu_window.configure(bg="#E5EEDC")
        menu_window.transient(self.root)
        menu_window.grab_set()

        tk.Label(
            menu_window,
            text=f'{building["icon"]}\n{building["name"]}',
            font=("Comic Sans MS", 14, "bold"),
            bg="#E5EEDC", fg="#263D2B", justify="center",
        ).pack(pady=15)

        info_lines = []
        if building.get("input"):
            info_lines.append(
                "Вход: " + ", ".join(f"{a}×{b}" for a, b in building["input"].items())
            )
        if building.get("output"):
            info_lines.append(
                "Выход: " + ", ".join(f"{a}×{b}" for a, b in building["output"].items())
            )
        info_lines.append(f'Время на операцию: {building.get("time")} сек.')
        if building.get("cost"):
            info_lines.append(
                "Стоимость: " + ", ".join(f"{a}×{b}" for a, b in building["cost"].items())
            )

        tk.Label(
            menu_window, text="\n".join(info_lines),
            font=("Comic Sans MS", 10),
            bg="#E5EEDC", fg="#263D2B", justify="left",
        ).pack(pady=5)

        # строка прогресса
        status_var = tk.StringVar(value="🚀 Запуск...")
        tk.Label(
            menu_window, textvariable=status_var,
            font=("Consolas", 11, "bold"),
            bg="#E5EEDC", fg="#263D2B", justify="center",
        ).pack(pady=10)

        def poll_status():
            if not menu_window.winfo_exists():
                return
            b = self.buildings[slot_index]
            if b is None:
                status_var.set("Здание удалено")
                return
            st = b.get("status", "")
            if st == "working":
                start = b.get("cycle_start", 0)
                dur = b.get("cycle_duration", 1) or 1
                elapsed = self.loop.time() - start
                progress = max(0.0, min(1.0, elapsed / dur))
                bar_len = 22
                filled = int(bar_len * progress)
                bar = "█" * filled + "░" * (bar_len - filled)
                status_var.set(
                    f"⏳ Производство\n[{bar}] {int(progress * 100)}%"
                )
            elif isinstance(st, str) and st.startswith("waiting:"):
                res = st.split(":", 1)[1]
                status_var.set(f"⏸ Ожидание: {res}\n(нет в инвентаре)")
            else:
                status_var.set("🚀 Запуск...")
            menu_window.after(150, poll_status)

        poll_status()

        def delete_building():
            try:
                b = self.buildings[slot_index]
                if b is None:
                    return

                # 1. Сначала обнуляем слот, чтобы корутина увидела None
                self.buildings[slot_index] = None

                # 2. Отменяем задачу
                task = b.get("task")
                if task and not task.done():
                    task.cancel()

                # 3. Возврат ресурсов (половина стоимости)
                refund = {
                    res: max(1, amt // 2)
                    for res, amt in b.get("cost", {}).items()
                }
                if refund:
                    try:
                        self.add_resources(refund)
                    except Exception:
                        pass

                self.reset_slot(slot_index)
                self.update_status()
            finally:
                try:
                    menu_window.destroy()
                except tk.TclError:
                    pass

        tk.Button(
            menu_window, text="Удалить (возврат 50%)",
            font=("Comic Sans MS", 11, "bold"),
            bg="#B85C4A", fg="white",
            activebackground="#9A4636", activeforeground="white",
            relief="flat", cursor="hand2", command=delete_building,
        ).pack(pady=6, ipadx=15, ipady=5)

        tk.Button(
            menu_window, text="Закрыть",
            font=("Comic Sans MS", 10),
            bg="#578B45", fg="white",
            activebackground="#416D36", activeforeground="white",
            relief="flat", cursor="hand2", command=menu_window.destroy,
        ).pack(pady=4, ipadx=15, ipady=3)

    # ------------------------------------------------------------------
    # ВСПОМОГАТЕЛЬНОЕ
    # ------------------------------------------------------------------
    def reset_slot(self, slot_index):
        self.slot_buttons[slot_index].config(
            text="+", bg=self.colors["soil"], fg=self.colors["text"],
            activebackground=self.colors["soil_light"],
            activeforeground=self.colors["text"],
            relief="raised", state="normal",
            command=lambda index=slot_index: self.build_menu(index),
        )

    def update_status(self):
        built = [b for b in self.buildings if b is not None]


class StartMenu:
    """Стартовое окно: ввод кода или создание новой игры с этим кодом."""

    def __init__(self, root):
        self.root = root
        self.root.title("Симулятор завода — вход в игру")
        self.root.geometry("540x560")
        self.root.resizable(False, False)
        self.root.configure(bg="#263D2B")

        self.save_code = tk.StringVar()
        self.game_mode = tk.StringVar(value="Задания")
        self.difficulty = tk.StringVar(value="Лёгкая")
        self.status_label = None

        tk.Label(
            root, text="СИМУЛЯТОР ЗАВОДА",
            font=("Comic Sans MS", 22, "bold"),
            bg="#263D2B", fg="white",
        ).pack(pady=(25, 12))

        tk.Label(
            root,
            text="Введите код сохранения. Если такого кода ещё нет,\nбудет создана новая игра с этим кодом.",
            font=("Comic Sans MS", 11),
            bg="#263D2B", fg="white", justify="center",
        ).pack(pady=8)

        self.code_entry = tk.Entry(
            root, textvariable=self.save_code,
            font=("Consolas", 16, "bold"), justify="center", width=20,
        )
        self.code_entry.pack(pady=8, ipady=5)

        tk.Label(
            root, text="Режим для новой игры:",
            font=("Comic Sans MS", 12, "bold"),
            bg="#263D2B", fg="white",
        ).pack(pady=(18, 5))

        for mode in ("Задания", "Песочница"):
            tk.Radiobutton(
                root, text=mode, variable=self.game_mode, value=mode,
                font=("Comic Sans MS", 11),
                bg="#263D2B", fg="white", selectcolor="#416D36",
                activebackground="#263D2B", activeforeground="white",
            ).pack(anchor="w", padx=190, pady=2)

        tk.Label(
            root, text="Сложность для новой игры:",
            font=("Comic Sans MS", 11, "bold"),
            bg="#263D2B", fg="white",
        ).pack(pady=(12, 4))

        tk.OptionMenu(root, self.difficulty, *GAME_PRESETS.keys()).pack()

        tk.Button(
            root, text="ПРОДОЛЖИТЬ / СОЗДАТЬ ИГРУ",
            font=("Comic Sans MS", 12, "bold"),
            bg="#578B45", fg="white",
            activebackground="#416D36", activeforeground="white",
            relief="flat", cursor="hand2",
            command=self.open_game,
        ).pack(pady=22, ipadx=18, ipady=9)

        self.status_label = tk.Label(
            root, text="",
            font=("Comic Sans MS", 9),
            bg="#263D2B", fg="#E8C97A",
            wraplength=460, justify="center",
        )
        self.status_label.pack(pady=4)

        self.code_entry.focus_set()

    def open_game(self):
        code = self.save_code.get().strip().upper()
        if not code:
            messagebox.showwarning("Нет кода", "Введите код сохранения.")
            return
        if len(code) > 40:
            messagebox.showwarning("Слишком длинный код", "Код должен содержать не более 40 символов.")
            return

        # Открываем базу, ищем код и сразу закрываем временное соединение.
        database = SaveDatabase()
        try:
            saved_state = database.load(code)
        finally:
            database.close()

        if saved_state is not None:
            messagebox.showinfo(
                "Сохранение найдено",
                "Сохранение найдено. Загружаем существующую игру.",
            )
            self.launch_game(
                code,
                game_mode=saved_state["game_mode"],
                difficulty=saved_state["difficulty"] or "Лёгкая",
                preset_index=saved_state["preset_index"],
                saved_state=saved_state,
            )
        else:
            messagebox.showinfo(
                "Новое сохранение",
                "Такого кода пока нет. Будет создана новая игра.",
            )
            self.launch_game(
                code,
                game_mode=self.game_mode.get(),
                difficulty=self.difficulty.get(),
                preset_index=None,
                saved_state=None,
            )

    def launch_game(self, code, game_mode, difficulty, preset_index, saved_state):
        for widget in self.root.winfo_children():
            widget.destroy()

        Game(
            self.root,
            game_mode=game_mode,
            difficulty=difficulty,
            preset_index=preset_index,
            save_code=code,
            saved_state=saved_state,
        )


if __name__ == "__main__":
    root = tk.Tk()
    start_menu = StartMenu(root)
    root.mainloop()
