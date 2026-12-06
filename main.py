    
import tkinter as tk
import asyncio as asc
from tkinter import messagebox


class Game:

    def __init__(self, root):
        #само главное окно
        self.root = root
        self.root.title("Симулятор завода")
        self.root.geometry("900x700")
        self.root.resizable(False, False)
        self.root.configure(bg="#263D2B")

        # Цвета игры
        self.colors = {
            "background": "#263D2B",
            "grass": "#578B45",
            "grass_dark": "#416D36",
            "soil": "#A87543",
            "soil_light": "#C18C54",
            "built": "#D6E8B5",
            "text": "#FFFFFF",
            "dark_text": "#263D2B"
        }
        # Ресурсы
        self.resources = {
            "Камень": {"icon":"🪨","price":2},
            "Гравий": {"icon":"🪨","price":4},
            "Песок": {"icon":"⏳","price":5},
            "Кремний": {"icon":"⚪","price":10},
            "Кристалл": {"icon":"💎","price":15},
            "Гравированный кристалл": {"icon":"🧇","price":20},

            "Брево": {"icon":"🪵","price":1},
            "Доска": {"icon":"🪵","price":3},
            "Бумага": {"icon":"📄","price":6},
            "Чертёж": {"icon":"📝","price":6},
            "Научная работа": {"icon":"🗂️","price":15},

            "Руда": {"icon":"🪨","price":2},
            "Чистая руда": {"icon":"🫧","price":4},
            "Медь": {"icon":"🟠","price":7},
            "Пластина": {"icon":"🟧","price":10},
            "Провод": {"icon":"➰","price":15},

            "Сырая нефть": {"icon":"🛢️","price":5},
            "Топливо": {"icon":"⛽","price":20},
            "Кислота": {"icon":"☣️","price":5},
            "Резина": {"icon":"⚫","price":10},
            "Пластик": {"icon":"⬛","price":15},

            "Вода":{"icon":"💧","price":0},
        }
        self.inventory = {name: 0 for name in self.resources}
        #данные на начало игры
        self.slots_count = 9
        self.buildings = [None] * self.slots_count

        #создание самого интерфейса
        self.create_interface()

    def create_interface(self):

        #верхняя часть интерфейса
        header = tk.Frame(
            self.root,
            bg=self.colors["background"]
        )
        header.pack(fill="x", pady=20)

       

       

        #игровое поле
        self.game_field = tk.Frame(
            self.root,
            bg=self.colors["grass"],
            padx=25,
            pady=25,
            highlightbackground=self.colors["grass_dark"],
            highlightthickness=5
        )
        self.game_field.pack(pady=15)

        #список кнопок с свободными местами
        self.slot_buttons = []

        #тут создание 9 участков для строительства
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

            button.grid(
                row=i // 3,
                column=i % 3,
                padx=12,
                pady=12
            )

            self.slot_buttons.append(button)

        #нижняя панель
        footer = tk.Frame(
            self.root,
            bg=self.colors["background"]
        )
        footer.pack(pady=15)

       

    def build_menu(self, slot_index):

        
       
        #само окно строительства
        build_window = tk.Toplevel(self.root)
        build_window.title("Строительство")
        build_window.geometry("500x1200")
        build_window.resizable(False, False)
        build_window.configure(bg="#E5EEDC")

        #заголовок меню постройки
        tk.Label(
            build_window,
            text="Выберите здание",
            font=("Arial", 16, "bold"),
            bg="#E5EEDC",
            fg="#263D2B"
        ).pack(pady=18)

        #тип здания выбранный по умолчанию
        building_type = tk.StringVar(
            value="Добытчик ресурсов"
        )

        buildings = [
            "mine_1": {
                "icon": "⛏️🪨","name": "Базовая шахта",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "crusher_1": {
                "icon": "🔨🪨","name": "Дробилка",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "crusher_2": {
                "icon": "🛠️🪨","name": "Улучшенная дробилка",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "arc_1": {
                "icon": "⚡♨️","name": "Дуговая печь",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "crystal_1": {
                "icon": "💎💎","name": "Наращиватель кристаллов",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "crystal_2": {
                "icon": "💿💎","name": "Гравировщик",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },

            "forest_1": {
                "icon": "🌳🌳","name": "Плантация",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "sawmill_1": {
                "icon": "🪚🪵","name": "Лесопилка",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "ppress_1": {
                "icon": "🏭📄","name": "Бумажный комбинат",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "ppress_2": {
                "icon": "🏭📝","name": "Вторичный БК",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "ppress_3": {
                "icon": "🏭🗂️","name": "Продвинутый БК",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },

            "rf_1": {
                "icon": "🔬📄","name": "Базовый исследовательский центр",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "rf_2": {
                "icon": "🔬📝","name": "Продвинутый ИЦ",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "rf_3": {
                "icon": "🔬🗂️","name": "Сверхтехнологичный ИЦ",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },

            "mine_2": {
                "icon": "⛏️💎","name": "Продвинутая шахта",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "crusher_3": {
                "icon": "🫧💎","name": "Промывочная станция",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "furnace_1": {
                "icon": "🔥♨️","name": "Доменная печь",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "metallurg_1": {
                "icon": "🗜️💎","name": "Металлургический пресс",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "metallurg_2": {
                "icon": "✂️➰","name": "Продольный нарезчик",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },

            "oil_1": {
                "icon": "⚙️🛢️","name": "Нефтекачка",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "oil_2": {
                "icon": "🏭🛢️","name": "Мульти-НПЗ",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },
            "oil_3": {
                "icon": "🏭⬛","name": "Пластиковый экструдер",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            },

            "water_1": {
                "icon": "🚰💧","name": "Водосборник",
                 "input": {},"output": {"Гравий":"1"},"time": 1,
                 "cost": {"Камень":1}
            }
        ]

        #выбор вариантов для постройки
        for building in buildings:

            tk.Radiobutton(
                build_window,
                text=building,
                variable=building_type,
                value=building,
                font=("Arial", 11),
                bg="#E5EEDC",
                fg="#263D2B",
                activebackground="#E5EEDC",
                selectcolor="#B9D2A9"
            ).pack(anchor="w", padx=35, pady=5)

        #подтвержденрие строительства
        def confirm_build():

            selected_building = building_type.get()

            #список зданий дополняем новым зданием
            print(selected_building)
            icon, name = selected_building
            self.buildings[slot_index] = selected_building

            #внешний вид меняем
            self.slot_buttons[slot_index].config(
                text=f"{icon}\n{name}",
                bg=self.colors["built"],
                fg=self.colors["dark_text"],
                activebackground=self.colors["built"],
                activeforeground=self.colors["dark_text"],
                relief="sunken",
                state="normal",
                command=lambda index=slot_index: self.building_menu(index)
            )

            #обновляем
            self.update_status()

            #здесь закрываем менюшку строительства
            build_window.destroy()

        #кнопка подтверждения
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

    def building_menu(self, slot_index):
        """Маленькое меню для уже построенного здания."""
        building_name = self.buildings[slot_index]
        icon, name = selected_building

        menu_window = tk.Toplevel(self.root)
        menu_window.title("Здание")
        menu_window.geometry("300x220")
        menu_window.resizable(False, False)
        menu_window.configure(bg="#E5EEDC")
        # делаем окно модальным относительно главного
        menu_window.transient(self.root)
        menu_window.grab_set()

        tk.Label(
            menu_window,
            text=f"{icon}\n{name}",
            font=("Arial", 14, "bold"),
            bg="#E5EEDC",
            fg="#263D2B",
            justify="center"
        ).pack(pady=20)

        def delete_building():
            # очищаем слот
            self.buildings[slot_index] = None

            # возвращаем кнопку в исходное состояние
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

            self.update_status()
            menu_window.destroy()

        def do_nothing():
            menu_window.destroy()

        # кнопка удаления
        tk.Button(
            menu_window,
            text="Удалить здание",
            font=("Arial", 11, "bold"),
            bg="#B85C4A",
            fg="white",
            activebackground="#9A4636",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            command=delete_building
        ).pack(pady=5, ipadx=15, ipady=5)

        # кнопка "ничего не делать"
        tk.Button(
            menu_window,    
            text="Ничего не делать",
            font=("Arial", 11),
            bg="#B9D2A9",
            fg="#263D2B",
            activebackground="#A2BD92",
            activeforeground="#263D2B",
            relief="flat",
            cursor="hand2",
            command=do_nothing
        ).pack(pady=5, ipadx=15, ipady=5)

    def update_status(self):
        print("Обновили")
        


#запуск
if __name__ == "__main__":

    root = tk.Tk()

    game = Game(root)

    root.mainloop()