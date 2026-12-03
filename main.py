
import tkinter as tk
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
        build_window.geometry("330x290")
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
            "Добытчик ресурсов",
            "Переработчик",
            "Исследовательский центр"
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
            self.buildings[slot_index] = selected_building

            #внешний вид меняем
            self.slot_buttons[slot_index].config(
                text=f"🏠\n{selected_building}",
                bg=self.colors["built"],
                fg=self.colors["dark_text"],
                activebackground=self.colors["built"],
                activeforeground=self.colors["dark_text"],
                relief="sunken",
                state="disabled"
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

    def update_status(self):
        print("Обновили")
        


#запуск
if __name__ == "__main__":

    root = tk.Tk()

    game = Game(root)

    root.mainloop()
