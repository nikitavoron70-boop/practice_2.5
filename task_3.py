import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import requests


class CurrencyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Курс валют")
        self.root.geometry("800x600")

        self.conn = sqlite3.connect('currency.db')
        self.c = self.conn.cursor()

        self.c.execute('''CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)''')
        self.c.execute('''CREATE TABLE IF NOT EXISTS group_currencies (
            group_id INTEGER, code TEXT)''')
        self.c.execute('''CREATE TABLE IF NOT EXISTS rates (
            code TEXT PRIMARY KEY, name TEXT, rate REAL)''')
        self.conn.commit()

        self.setup_ui()
        self.load_groups()
        self.update_rates()

    def setup_ui(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True)

        rates_frame = ttk.Frame(notebook)
        notebook.add(rates_frame, text="Курсы валют")

        btn_frame = ttk.Frame(rates_frame)
        btn_frame.pack(pady=5)
        ttk.Button(btn_frame, text="Обновить курсы", command=self.update_rates).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Поиск валюты", command=self.search_currency).pack(side=tk.LEFT, padx=5)

        self.rates_tree = ttk.Treeview(rates_frame, columns=("Код", "Название", "Курс"), show="headings")
        self.rates_tree.heading("Код", text="Код")
        self.rates_tree.heading("Название", text="Название")
        self.rates_tree.heading("Курс", text="Курс (руб)")
        self.rates_tree.column("Код", width=80)
        self.rates_tree.column("Название", width=250)
        self.rates_tree.column("Курс", width=120)
        self.rates_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        groups_frame = ttk.Frame(notebook)
        notebook.add(groups_frame, text="Группы валют")

        main_frame = ttk.Frame(groups_frame)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left = ttk.LabelFrame(main_frame, text="Группы")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        ttk.Button(left, text="Создать группу", command=self.create_group).pack(pady=5)
        ttk.Button(left, text="Удалить группу", command=self.delete_group).pack(pady=5)

        self.groups_list = tk.Listbox(left)
        self.groups_list.pack(fill=tk.BOTH, expand=True, pady=5)
        self.groups_list.bind('<<ListboxSelect>>', self.show_group_currencies)

        right = ttk.LabelFrame(main_frame, text="Валюты в группе")
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

        ttk.Button(right, text="Добавить валюту", command=self.add_currency).pack(pady=5)
        ttk.Button(right, text="Удалить валюту", command=self.remove_currency).pack(pady=5)
        ttk.Button(right, text="Показать курсы", command=self.show_group_rates).pack(pady=5)

        self.currencies_list = tk.Listbox(right)
        self.currencies_list.pack(fill=tk.BOTH, expand=True, pady=5)

    def update_rates(self):
        try:
            response = requests.get("https://www.cbr-xml-daily.ru/daily_json.js", timeout=10)
            data = response.json()

            for item in self.rates_tree.get_children():
                self.rates_tree.delete(item)

            for code, info in data['Valute'].items():
                self.c.execute("INSERT OR REPLACE INTO rates VALUES (?, ?, ?)",
                               (code, info['Name'], info['Value']))
                self.rates_tree.insert("", tk.END, values=(code, info['Name'], f"{info['Value']:.2f}"))

            self.conn.commit()
            self.status_label.config(text="Курсы обновлены")

        except Exception as e:
            self.c.execute("SELECT code, name, rate FROM rates")
            rates = self.c.fetchall()

            for item in self.rates_tree.get_children():
                self.rates_tree.delete(item)

            for r in rates:
                self.rates_tree.insert("", tk.END, values=(r[0], r[1], f"{r[2]:.2f}"))

            messagebox.showwarning("Внимание", f"Не удалось обновить курсы. Показаны сохранённые данные.\nОшибка: {e}")

    def search_currency(self):
        code = simpledialog.askstring("Поиск", "Введите код валюты (например, USD, EUR):")
        if code:
            code = code.upper()
            for item in self.rates_tree.get_children():
                if self.rates_tree.item(item)['values'][0] == code:
                    self.rates_tree.selection_set(item)
                    self.rates_tree.see(item)
                    return
            messagebox.showinfo("Не найдено", f"Валюта {code} не найдена")

    def load_groups(self):
        self.groups_list.delete(0, tk.END)
        self.c.execute("SELECT name FROM groups ORDER BY name")
        for g in self.c.fetchall():
            self.groups_list.insert(tk.END, g[0])

    def create_group(self):
        """Создание новой группы"""
        name = simpledialog.askstring("Создать группу", "Введите название группы:")
        if name:
            try:
                self.c.execute("INSERT INTO groups (name) VALUES (?)", (name,))
                self.conn.commit()
                self.load_groups()
                messagebox.showinfo("Успех", f"Группа '{name}' создана")
            except:
                messagebox.showerror("Ошибка", "Группа с таким названием уже существует")

    def delete_group(self):
        if self.groups_list.curselection():
            group = self.groups_list.get(self.groups_list.curselection()[0])
            if messagebox.askyesno("Удалить", f"Удалить группу '{group}'?"):
                self.c.execute("DELETE FROM groups WHERE name=?", (group,))
                self.c.execute("DELETE FROM group_currencies WHERE group_id NOT IN (SELECT id FROM groups)")
                self.conn.commit()
                self.load_groups()
                self.currencies_list.delete(0, tk.END)

    def show_group_currencies(self, event):
        if self.groups_list.curselection():
            group = self.groups_list.get(self.groups_list.curselection()[0])
            self.currencies_list.delete(0, tk.END)

            self.c.execute('''
                SELECT gc.code FROM group_currencies gc
                JOIN groups g ON gc.group_id = g.id
                WHERE g.name = ?
            ''', (group,))

            for c in self.c.fetchall():
                self.currencies_list.insert(tk.END, c[0])

    def add_currency(self):
        if not self.groups_list.curselection():
            messagebox.showwarning("Ошибка", "Выберите группу")
            return

        group = self.groups_list.get(self.groups_list.curselection()[0])
        code = simpledialog.askstring("Добавить валюту", "Введите код валюты (USD, EUR, GBP):")

        if code:
            code = code.upper()

            self.c.execute("SELECT 1 FROM rates WHERE code=?", (code,))
            if not self.c.fetchone():
                self.update_rates()
                self.c.execute("SELECT 1 FROM rates WHERE code=?", (code,))
                if not self.c.fetchone():
                    messagebox.showerror("Ошибка", f"Валюта {code} не найдена")
                    return

            self.c.execute("SELECT id FROM groups WHERE name=?", (group,))
            gid = self.c.fetchone()[0]

            try:
                self.c.execute("INSERT INTO group_currencies VALUES (?, ?)", (gid, code))
                self.conn.commit()
                self.show_group_currencies(None)
                messagebox.showinfo("Успех", f"Валюта {code} добавлена в группу {group}")
            except:
                messagebox.showerror("Ошибка", "Валюта уже есть в этой группе")

    def remove_currency(self):
        if not self.groups_list.curselection():
            messagebox.showwarning("Ошибка", "Выберите группу")
            return

        if not self.currencies_list.curselection():
            messagebox.showwarning("Ошибка", "Выберите валюту")
            return

        group = self.groups_list.get(self.groups_list.curselection()[0])
        code = self.currencies_list.get(self.currencies_list.curselection()[0])

        if messagebox.askyesno("Удалить", f"Удалить валюту {code} из группы {group}?"):
            self.c.execute('''
                DELETE FROM group_currencies 
                WHERE group_id=(SELECT id FROM groups WHERE name=?) AND code=?
            ''', (group, code))
            self.conn.commit()
            self.show_group_currencies(None)

    def show_group_rates(self):
        if not self.groups_list.curselection():
            messagebox.showwarning("Ошибка", "Выберите группу")
            return

        group = self.groups_list.get(self.groups_list.curselection()[0])

        self.c.execute('''
            SELECT gc.code FROM group_currencies gc
            JOIN groups g ON gc.group_id = g.id
            WHERE g.name = ?
        ''', (group,))

        currencies = self.c.fetchall()

        if not currencies:
            messagebox.showinfo("Информация", f"Группа '{group}' пуста")
            return

        notebook = self.root.children['!notebook']
        notebook.select(0)

        for item in self.rates_tree.get_children():
            self.rates_tree.selection_remove(item)

        found = []
        for item in self.rates_tree.get_children():
            code = self.rates_tree.item(item)['values'][0]
            for c in currencies:
                if c[0] == code:
                    self.rates_tree.selection_add(item)
                    found.append(code)
                    break

        if found:
            messagebox.showinfo("Результат", f"Выделены валюты из группы '{group}':\n{', '.join(found)}")
        else:
            messagebox.showinfo("Результат", f"Ни одна валюта из группы '{group}' не найдена в текущих курсах")

    @property
    def status_label(self):
        if not hasattr(self, '_status_label'):
            self._status_label = ttk.Label(self.root, text="Готов", relief=tk.SUNKEN)
            self._status_label.pack(side=tk.BOTTOM, fill=tk.X)
        return self._status_label


if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyApp(root)
    root.mainloop()