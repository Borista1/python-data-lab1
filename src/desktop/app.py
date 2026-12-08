import json
import queue
import threading
import tkinter as tk
from tkinter import ttk
from src.desktop.client import ApiClient, ApiError


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GeoNames · Население")
        self.geometry("650x620")
        self.client = ApiClient()
        self.results = queue.Queue()
        self.fields = {}
        panel = ttk.Frame(self, padding=18)
        panel.pack(fill="both", expand=True)
        for i, (key, label, example) in enumerate(
            [
                ("name", "Название", "Berlin"),
                ("iso2", "Код страны ISO2", "DE"),
                ("feature_code", "Тип объекта", "PPLC"),
                ("lat", "Широта", "52.52"),
                ("lng", "Долгота", "13.41"),
                ("dem", "Высота, м", "48"),
                ("group", "Континент", "Europe"),
            ]
        ):
            ttk.Label(panel, text=label).grid(row=i, column=0, sticky="w", pady=3)
            field = ttk.Entry(panel, width=34)
            field.insert(0, example)
            field.grid(row=i, column=1, sticky="ew")
            self.fields[key] = field
        buttons = ttk.Frame(panel)
        buttons.grid(row=7, columnspan=2, pady=12)
        for action, title in [
            ("health", "Состояние"),
            ("group_stats", "Статистика"),
            ("top_features", "Признаки"),
            ("predict", "Прогноз"),
        ]:
            button = ttk.Button(buttons, text=title)
            button.configure(command=lambda a=action, b=button: self.submit(a, b))
            button.pack(side="left", padx=2)
        self.output = tk.Text(panel, height=14, wrap="word")
        self.output.grid(row=8, columnspan=2, sticky="nsew")
        self.status = ttk.Label(panel, text=self.client.base)
        self.status.grid(row=9, columnspan=2, sticky="w")
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(8, weight=1)
        self.after(80, self.poll)

    def submit(self, action, button):
        values = {k: v.get().strip() for k, v in self.fields.items()}
        group = values.pop("group")
        if not values["dem"]:
            values["dem"] = None
        args = (
            (group,)
            if action == "group_stats"
            else (values,)
            if action == "predict"
            else ()
        )
        button.state(["disabled"])
        self.status.config(text="Ожидание ответа…")

        def run():
            try:
                result = json.dumps(
                    getattr(self.client, action)(*args), indent=2, ensure_ascii=False
                )
                status = "Ответ получен"
            except ApiError as exc:
                result, status = str(exc), "Ошибка запроса"
            self.results.put((button, result, status))

        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        while not self.results.empty():
            button, result, status = self.results.get()
            button.state(["!disabled"])
            self.output.delete("1.0", "end")
            self.output.insert("1.0", result)
            self.status.config(text=status)
        self.after(80, self.poll)


if __name__ == "__main__":
    App().mainloop()
