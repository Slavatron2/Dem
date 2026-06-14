import tkinter as tk
from tkinter import ttk, filedialog
from db_config import execute_query
from utils import load_image, show_error, show_info, show_question, ensure_images_folder, IMAGES_FOLDER
from PIL import Image
import os


# ============================================================
# ГЛАВНОЕ ПРИЛОЖЕНИЕ
# ============================================================

class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Авторизация - Обувь")
        self.root.geometry("400x400")
        self.root.configure(bg='#FFFFFF')
        self.create_widgets()

    def create_widgets(self):
        font_family = "Times New Roman"

        tk.Label(self.root, text="Добро пожаловать!", font=(font_family, 18, 'bold'), bg='#FFFFFF').pack(pady=20)

        frame = tk.Frame(self.root, bg='#7FFF00', padx=30, pady=20)
        frame.pack(pady=20, padx=40, fill='both')

        tk.Label(frame, text="Логин:", font=(font_family, 12), bg='#7FFF00').grid(row=0, column=0, pady=5)
        self.login_entry = tk.Entry(frame, font=(font_family, 12), width=25)
        self.login_entry.grid(row=0, column=1, pady=5, padx=10)

        tk.Label(frame, text="Пароль:", font=(font_family, 12), bg='#7FFF00').grid(row=1, column=0, pady=5)
        self.password_entry = tk.Entry(frame, font=(font_family, 12), width=25, show="*")
        self.password_entry.grid(row=1, column=1, pady=5, padx=10)

        tk.Button(frame, text="Войти", font=(font_family, 12, 'bold'), bg='#00FA9A', command=self.login).grid(row=2,
                                                                                                              column=0,
                                                                                                              columnspan=2,
                                                                                                              pady=15)

        tk.Button(self.root, text="Продолжить как гость", font=(font_family, 10), bg='#FFFFFF',
                  command=self.guest).pack(pady=10)

    def login(self):
        login = self.login_entry.get().strip()
        password = self.password_entry.get().strip()

        query = "SELECT u.UserID, u.FullName, r.RoleName FROM Users u JOIN Roles r ON u.RoleID = r.RoleID WHERE u.Login=%s AND u.Password=%s"
        result = execute_query(query, (login, password), fetch=True)

        if result:
            self.root.destroy()
            root = tk.Tk()
            MainWindow(root, result[0])
            root.mainloop()
        else:
            show_error("Ошибка", "Неверный логин или пароль")

    def guest(self):
        self.root.destroy()
        root = tk.Tk()
        MainWindow(root, {'UserID': 0, 'FullName': 'Гость', 'RoleName': 'Гость'})
        root.mainloop()


class MainWindow:
    def __init__(self, root, user):
        self.root = root
        self.user = user
        self.root.title(f"Магазин обуви - {user['FullName']}")
        self.root.geometry("1300x650")
        self.root.configure(bg='#FFFFFF')

        self.all_products = []
        self.filtered_products = []
        self.photos = {}

        # Переменные для фильтров
        self.search_var = tk.StringVar()
        self.search_var.trace('w', self.apply_filters)
        self.sort_var = tk.StringVar(value="none")
        self.sort_var.trace('w', self.apply_filters)
        self.supplier_var = tk.StringVar(value="Все поставщики")
        self.supplier_var.trace('w', self.apply_filters)

        self.create_widgets()
        self.load_products()
        self.load_suppliers()

    def create_widgets(self):
        font_family = "Times New Roman"

        # Верхняя панель
        top = tk.Frame(self.root, bg='#7FFF00', height=45)
        top.pack(fill='x')
        tk.Label(top, text=f"Пользователь: {self.user['FullName']}", font=(font_family, 11, 'bold'), bg='#7FFF00').pack(
            side='right', padx=15, pady=10)
        tk.Button(top, text="Выйти", font=(font_family, 10), bg='#00FA9A', command=self.logout).pack(side='right',
                                                                                                     padx=10, pady=5)

        tk.Label(self.root, text="Каталог обуви", font=(font_family, 20, 'bold'), bg='#FFFFFF').pack(pady=10)

        # Фильтры (только для менеджера и админа)
        if self.user['RoleName'] in ['Менеджер', 'Администратор']:
            filter_frame = tk.Frame(self.root, bg='#FFFFFF')
            filter_frame.pack(pady=10)

            tk.Label(filter_frame, text="Поиск:", font=(font_family, 11), bg='#FFFFFF').pack(side='left', padx=5)
            tk.Entry(filter_frame, textvariable=self.search_var, font=(font_family, 11), width=25).pack(side='left',
                                                                                                        padx=5)

            tk.Label(filter_frame, text="Сортировка:", font=(font_family, 11), bg='#FFFFFF').pack(side='left', padx=15)
            ttk.Combobox(filter_frame, textvariable=self.sort_var, values=["none", "по возрастанию", "по убыванию"],
                         width=15).pack(side='left', padx=5)

            tk.Label(filter_frame, text="Поставщик:", font=(font_family, 11), bg='#FFFFFF').pack(side='left', padx=15)
            self.supplier_combo = ttk.Combobox(filter_frame, textvariable=self.supplier_var, width=20)
            self.supplier_combo.pack(side='left', padx=5)

            if self.user['RoleName'] == 'Администратор':
                tk.Button(filter_frame, text="+ Добавить товар", font=(font_family, 11, 'bold'), bg='#00FA9A',
                          command=self.add_product).pack(side='right', padx=20)

        # Кнопка заказов для менеджера/админа
        if self.user['RoleName'] in ['Менеджер', 'Администратор']:
            tk.Button(self.root, text="📦 Заказы", font=(font_family, 12, 'bold'), bg='#00FA9A',
                      command=self.open_orders).pack(pady=5)

        # Таблица товаров
        self.create_treeview()

        tk.Button(self.root, text="← Назад", font=(font_family, 11), bg='#7FFF00', command=self.back).pack(pady=10,
                                                                                                           anchor='w',
                                                                                                           padx=20)

    def create_treeview(self):
        frame = tk.Frame(self.root)
        frame.pack(fill='both', expand=True, padx=20, pady=10)

        columns = (
        'photo', 'category', 'name', 'desc', 'manufacturer', 'supplier', 'price', 'unit', 'stock', 'discount')
        self.tree = ttk.Treeview(frame, columns=columns, show='headings', height=15)

        headings = ['Фото', 'Категория', 'Наименование', 'Описание', 'Производитель', 'Поставщик', 'Цена', 'Ед.изм',
                    'Кол-во', 'Скидка']
        widths = [80, 100, 130, 180, 100, 100, 100, 70, 80, 70]

        for col, head, w in zip(columns, headings, widths):
            self.tree.heading(col, text=head)
            self.tree.column(col, width=w)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)

        self.tree.grid(row=0, column=0, sticky='nsew')
        scroll.grid(row=0, column=1, sticky='ns')
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        if self.user['RoleName'] == 'Администратор':
            self.tree.bind('<Double-1>', self.edit_product)

    def load_products(self):
        print("=== ЗАГРУЗКА ТОВАРОВ ===")
        query = "SELECT * FROM Products"
        self.all_products = execute_query(query, fetch=True) or []
        print(f"Найдено товаров: {len(self.all_products)}")
        if len(self.all_products) > 0:
            print(
                f"Первый товар: {self.all_products[0].get('ProductName')}, фото: {self.all_products[0].get('PhotoPath')}")
        self.apply_filters()

    def load_suppliers(self):
        print("=== ЗАГРУЗКА ПОСТАВЩИКОВ ===")
        query = "SELECT DISTINCT Supplier FROM Products WHERE Supplier IS NOT NULL AND Supplier != ''"
        suppliers = execute_query(query, fetch=True) or []
        print(f"Найдено поставщиков в БД: {len(suppliers)}")
        for s in suppliers:
            print(f"  - {s['Supplier']}")

        supplier_list = ["Все поставщики"] + [s['Supplier'] for s in suppliers if s['Supplier']]
        print(f"Список для combobox: {supplier_list}")

        if hasattr(self, 'supplier_combo'):
            self.supplier_combo['values'] = supplier_list
            self.supplier_var.set("Все поставщики")

    def apply_filters(self, *args):
        search = self.search_var.get().lower()
        sort = self.sort_var.get()
        supplier = self.supplier_var.get()

        filtered = self.all_products.copy()

        if search:
            filtered = [p for p in filtered if
                        search in (p['ProductName'] or '').lower() or
                        search in (p['Description'] or '').lower() or
                        search in (p['Supplier'] or '').lower() or
                        search in (p['Manufacturer'] or '').lower()]

        if supplier != "Все поставщики":
            filtered = [p for p in filtered if p['Supplier'] == supplier]

        if sort == "по возрастанию":
            filtered.sort(key=lambda x: x['StockQuantity'])
        elif sort == "по убыванию":
            filtered.sort(key=lambda x: x['StockQuantity'], reverse=True)

        self.filtered_products = filtered
        self.display_products()

    def display_products(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for p in self.filtered_products:
            final_price = p['Price'] * (100 - p['Discount']) / 100
            if p['Discount'] > 0:
                price_text = f"{int(p['Price'])}₽\n{int(final_price)}₽"
            else:
                price_text = f"{int(p['Price'])}₽"

            tags = []
            if p['Discount'] > 15:
                tags.append('high')
            if p['StockQuantity'] == 0:
                tags.append('zero')

            item = self.tree.insert('', 'end', values=(
                '', p['Category'] or '', p['ProductName'] or '',
                (p['Description'] or '')[:40], p['Manufacturer'] or '',
                p['Supplier'] or '', price_text, p['Unit'] or 'шт.',
                p['StockQuantity'], f"{p['Discount']}%"
            ), tags=tags)

            self.tree.set(item, '#0', p['Article'])
            self.load_photo(item, p['PhotoPath'])

        self.tree.tag_configure('high', background='#2E8B57', foreground='white')
        self.tree.tag_configure('zero', background='#ADD8E6')

    def load_photo(self, item_id, photo_path):
        print(f"Загрузка фото для: {photo_path}")

        img_path = None
        if photo_path:
            img_path = os.path.join(IMAGES_FOLDER, photo_path)
            print(f"  Путь: {img_path}, существует: {os.path.exists(img_path)}")
            if not os.path.exists(img_path):
                img_path = None

        if not img_path:
            img_path = os.path.join(IMAGES_FOLDER, "picture.png")
            print(f"  Пробуем заглушку: {img_path}, существует: {os.path.exists(img_path)}")

        if os.path.exists(img_path):
            try:
                img = Image.open(img_path)
                img = img.resize((70, 55), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self.photos[item_id] = photo
                self.tree.item(item_id, image=photo)
                print(f"  ✅ Фото загружено!")
            except Exception as e:
                print(f"  ❌ Ошибка: {e}")
        else:
            print(f"  ❌ Файл не найден: {img_path}")

    def add_product(self):
        ProductForm(self.root, self.user, self)

    def edit_product(self, event):
        selected = self.tree.selection()
        if selected:
            article = self.tree.set(selected[0], '#0')
            product = next((p for p in self.all_products if p['Article'] == article), None)
            if product:
                ProductForm(self.root, self.user, self, product)

    def open_orders(self):
        OrdersWindow(self.root, self.user, self)

    def logout(self):
        if show_question("Выход", "Вы уверены?"):
            self.root.destroy()
            root = tk.Tk()
            LoginWindow(root)
            root.mainloop()

    def back(self):
        self.logout()

    def refresh(self):
        self.load_products()
        self.load_suppliers()


class ProductForm:
    def __init__(self, parent, user, main_window, product=None):
        self.main_window = main_window
        self.product = product
        self.photo_path = None

        self.window = tk.Toplevel(parent)
        title = "Редактирование товара" if product else "Добавление товара"
        self.window.title(title)
        self.window.geometry("500x650")
        self.window.configure(bg='#FFFFFF')

        self.create_widgets()
        if product:
            self.fill_fields()

    def create_widgets(self):
        font = "Times New Roman"
        frame = tk.Frame(self.window, bg='#7FFF00', padx=30, pady=20)
        frame.pack(pady=20, padx=40, fill='both')

        fields = [("Наименование:", "name"), ("Категория:", "category"), ("Описание:", "desc"),
                  ("Производитель:", "manufacturer"), ("Поставщик:", "supplier"), ("Цена:", "price"),
                  ("Ед.измерения:", "unit"), ("Кол-во:", "stock"), ("Скидка %:", "discount")]

        self.entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(frame, text=label, font=(font, 11), bg='#7FFF00').grid(row=i, column=0, sticky='w', pady=3)
            if key == 'desc':
                self.entries[key] = tk.Text(frame, font=(font, 10), width=30, height=3)
                self.entries[key].grid(row=i, column=1, pady=3, padx=10)
            else:
                self.entries[key] = tk.Entry(frame, font=(font, 11), width=30)
                self.entries[key].grid(row=i, column=1, pady=3, padx=10)

        # Фото
        row = len(fields)
        tk.Label(frame, text="Фото:", font=(font, 11), bg='#7FFF00').grid(row=row, column=0, sticky='w', pady=3)
        self.photo_label = tk.Label(frame, text="Не выбрано", font=(font, 9), bg='#FFFFFF', width=25, relief='solid')
        self.photo_label.grid(row=row, column=1, pady=3, padx=10)
        tk.Button(frame, text="Выбрать", font=(font, 10), bg='#00FA9A', command=self.select_photo).grid(row=row + 1,
                                                                                                        column=1,
                                                                                                        pady=5)

        # Кнопки
        btn_frame = tk.Frame(self.window, bg='#FFFFFF')
        btn_frame.pack(pady=15)
        tk.Button(btn_frame, text="Сохранить", font=(font, 12, 'bold'), bg='#00FA9A', command=self.save).pack(
            side='left', padx=20)
        tk.Button(btn_frame, text="Отмена", font=(font, 12), bg='#7FFF00', command=self.window.destroy).pack(
            side='left', padx=20)

    def fill_fields(self):
        self.entries['name'].insert(0, self.product['ProductName'] or '')
        self.entries['category'].insert(0, self.product['Category'] or '')
        self.entries['manufacturer'].insert(0, self.product['Manufacturer'] or '')
        self.entries['supplier'].insert(0, self.product['Supplier'] or '')
        self.entries['price'].insert(0, str(self.product['Price']) if self.product['Price'] else '')
        self.entries['unit'].insert(0, self.product['Unit'] or 'шт.')
        self.entries['stock'].insert(0, str(self.product['StockQuantity']) if self.product['StockQuantity'] else '')
        self.entries['discount'].insert(0, str(self.product['Discount']) if self.product['Discount'] else '0')
        self.entries['desc'].insert('1.0', self.product['Description'] or '')

        if self.product['PhotoPath']:
            self.photo_label.config(text=self.product['PhotoPath'])

    def select_photo(self):
        path = filedialog.askopenfilename(title="Выберите фото", filetypes=[("Images", "*.jpg *.png")])
        if path:
            self.photo_path = path
            self.photo_label.config(text=os.path.basename(path))

    def save(self):
        name = self.entries['name'].get().strip()
        category = self.entries['category'].get().strip()
        manufacturer = self.entries['manufacturer'].get().strip()
        supplier = self.entries['supplier'].get().strip()
        unit = self.entries['unit'].get().strip() or 'шт.'
        desc = self.entries['desc'].get('1.0', 'end').strip()

        try:
            price = float(self.entries['price'].get().strip())
            stock = int(self.entries['stock'].get().strip())
            discount = int(self.entries['discount'].get().strip())
        except:
            show_error("Ошибка", "Проверьте цену, количество и скидку")
            return

        if self.product:  # Редактирование
            photo = self.product['PhotoPath']
            if self.photo_path:
                ext = os.path.splitext(self.photo_path)[1]
                photo = f"{self.product['Article']}{ext}"
                img = Image.open(self.photo_path)
                img = img.resize((300, 200), Image.Resampling.LANCZOS)
                img.save(os.path.join(IMAGES_FOLDER, photo))

            query = """UPDATE Products SET ProductName=%s, Category=%s, Description=%s, Manufacturer=%s,
                      Supplier=%s, Price=%s, Unit=%s, StockQuantity=%s, Discount=%s, PhotoPath=%s WHERE Article=%s"""
            params = (
            name, category, desc, manufacturer, supplier, price, unit, stock, discount, photo, self.product['Article'])
        else:  # Добавление
            import re
            result = execute_query("SELECT MAX(Article) as max_a FROM Products", fetch=True)
            num = 1
            if result and result[0]['max_a']:
                nums = re.findall(r'\d+', result[0]['max_a'])
                if nums:
                    num = int(nums[-1]) + 1
            article = f"T{num:04d}"

            photo = None
            if self.photo_path:
                ext = os.path.splitext(self.photo_path)[1]
                photo = f"{article}{ext}"
                img = Image.open(self.photo_path)
                img = img.resize((300, 200), Image.Resampling.LANCZOS)
                img.save(os.path.join(IMAGES_FOLDER, photo))

            query = """INSERT INTO Products (Article, ProductName, Category, Description, Manufacturer,
                      Supplier, Price, Unit, StockQuantity, Discount, PhotoPath)
                      VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
            params = (article, name, category, desc, manufacturer, supplier, price, unit, stock, discount, photo)

        result = execute_query(query, params, commit=True)
        if result is not None:
            show_info("Успех", "Товар сохранен")
            self.main_window.refresh()
            self.window.destroy()
        else:
            show_error("Ошибка", "Не удалось сохранить")


class OrdersWindow:
    def __init__(self, parent, user, main_window):
        self.main_window = main_window
        self.window = tk.Toplevel(parent)
        self.window.title(f"Заказы - {user['FullName']}")
        self.window.geometry("1100x450")
        self.window.configure(bg='#FFFFFF')

        tk.Label(self.window, text="Список заказов", font=("Times New Roman", 18, 'bold'), bg='#FFFFFF').pack(pady=10)

        if user['RoleName'] == 'Администратор':
            tk.Button(self.window, text="+ Добавить заказ", font=("Times New Roman", 11, 'bold'), bg='#00FA9A',
                      command=self.add_order).pack(pady=5)

        self.create_treeview()
        self.load_orders()

        tk.Button(self.window, text="← Назад", font=("Times New Roman", 11), bg='#7FFF00',
                  command=self.window.destroy).pack(pady=10)

    def create_treeview(self):
        frame = tk.Frame(self.window)
        frame.pack(fill='both', expand=True, padx=20, pady=10)

        columns = ('number', 'date', 'delivery', 'address', 'client', 'code', 'status')
        self.tree = ttk.Treeview(frame, columns=columns, show='headings', height=15)

        headings = ['Номер', 'Дата заказа', 'Дата доставки', 'Адрес выдачи', 'Клиент', 'Код', 'Статус']
        widths = [80, 100, 100, 350, 180, 80, 100]

        for col, head, w in zip(columns, headings, widths):
            self.tree.heading(col, text=head)
            self.tree.column(col, width=w)

        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky='nsew')
        scroll.grid(row=0, column=1, sticky='ns')
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

    def load_orders(self):
        query = "SELECT * FROM OrdersView"
        orders = execute_query(query, fetch=True) or []
        for o in orders:
            self.tree.insert('', 'end', values=(
                o['OrderNumber'], o['OrderDate'], o['DeliveryDate'],
                o['PickupPointAddress'], o['ClientName'], o['PickupCode'], o['Status']
            ))

    def add_order(self):
        show_info("Инфо", "Форма добавления заказа (упрощенно)")


# ============================================================
# ЗАПУСК
# ============================================================

if __name__ == "__main__":
    ensure_images_folder()

    # Вывод текущей директории
    print(f"Текущая директория: {os.getcwd()}")
    print(f"Папка images существует: {os.path.exists('images')}")
    if os.path.exists('images'):
        print(f"Файлы в images: {os.listdir('images')}")

    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()