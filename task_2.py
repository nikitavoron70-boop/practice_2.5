import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog


class DrinkApp:
    def __init__(self, root):
        self.root = root
        self.root.title("I Love Drink")
        self.root.geometry("900x600")

        self.conn = sqlite3.connect('drinks.db')
        self.c = self.conn.cursor()

        self.c.execute('''CREATE TABLE IF NOT EXISTS drinks (
            id INTEGER PRIMARY KEY, name TEXT, strength REAL, quantity INTEGER, price REAL)''')
        self.c.execute('''CREATE TABLE IF NOT EXISTS cocktails (
            id INTEGER PRIMARY KEY, name TEXT, price REAL, drink_id INTEGER, alcohol_qty INTEGER)''')
        self.conn.commit()

        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True)

        drinks_frame = ttk.Frame(notebook)
        notebook.add(drinks_frame, text="Напитки")

        btn_frame = ttk.Frame(drinks_frame)
        btn_frame.pack(pady=5)
        ttk.Button(btn_frame, text="Добавить", command=self.add_drink).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Пополнить", command=self.restock_drink).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Продать", command=self.sell_drink).pack(side=tk.LEFT, padx=5)

        self.drinks_tree = ttk.Treeview(drinks_frame, columns=("ID", "Название", "Крепость", "Остаток", "Цена"),
                                        show="headings")
        for col in self.drinks_tree['columns']:
            self.drinks_tree.heading(col, text=col)
        self.drinks_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        cocktails_frame = ttk.Frame(notebook)
        notebook.add(cocktails_frame, text="Коктейли")

        btn_frame2 = ttk.Frame(cocktails_frame)
        btn_frame2.pack(pady=5)
        ttk.Button(btn_frame2, text="Добавить", command=self.add_cocktail).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame2, text="Продать", command=self.sell_cocktail).pack(side=tk.LEFT, padx=5)

        self.cocktails_tree = ttk.Treeview(cocktails_frame, columns=("ID", "Название", "Крепость", "Цена"),
                                           show="headings")
        for col in self.cocktails_tree['columns']:
            self.cocktails_tree.heading(col, text=col)
        self.cocktails_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    def load_data(self):
        for item in self.drinks_tree.get_children():
            self.drinks_tree.delete(item)
        self.c.execute("SELECT * FROM drinks")
        for d in self.c.fetchall():
            self.drinks_tree.insert("", tk.END, values=d)

        for item in self.cocktails_tree.get_children():
            self.cocktails_tree.delete(item)
        self.c.execute("SELECT c.id, c.name, d.strength, c.price FROM cocktails c JOIN drinks d ON c.drink_id=d.id")
        for c in self.c.fetchall():
            strength = (c[2] * 50 / 200) if c[2] else 0
            self.cocktails_tree.insert("", tk.END, values=(c[0], c[1], f"{strength:.1f}", c[3]))

    def add_drink(self):
        dialog = self.input_dialog("Добавить напиток", ["Название", "Крепость", "Количество", "Цена"])
        if dialog:
            self.c.execute("INSERT INTO drinks (name, strength, quantity, price) VALUES (?,?,?,?)", dialog)
            self.conn.commit()
            self.load_data()

    def add_cocktail(self):
        dialog = self.input_dialog("Добавить коктейль", ["Название", "ID напитка", "Количество алкоголя", "Цена"])
        if dialog:
            self.c.execute("INSERT INTO cocktails (name, drink_id, alcohol_qty, price) VALUES (?,?,?,?)", dialog)
            self.conn.commit()
            self.load_data()

    def restock_drink(self):
        if self.drinks_tree.selection():
            sid = self.drinks_tree.item(self.drinks_tree.selection()[0])['values'][0]
            qty = simpledialog.askinteger("Пополнение", "Количество (мл):")
            if qty:
                self.c.execute("UPDATE drinks SET quantity = quantity + ? WHERE id=?", (qty, sid))
                self.conn.commit()
                self.load_data()

    def sell_drink(self):
        if self.drinks_tree.selection():
            item = self.drinks_tree.item(self.drinks_tree.selection()[0])['values']
            sid, name, _, qty, price = item
            amount = simpledialog.askinteger("Продажа", f"Количество (мл) (доступно: {qty}):")
            if amount and amount <= qty:
                self.c.execute("UPDATE drinks SET quantity = quantity - ? WHERE id=?", (amount, sid))
                self.conn.commit()
                messagebox.showinfo("Продажа", f"Продано {amount} мл {name} на {amount * price / 1000:.2f} руб")
                self.load_data()

    def sell_cocktail(self):
        if self.cocktails_tree.selection():
            cid = self.cocktails_tree.item(self.cocktails_tree.selection()[0])['values'][0]
            self.c.execute("SELECT name, drink_id, alcohol_qty, price FROM cocktails WHERE id=?", (cid,))
            name, did, alc_qty, price = self.c.fetchone()
            self.c.execute("SELECT quantity FROM drinks WHERE id=?", (did,))
            qty = self.c.fetchone()[0]
            if qty >= alc_qty:
                self.c.execute("UPDATE drinks SET quantity = quantity - ? WHERE id=?", (alc_qty, did))
                self.conn.commit()
                messagebox.showinfo("Продажа", f"Продан коктейль '{name}' на {price} руб")
                self.load_data()
            else:
                messagebox.showerror("Ошибка", "Недостаточно ингредиентов")

    def input_dialog(self, title, fields):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("250x300")
        entries = []
        for f in fields:
            ttk.Label(dialog, text=f).pack(pady=2)
            e = ttk.Entry(dialog)
            e.pack(pady=2)
            entries.append(e)

        result = []

        def save():
            try:
                for e in entries:
                    val = e.get().strip()
                    result.append(float(val) if '.' in val or val.isdigit() else val)
                dialog.destroy()
            except:
                messagebox.showerror("Ошибка", "Неверный формат")

        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=20)
        dialog.wait_window()
        return result if result else None


if __name__ == "__main__":
    root = tk.Tk()
    app = DrinkApp(root)
    root.mainloop()