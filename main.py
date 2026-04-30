import json
import os
from tkinter import *
from tkinter import ttk, messagebox
from datetime import datetime

# ================== НАСТРОЙКИ ПО УМОЛЧАНИЮ ==================
DATA_FILE = "expenses.json"
CATEGORIES = ["Еда", "Транспорт", "Развлечения", "Коммунальные услуги", "Здоровье", "Одежда", "Образование", "Другое"]

# ================== ОСНОВНОЙ КЛАСС ПРИЛОЖЕНИЯ ==================
class ExpenseTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("Expense Tracker - Трекер личных расходов")
        self.root.geometry("1000x700")
        self.root.resizable(True, True)

        # Список расходов (каждый элемент - словарь)
        self.expenses = []
        self.load_expenses()

        # Создание интерфейса
        self.create_input_form()
        self.create_filter_section()
        self.create_stats_section()
        self.create_expenses_table()

        # Обновление отображения
        self.update_expenses_table()
        self.update_category_filter()

    # ------------------ РАБОТА С JSON ------------------
    def load_expenses(self):
        """Загружает расходы из JSON-файла"""
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r', encoding='utf-8') as f:
                    self.expenses = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.expenses = []
        else:
            self.expenses = []

    def save_expenses(self):
        """Сохраняет расходы в JSON-файл"""
        try:
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.expenses, f, indent=4, ensure_ascii=False)
        except IOError as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить данные: {e}")

    # ------------------ ВАЛИДАЦИЯ ВВОДА ------------------
    def validate_amount(self, amount_str):
        """Проверяет корректность суммы"""
        if not amount_str:
            return False, "Сумма не может быть пустой"
        try:
            amount = float(amount_str)
            if amount <= 0:
                return False, "Сумма должна быть положительным числом"
            if amount > 999999999:
                return False, "Сумма слишком большая (максимум 999,999,999)"
            return True, round(amount, 2)
        except ValueError:
            return False, "Сумма должна быть числом"

    def validate_date(self, date_str):
        """Проверяет корректность даты (формат ГГГГ-ММ-ДД)"""
        if not date_str:
            return False, "Дата не может быть пустой"
        try:
            # Пробуем распарсить дату
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            # Дополнительная проверка на разумные пределы
            if date_obj.year < 1900 or date_obj.year > 2100:
                return False, "Год должен быть между 1900 и 2100"
            return True, date_str
        except ValueError:
            return False, "Неверный формат даты. Используйте ГГГГ-ММ-ДД (например, 2024-12-25)"

    def add_expense(self):
        """Добавляет новый расход после валидации"""
        # Получаем данные из полей ввода
        amount_str = self.amount_entry.get().strip()
        category = self.category_combo.get()
        date_str = self.date_entry.get().strip()

        # Валидация суммы
        is_valid_amount, amount_result = self.validate_amount(amount_str)
        if not is_valid_amount:
            messagebox.showerror("Ошибка", amount_result)
            return
        amount = amount_result

        # Валидация категории
        if not category or category not in CATEGORIES:
            messagebox.showerror("Ошибка", f"Выберите категорию из списка: {', '.join(CATEGORIES)}")
            return

        # Валидация даты
        is_valid_date, date_result = self.validate_date(date_str)
        if not is_valid_date:
            messagebox.showerror("Ошибка", date_result)
            return
        date = date_result

        # Добавляем расход
        new_expense = {
            "amount": amount,
            "category": category,
            "date": date
        }
        self.expenses.append(new_expense)
        self.save_expenses()

        # Очищаем поля ввода
        self.amount_entry.delete(0, END)
        self.category_combo.set("")
        self.date_entry.delete(0, END)

        # Обновляем таблицу и фильтры
        self.update_expenses_table()
        self.update_category_filter()
        self.calculate_total()
        messagebox.showinfo("Успех", f"Расход на сумму {amount:.2f} руб. добавлен")

    # ------------------ ФИЛЬТРАЦИЯ ------------------
    def update_category_filter(self):
        """Обновляет список категорий в фильтре"""
        categories = set([expense["category"] for expense in self.expenses])
        categories = sorted(list(categories))
        categories.insert(0, "Все категории")
        self.filter_category_combo['values'] = categories
        if self.filter_category_combo.get() not in categories:
            self.filter_category_combo.set("Все категории")

    def filter_expenses(self):
        """Возвращает отфильтрованный список расходов"""
        filtered = self.expenses.copy()

        # Фильтрация по категории
        selected_category = self.filter_category_combo.get()
        if selected_category and selected_category != "Все категории":
            filtered = [e for e in filtered if e["category"] == selected_category]

        # Фильтрация по периоду дат
        start_date = self.filter_start_entry.get().strip()
        end_date = self.filter_end_entry.get().strip()

        if start_date:
            is_valid, start_result = self.validate_date(start_date)
            if is_valid:
                filtered = [e for e in filtered if e["date"] >= start_result]
            else:
                messagebox.showwarning("Предупреждение", f"Некорректная начальная дата: {start_date}")

        if end_date:
            is_valid, end_result = self.validate_date(end_date)
            if is_valid:
                filtered = [e for e in filtered if e["date"] <= end_result]
            else:
                messagebox.showwarning("Предупреждение", f"Некорректная конечная дата: {end_date}")

        return filtered

    def apply_filter(self):
        """Применяет фильтры и обновляет таблицу и сумму"""
        self.update_expenses_table()
        self.calculate_total()

    def reset_filter(self):
        """Сбрасывает фильтры"""
        self.filter_category_combo.set("Все категории")
        self.filter_start_entry.delete(0, END)
        self.filter_end_entry.delete(0, END)
        self.update_expenses_table()
        self.calculate_total()

    # ------------------ ПОДСЧЁТ СУММЫ ------------------
    def calculate_total(self):
        """Рассчитывает сумму расходов за отфильтрованный период"""
        filtered_expenses = self.filter_expenses()
        total = sum(expense["amount"] for expense in filtered_expenses)
        self.total_label.config(text=f"Общая сумма: {total:.2f} руб.")

    # ------------------ ОТОБРАЖЕНИЕ ТАБЛИЦЫ ------------------
    def create_expenses_table(self):
        """Создаёт таблицу для отображения расходов"""
        table_frame = LabelFrame(self.root, text="Список расходов", padx=10, pady=10, font=("Arial", 10, "bold"))
        table_frame.pack(pady=10, padx=10, fill="both", expand=True)

        # Создаём Treeview
        columns = ("date", "category", "amount")
        self.expenses_table = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
        
        # Настройка заголовков
        self.expenses_table.heading("date", text="Дата")
        self.expenses_table.heading("category", text="Категория")
        self.expenses_table.heading("amount", text="Сумма (руб.)")
        
        # Настройка ширины колонок
        self.expenses_table.column("date", width=120)
        self.expenses_table.column("category", width=150)
        self.expenses_table.column("amount", width=120)
        
        # Полоса прокрутки
        scrollbar = Scrollbar(table_frame, orient=VERTICAL, command=self.expenses_table.yview)
        self.expenses_table.configure(yscrollcommand=scrollbar.set)
        
        # Упаковка
        self.expenses_table.pack(side=LEFT, fill="both", expand=True)
        scrollbar.pack(side=RIGHT, fill="y")

        # Контекстное меню для удаления записи
        self.context_menu = Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="Удалить запись", command=self.delete_expense)
        self.expenses_table.bind("<Button-3>", self.show_context_menu)

    def update_expenses_table(self):
        """Обновляет данные в таблице на основе фильтрации"""
        # Очищаем таблицу
        for row in self.expenses_table.get_children():
            self.expenses_table.delete(row)

        # Получаем отфильтрованные расходы
        filtered_expenses = self.filter_expenses()

        # Сортируем по дате (новые сверху)
        filtered_expenses.sort(key=lambda x: x["date"], reverse=True)

        # Заполняем таблицу
        for expense in filtered_expenses:
            self.expenses_table.insert("", 0, values=(
                expense["date"],
                expense["category"],
                f"{expense['amount']:.2f}"
            ))

    def delete_expense(self):
        """Удаляет выбранную запись из трекера"""
        selected = self.expenses_table.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите запись для удаления")
            return

        # Получаем данные выбранной записи
        values = self.expenses_table.item(selected[0])['values']
        date = values[0]
        category = values[1]
        amount = float(values[2])

        # Подтверждение удаления
        if messagebox.askyesno("Подтверждение", f"Удалить расход:\nДата: {date}\nКатегория: {category}\nСумма: {amount:.2f} руб."):
            # Находим и удаляем запись из списка
            for i, expense in enumerate(self.expenses):
                if expense["date"] == date and expense["category"] == category and expense["amount"] == amount:
                    del self.expenses[i]
                    break
            
            # Сохраняем изменения
            self.save_expenses()
            
            # Обновляем отображение
            self.update_expenses_table()
            self.update_category_filter()
            self.calculate_total()
            messagebox.showinfo("Успех", "Запись удалена")

    def show_context_menu(self, event):
        """Показывает контекстное меню при правом клике"""
        row_id = self.expenses_table.identify_row(event.y)
        if row_id:
            self.expenses_table.selection_set(row_id)
            self.context_menu.post(event.x_root, event.y_root)

    # ------------------ ПОСТРОЕНИЕ GUI (ФОРМА ВВОДА) ------------------
    def create_input_form(self):
        """Создаёт форму для ввода расходов"""
        input_frame = LabelFrame(self.root, text="Добавление расхода", padx=10, pady=10, font=("Arial", 10, "bold"))
        input_frame.pack(pady=10, padx=10, fill="x")

        # Сумма
        Label(input_frame, text="Сумма (руб.):", width=15, anchor="e").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.amount_entry = Entry(input_frame, width=25)
        self.amount_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.amount_entry.focus()

        # Категория
        Label(input_frame, text="Категория:", width=15, anchor="e").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.category_combo = ttk.Combobox(input_frame, values=CATEGORIES, width=22, state="readonly")
        self.category_combo.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        # Дата
        Label(input_frame, text="Дата (ГГГГ-ММ-ДД):", width=18, anchor="e").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.date_entry = Entry(input_frame, width=25)
        self.date_entry.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        # Подсказка с текущей датой
        today = datetime.now().strftime("%Y-%m-%d")
        self.date_entry.insert(0, today)

        # Кнопка добавления
        Button(input_frame, text="Добавить расход", command=self.add_expense,
               bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), padx=20).grid(row=1, column=2, columnspan=2, pady=10)

    # ------------------ ПОСТРОЕНИЕ GUI (ФИЛЬТРАЦИЯ) ------------------
    def create_filter_section(self):
        """Создаёт секцию фильтрации"""
        filter_frame = LabelFrame(self.root, text="Фильтрация расходов", padx=10, pady=10, font=("Arial", 10, "bold"))
        filter_frame.pack(pady=5, padx=10, fill="x")

        # Фильтр по категории
        Label(filter_frame, text="Категория:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.filter_category_combo = ttk.Combobox(filter_frame, values=["Все категории"], width=20, state="readonly")
        self.filter_category_combo.set("Все категории")
        self.filter_category_combo.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        # Фильтр по диапазону дат
        Label(filter_frame, text="Дата с (ГГГГ-ММ-ДД):").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.filter_start_entry = Entry(filter_frame, width=12)
        self.filter_start_entry.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        Label(filter_frame, text="по (ГГГГ-ММ-ДД):").grid(row=0, column=4, padx=5, pady=5, sticky="e")
        self.filter_end_entry = Entry(filter_frame, width=12)
        self.filter_end_entry.grid(row=0, column=5, padx=5, pady=5, sticky="w")

        # Кнопки фильтрации
        Button(filter_frame, text="Применить фильтр", command=self.apply_filter,
               bg="#2196F3", fg="white").grid(row=1, column=0, columnspan=3, padx=5, pady=5)
        Button(filter_frame, text="Сбросить фильтр", command=self.reset_filter,
               bg="#FF9800", fg="white").grid(row=1, column=3, columnspan=3, padx=5, pady=5)

    # ------------------ ПОСТРОЕНИЕ GUI (СТАТИСТИКА) ------------------
    def create_stats_section(self):
        """Создаёт секцию с общей суммой расходов"""
        stats_frame = LabelFrame(self.root, text="Статистика", padx=10, pady=10, font=("Arial", 10, "bold"))
        stats_frame.pack(pady=5, padx=10, fill="x")

        self.total_label = Label(stats_frame, text="Общая сумма: 0.00 руб.", 
                                 font=("Arial", 12, "bold"), fg="green")
        self.total_label.pack(pady=5)

        # Кнопка для быстрого показа статистики по текущему месяцу
        Button(stats_frame, text="Показать расходы за текущий месяц", 
               command=self.show_current_month_stats,
               bg="#9C27B0", fg="white").pack(pady=5)

    def show_current_month_stats(self):
        """Показывает расходы за текущий месяц"""
        today = datetime.now()
        first_day = datetime(today.year, today.month, 1).strftime("%Y-%m-%d")
        last_day = datetime(today.year, today.month + 1, 1).strftime("%Y-%m-%d") if today.month < 12 \
                   else datetime(today.year + 1, 1, 1).strftime("%Y-%m-%d")
        
        self.filter_start_entry.delete(0, END)
        self.filter_start_entry.insert(0, first_day)
        self.filter_end_entry.delete(0, END)
        self.filter_end_entry.insert(0, last_day)
        self.apply_filter()
        messagebox.showinfo("Информация", f"Показаны расходы за {today.strftime('%B %Y')}")

# ================== ЗАПУСК ПРИЛОЖЕНИЯ ==================
if __name__ == "__main__":
    root = Tk()
    app = ExpenseTracker(root)
    root.mainloop()