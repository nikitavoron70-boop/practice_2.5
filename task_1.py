import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog


class StudentApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Студенты")
        self.root.geometry("800x500")

        self.conn = sqlite3.connect('students.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY, name TEXT, surname TEXT, patronymic TEXT, 
            group_name TEXT, g1 INTEGER, g2 INTEGER, g3 INTEGER, g4 INTEGER)''')
        self.conn.commit()

        self.setup_ui()
        self.load_students()

    def setup_ui(self):
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=5)

        ttk.Button(btn_frame, text="Добавить", command=self.add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Редактировать", command=self.edit).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Удалить", command=self.delete).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Средний балл группы", command=self.group_avg).pack(side=tk.LEFT, padx=5)

        self.tree = ttk.Treeview(self.root, columns=("ID", "ФИО", "Группа", "Ср.балл"), show="headings")
        for col in ("ID", "ФИО", "Группа", "Ср.балл"):
            self.tree.heading(col, text=col)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.tree.bind('<Double-1>', self.view)

        self.status = ttk.Label(self.root, text="Готов")
        self.status.pack()

    def load_students(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.cursor.execute("SELECT id, surname, name, patronymic, group_name, g1, g2, g3, g4 FROM students")
        for s in self.cursor.fetchall():
            avg = (s[5] + s[6] + s[7] + s[8]) / 4
            self.tree.insert("", tk.END, values=(s[0], f"{s[1]} {s[2]} {s[3]}", s[4], f"{avg:.2f}"))
        self.status.config(text=f"Всего: {len(self.tree.get_children())}")

    def add(self):
        self.student_dialog("Добавить")

    def edit(self):
        if self.tree.selection():
            self.student_dialog("Редактировать", self.tree.item(self.tree.selection()[0])['values'][0])
        else:
            messagebox.showwarning("Ошибка", "Выберите студента")

    def delete(self):
        if self.tree.selection():
            if messagebox.askyesno("Удалить", "Удалить студента?"):
                self.cursor.execute("DELETE FROM students WHERE id=?",
                                    (self.tree.item(self.tree.selection()[0])['values'][0],))
                self.conn.commit()
                self.load_students()

    def view(self, event):
        if self.tree.selection():
            sid = self.tree.item(self.tree.selection()[0])['values'][0]
            self.cursor.execute("SELECT surname, name, patronymic, group_name, g1,g2,g3,g4 FROM students WHERE id=?",
                                (sid,))
            s = self.cursor.fetchone()
            grades = [s[4], s[5], s[6], s[7]]
            messagebox.showinfo("Студент",
                                f"{s[0]} {s[1]} {s[2]}\nГруппа: {s[3]}\nОценки: {grades}\nСредний: {sum(grades) / 4:.2f}")

    def group_avg(self):
        group = simpledialog.askstring("Средний балл", "Введите группу:")
        if group:
            self.cursor.execute("SELECT g1,g2,g3,g4 FROM students WHERE group_name=?", (group,))
            grades = [g for s in self.cursor.fetchall() for g in s]
            if grades:
                messagebox.showinfo("Результат", f"Средний балл группы {group}: {sum(grades) / len(grades):.2f}")
            else:
                messagebox.showinfo("Нет данных", f"Студентов в группе {group} нет")

    def student_dialog(self, title, sid=None):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("300x400")

        entries = {}
        fields = ["Фамилия", "Имя", "Отчество", "Группа"]
        for i, f in enumerate(fields):
            ttk.Label(dialog, text=f).pack(pady=2)
            entries[f] = ttk.Entry(dialog)
            entries[f].pack(pady=2)

        ttk.Label(dialog, text="Оценки (1-5)").pack(pady=5)
        grade_entries = []
        for i in range(4):
            e = ttk.Entry(dialog, width=5)
            e.pack(pady=2)
            grade_entries.append(e)

        if sid:
            self.cursor.execute("SELECT surname,name,patronymic,group_name,g1,g2,g3,g4 FROM students WHERE id=?",
                                (sid,))
            s = self.cursor.fetchone()
            entries["Фамилия"].insert(0, s[0])
            entries["Имя"].insert(0, s[1])
            entries["Отчество"].insert(0, s[2])
            entries["Группа"].insert(0, s[3])
            for i, g in enumerate([s[4], s[5], s[6], s[7]]):
                grade_entries[i].insert(0, str(g))

        def save():
            try:
                surname = entries["Фамилия"].get().strip()
                name = entries["Имя"].get().strip()
                patronymic = entries["Отчество"].get().strip()
                group = entries["Группа"].get().strip()
                grades = [int(e.get()) for e in grade_entries]
                if not all([surname, name, group]) or not all(1 <= g <= 5 for g in grades):
                    raise ValueError

                if sid:
                    self.cursor.execute(
                        "UPDATE students SET name=?, surname=?, patronymic=?, group_name=?, g1=?,g2=?,g3=?,g4=? WHERE id=?",
                        (name, surname, patronymic, group, *grades, sid))
                else:
                    self.cursor.execute(
                        "INSERT INTO students (name,surname,patronymic,group_name,g1,g2,g3,g4) VALUES (?,?,?,?,?,?,?,?)",
                        (name, surname, patronymic, group, *grades))
                self.conn.commit()
                self.load_students()
                dialog.destroy()
            except:
                messagebox.showerror("Ошибка", "Неверные данные")

        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=20)


if __name__ == "__main__":
    root = tk.Tk()
    app = StudentApp(root)
    root.mainloop()