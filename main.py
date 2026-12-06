import tkinter as tk
from tkinter import messagebox


class Game:

    def __init__(self, root):
        self.root = root
        self.root.title("Симулятор завода")
        self.root.geometry("900x820")
        self.root.resizable(False, False)
        self.root.configure(bg="#263D2B")

        self.colors = {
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
        }

        self.resources = {
            "Камень": {"icon": "🪨", "price": 2},
            "Гравий": {"icon": "🪨", "price": 4},
            "Песок": {"icon": "⏳", "price": 5},
            "Кремний": {"icon": "⚪", "price": 10},
            "Кристалл": {"icon": "💎", "price": 15},
            "Гравированный кристалл": {"icon": "🧇", "price": 20},

            "Брево": {"icon": "🪵", "price": 1},
            "Доска": {"icon": "🪵", "price": 3},
            "Бумага": {"icon": "📄", "price": 6},
            "Чертёж": {"icon": "📝", "price": 6},
            "Научная работа": {"icon": "🗂️", "price": 15},

            "Руда": {"icon": "🪨", "price": 2},
            "Чистая руда": {"icon": "🫧", "price": 4},
            "Медь": {"icon": "🟠", "price": 7},
            "Пластина": {"icon": "🟧", "price": 10},
            "Провод": {"icon": "➰", "price": 15},

            "Сырая нефть": {"icon": "🛢️", "price": 5},
            "Топливо": {"icon": "⛽", "price": 20},
            "Кислота": {"icon": "☣️", "price": 5},
            "Резина": {"icon": "⚫", "price": 10},
            "Пластик": {"icon": "⬛", "price": 15},

            "Вода": {"icon": "💧", "price": 0},
        }
        self.inventory = {name: 0 for name in self.resources}
        # стартовый капитал, чтобы можно было построить первое здание
        self.inventory["Камень"] = 100
        self.inventory["Гравий"] = 60

        self.slots_count = 9
        self.buildings = [None] * self.slots_count

        # ссылки на виджеты инвентаря: resource_name -> Label
        self.inventory_labels = {}

        self.create_interface()
        self.refresh_inventory()

    # ------------------------------------------------------------------
    # ИНТЕРФЕЙС
    # ------------------------------------------------------------------
    def create_interface(self):
        header = tk.Frame(self.root, bg=self.colors["background"])
        header.pack(fill="x", pady=10)

        self.game_field = tk.Frame(
            self.root,
            bg=self.colors["grass"],
            padx=25,
            pady=25,
            highlightbackground=self.colors["grass_dark"],
            highlightthickness=5
        )
        self.game_field.pack(pady=10)

        self.slot_buttons = []

        for i in range(self.slots_count):
            button = tk.Button(
                self.game_field,
                text="+",
                font=("Arial", 13, "bold"),
                width=17,
                height=5,
                bg=self.colors["soil"],
                fg=self.colors["text"],
                activebackground=self.colors["soil_light"],
                activeforeground=self.colors["text"],
                relief="raised",
                bd=4,
                cursor="hand2",
                command=lambda index=i: self.build_menu(index)
            )
            button.grid(row=i // 3, column=i % 3, padx=12, pady=12)
            self.slot_buttons.append(button)

        # нижняя панель — инвентарь
        footer = tk.Frame(self.root, bg=self.colors["background"])
        footer.pack(fill="x", padx=15, pady=10)

        tk.Label(
            footer,
            text="📦 Инвентарь",
            font=("Arial", 14, "bold"),
            bg=self.colors["background"],
            fg=self.colors["text"]
        ).pack(anchor="w", pady=(0, 6))

        inventory_frame = tk.Frame(footer, bg=self.colors["inventory_bg"], padx=10, pady=10)
        inventory_frame.pack(fill="x")

        # сетка ресурсов: иконка + количество
        columns = 6
        for idx, (res_name, res_data) in enumerate(self.resources.items()):
            cell = tk.Frame(
                inventory_frame,
                bg=self.colors["inventory_slot"],
                padx=8,
                pady=4,
                highlightbackground=self.colors["grass_dark"],
                highlightthickness=1
            )
            cell.grid(row=idx // columns, column=idx % columns, padx=4, pady=4, sticky="nsew")

            tk.Label(
                cell,
                text=res_data["icon"],
                font=("Arial", 12),
                bg=self.colors["inventory_slot"],
                fg=self.colors["text"]
            ).pack(side="left", padx=(0, 4))

            count_label = tk.Label(
                cell,
                text="0",
                font=("Arial", 11, "bold"),
                bg=self.colors["inventory_slot"],
                fg=self.colors["text"]
            )
            count_label.pack(side="left")

            # подсказка с названием ресурса
            cell.bind("<Enter>", lambda e, n=res_name, w=cell: self._show_tooltip(w, n))
            count_label.bind("<Enter>", lambda e, n=res_name, w=cell: self._show_tooltip(w, n))

            self.inventory_labels[res_name] = count_label

        # растягиваем колонки равномерно
        for c in range(columns):
            inventory_frame.grid_columnconfigure(c, weight=1)

    def _show_tooltip(self, widget, text):
        """tooltip при наведении на ресурс в инвентаре"""
        x = widget.winfo_rootx()
        y = widget.winfo_rooty() + widget.winfo_height() + 4

        tooltip = tk.Toplevel(self.root)
        tooltip.wm_overrideredirect(True)
        tooltip.wm_geometry(f"+{x}+{y}")
        tk.Label(
            tooltip,
            text=text,
            font=("Arial", 9),
            bg="#263D2B",
            fg="white",
            padx=6,
            pady=2,
            relief="solid",
            bd=1
        ).pack()
        self._tooltip_window = tooltip

        # через 1.5 секунд удаляем
        self.root.after(1500, lambda: tooltip.winfo_exists() and tooltip.destroy())

    # ------------------------------------------------------------------
    # ИНВЕНТАРЬ
    # ------------------------------------------------------------------
    def refresh_inventory(self):
        for res_name, label in self.inventory_labels.items():
            label.config(text=str(self.inventory[res_name]))

    def has_resources(self, cost):
        """проверка на наличие ресурсов"""
        for res, amount in cost.items():
            if self.inventory.get(res, 0) < amount:
                return False, res, amount
        return True, None, None

    def spend_resources(self, cost):
        for res, amount in cost.items():
            self.inventory[res] -= amount
        self.refresh_inventory()

    def add_resources(self, gain):
        for res, amount in gain.items():
            self.inventory[res] = self.inventory.get(res, 0) + amount
        self.refresh_inventory()

    # ------------------------------------------------------------------
    # ДАННЫЕ ЗДАНИЙ
    # ------------------------------------------------------------------
    def get_buildings_catalog(self):
        return {
            "mine_1": {
                "icon": "⛏️🪨", "name": "Базовая шахта",
                "input": {}, "output": {"Камень": "1"}, "time": 1,
                "cost": {"Камень": 5}
            },
            "crusher_1": {
                "icon": "🔨🪨", "name": "Дробилка",
                "input": {"Камень": "1"}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 20}
            },
            "crusher_2": {
                "icon": "🛠️🪨", "name": "Улучшенная дробилка",
                "input": {"Гравий": "1"}, "output": {"Песок": "1"}, "time": 2,
                "cost": {"Гравий": 20}
            },
            "arc_1": {
                "icon": "⚡♨️", "name": "Дуговая печь",
                "input": {"Песок": "20"}, "output": {"Кристалл": "1"}, "time": 5,
                "cost": {"Песок": 20}
            },
            "crystal_1": {
                "icon": "💎💎", "name": "Наращиватель кристаллов",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 6}
            },
            "crystal_2": {
                "icon": "💿💎", "name": "Гравировщик",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 8}
            },
            "forest_1": {
                "icon": "🌳🌳", "name": "Плантация",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 3}
            },
            "sawmill_1": {
                "icon": "🪚🪵", "name": "Лесопилка",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 5}
            },
            "ppress_1": {
                "icon": "🏭📄", "name": "Бумажный комбинат",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 6}
            },
            "ppress_2": {
                "icon": "🏭📝", "name": "Вторичный БК",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 8}
            },
            "ppress_3": {
                "icon": "🏭🗂️", "name": "Продвинутый БК",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 10}
            },
            "rf_1": {
                "icon": "🔬📄", "name": "Базовый исследовательский центр",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 7}
            },
            "rf_2": {
                "icon": "🔬📝", "name": "Продвинутый ИЦ",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 10}
            },
            "rf_3": {
                "icon": "🔬🗂️", "name": "Сверхтехнологичный ИЦ",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 15}
            },
            "mine_2": {
                "icon": "⛏️💎", "name": "Продвинутая шахта",
                "input": {}, "output": {"Камень": "1","Руда":"1"}, "time": 1,
                "cost": {"Камень": 12}
            },
            "crusher_3": {
                "icon": "🫧💎", "name": "Промывочная станция",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 14}
            },
            "furnace_1": {
                "icon": "🔥♨️", "name": "Доменная печь",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 16}
            },
            "metallurg_1": {
                "icon": "🗜️💎", "name": "Металлургический пресс",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 18}
            },
            "metallurg_2": {
                "icon": "✂️➰", "name": "Продольный нарезчик",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 20}
            },
            "oil_1": {
                "icon": "⚙️🛢️", "name": "Нефтекачка",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 8}
            },
            "oil_2": {
                "icon": "🏭🛢️", "name": "Мульти-НПЗ",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 12}
            },
            "oil_3": {
                "icon": "🏭⬛", "name": "Пластиковый экструдер",
                "input": {}, "output": {"Гравий": "1"}, "time": 1,
                "cost": {"Камень": 16}
            },
            "water_1": {
                "icon": "🚰💧", "name": "Водосборник",
                "input": {}, "output": {"Вода": "1"}, "time": 1,
                "cost": {"Камень": 2}
            }
        }

    # ------------------------------------------------------------------
    # МЕНЮ СТРОИТЕЛЬСТВА
    # ------------------------------------------------------------------
    def build_menu(self, slot_index):
        if self.buildings[slot_index] is not None:
            return

        build_window = tk.Toplevel(self.root)
        build_window.title("Строительство")
        build_window.geometry("520x1200")
        build_window.resizable(False, False)
        build_window.configure(bg="#E5EEDC")
        build_window.transient(self.root)
        build_window.grab_set()

        tk.Label(
            build_window,
            text="Выберите здание",
            font=("Arial", 16, "bold"),
            bg="#E5EEDC",
            fg="#263D2B"
        ).pack(pady=18)

        buildings_catalog = self.get_buildings_catalog()
        building_type = tk.StringVar(value=next(iter(buildings_catalog)))

        for building_id, data in buildings_catalog.items():
            cost_text = ", ".join(f"{k}×{v}" for k, v in data["cost"].items())
            label_text = f'{data["icon"]}  {data["name"]}  ({cost_text})'

            # заранее проверяем доступность — неактивные варианты серые
            ok, _, _ = self.has_resources(data["cost"])
            state = "normal" if ok else "disabled"

            tk.Radiobutton(
                build_window,
                text=label_text,
                variable=building_type,
                value=building_id,
                font=("Arial", 10),
                bg="#E5EEDC",
                fg="#263D2B",
                activebackground="#E5EEDC",
                selectcolor="#B9D2A9",
                state=state,
                anchor="w",
                justify="left"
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
                    f"У вас: {self.inventory.get(missing_res, 0)}"
                )
                return

            # списываем ресурсы
            self.spend_resources(data["cost"])

            # сохраняем полный словарь здания + id
            self.buildings[slot_index] = {"id": selected_id, **data}

            self.slot_buttons[slot_index].config(
                text=f'{data["icon"]}\n{data["name"]}',
                bg=self.colors["built"],
                fg=self.colors["dark_text"],
                activebackground=self.colors["built"],
                activeforeground=self.colors["dark_text"],
                relief="sunken",
                state="normal",
                command=lambda index=slot_index: self.building_menu(index)
            )

            self.update_status()
            build_window.destroy()

        tk.Button(
            build_window,
            text="ПОСТРОИТЬ",
            font=("Arial", 12, "bold"),
            bg="#578B45",
            fg="white",
            activebackground="#416D36",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            command=confirm_build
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
        menu_window.geometry("340x380")
        menu_window.resizable(False, False)
        menu_window.configure(bg="#E5EEDC")
        menu_window.transient(self.root)
        menu_window.grab_set()

        tk.Label(
            menu_window,
            text=f'{building["icon"]}\n{building["name"]}',
            font=("Arial", 14, "bold"),
            bg="#E5EEDC",
            fg="#263D2B",
            justify="center"
        ).pack(pady=15)

        info_lines = []
        if building.get("input"):
            info_lines.append("Вход: " + ", ".join(f"{a}×{b}" for a, b in building["input"].items()))
        if building.get("output"):
            info_lines.append("Выход: " + ", ".join(f"{a}×{b}" for a, b in building["output"].items()))
        info_lines.append(f'Время на операцию: {building.get("time")} сек.')
        if building.get("cost"):
            info_lines.append("Стоимость: " + ", ".join(f"{a}×{b}" for a, b in building["cost"].items()))

        tk.Label(
            menu_window,
            text="\n".join(info_lines),
            font=("Arial", 10),
            bg="#E5EEDC",
            fg="#263D2B",
            justify="left"
        ).pack(pady=5)

        def delete_building():
            # возвращаем 50% стоимости
            refund = {res: max(1, amt // 2) for res, amt in building.get("cost", {}).items()}
            if refund:
                self.add_resources(refund)

            self.buildings[slot_index] = None
            self.reset_slot(slot_index)
            self.update_status()
            menu_window.destroy()

        tk.Button(
            menu_window,
            text="Удалить здание (возврат 50%)",
            font=("Arial", 11, "bold"),
            bg="#B85C4A",
            fg="white",
            activebackground="#9A4636",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            command=delete_building
        ).pack(pady=5, ipadx=15, ipady=5)


    # ------------------------------------------------------------------
    # ВСПОМОГАТЕЛЬНОЕ
    # ------------------------------------------------------------------
    def reset_slot(self, slot_index):
        self.slot_buttons[slot_index].config(
            text="+",
            bg=self.colors["soil"],
            fg=self.colors["text"],
            activebackground=self.colors["soil_light"],
            activeforeground=self.colors["text"],
            relief="raised",
            state="normal",
            command=lambda index=slot_index: self.build_menu(index)
        )

    def update_status(self):
        built = [b for b in self.buildings if b is not None]


if __name__ == "__main__":
    root = tk.Tk()
    game = Game(root)
    root.mainloop()