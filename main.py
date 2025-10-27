import sqlite3
import os
import threading
from datetime import datetime
from tkinter import filedialog
from PIL import Image, ImageTk
import customtkinter
from plyer import notification

# Настройка внешнего вида приложения
customtkinter.set_appearance_mode("System")
customtkinter.set_default_color_theme("blue")

# Подключение к базе данных с обработкой ошибок
db_path = 'mainV3.db'

try:
    # Проверка валидности базы
    test_conn = sqlite3.connect(db_path)
    test_conn.execute("SELECT * FROM sqlite_master LIMIT 1")
    test_conn.close()
except:
    # Создаем новую базу при ошибке
    open(db_path, 'w').close()

try:
    conn = sqlite3.connect(db_path, timeout=10)
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS image (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day INTEGER,
        image_path TEXT
    )
    ''')
    conn.commit()
except sqlite3.Error as e:
    print(f"Critical database error: {e}")
    # Экстренное создание новой базы
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE image (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day INTEGER,
        image_path TEXT
    )
    ''')
    conn.commit()


# Функции для загрузки и сохранения текста
def load_text(day):
    file_path = f'saved_text_{day}.txt'
    if os.path.exists(file_path):
        with open(file_path, "r", encoding='utf-8') as file:
            return file.read()
    return ""


def save_text(day, text_widget):
    text_to_save = text_widget.get("1.0", customtkinter.END)
    with open(f'saved_text_{day}.txt', "w", encoding='utf-8') as file:
        file.write(text_to_save)


# Функция для создания напоминания
def create_reminder(title, date, reminder_time):
    reminder_datetime = datetime.strptime(f"{date} {reminder_time}", "%Y-%m-%d %H:%M")

    def reminder_thread():
        while True:
            now = datetime.now()
            if now >= reminder_datetime:
                notification.notify(
                    title="Напоминание",
                    message=title,
                    timeout=10
                )
                break
            threading.Event().wait(60)

    threading.Thread(target=reminder_thread, daemon=True).start()


# Функция для окна уведомлений
def noti_window():
    def set_reminder():
        if txtName.get() and txtData.get() and txtTime.get():
            create_reminder(txtName.get(), txtData.get(), txtTime.get())
            txtName.delete(0, "end")
            txtData.delete(0, "end")
            txtTime.delete(0, "end")

    notiWin = customtkinter.CTkToplevel()
    notiWin.geometry("300x250")
    notiWin.title("Notification")

    lblNotification = customtkinter.CTkLabel(notiWin, text='Создать напоминание', height=40,
                                             font=customtkinter.CTkFont(size=15, weight='bold'))
    lblNotification.pack(side='top')

    frmName = customtkinter.CTkFrame(notiWin, fg_color="transparent")
    frmName.pack(side='top', anchor='e')
    lblName = customtkinter.CTkLabel(frmName, text="Название", height=40)
    lblName.grid(row=0, column=0, padx=5, pady=5)
    txtName = customtkinter.CTkEntry(frmName)
    txtName.grid(row=0, column=1, padx=5, pady=5)

    frmData = customtkinter.CTkFrame(notiWin, fg_color="transparent")
    frmData.pack(side='top', anchor='e')
    lblData = customtkinter.CTkLabel(frmData, text='Дата(ГГГГ-ММ-ДД)', height=40)
    lblData.grid(row=0, column=0, padx=5, pady=5)
    txtData = customtkinter.CTkEntry(frmData, placeholder_text="2000-02-20")
    txtData.grid(row=0, column=1, padx=5, pady=5)

    frmTime = customtkinter.CTkFrame(notiWin, fg_color="transparent")
    frmTime.pack(side='top', anchor='e')
    lblTime = customtkinter.CTkLabel(frmTime, text='Время', height=40)
    lblTime.grid(row=0, column=0, padx=5, pady=5)
    txtTime = customtkinter.CTkEntry(frmTime, placeholder_text="20:20")
    txtTime.grid(row=0, column=1, padx=5, pady=5)

    butn = customtkinter.CTkButton(notiWin, text='Создать', command=set_reminder)
    butn.pack(side='top', anchor='center')


# Функция для удаления изображения
def delete_image(file_path, day, window):
    with sqlite3.connect("mainV3.db") as db:
        cursor = db.cursor()
        cursor.execute("DELETE FROM image WHERE image_path = ?", (file_path,))
        db.commit()

    # Закрываем окно с изображением
    window.destroy()

    # Обновляем интерфейс, удаляя кнопку с изображением
    for widget in frames[day].frmScrollImg.winfo_children():
        if hasattr(widget, 'image_path') and widget.image_path == file_path:
            widget.destroy()


# Функция для открытия изображения
def open_image(file_path, day):
    new_window = customtkinter.CTkToplevel()
    new_window.title("Изображение")

    # Кнопка для удаления изображения
    btnDellImg = customtkinter.CTkButton(new_window, text="Удалить",
                                         command=lambda: delete_image(file_path, day, new_window))
    btnDellImg.pack(side='top', pady=10, padx=10)

    # Отображение изображения
    img = Image.open(file_path)
    img = ImageTk.PhotoImage(img)
    label = customtkinter.CTkLabel(new_window, image=img, text='')
    label.image = img
    label.pack(side='top')


# Функция для добавления изображения
def add_image(day):
    file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg;*.jpeg;*.png;*.gif")])
    if file_path:
        # Сохраняем изображение в папку приложения и записываем относительный путь
        app_image_dir = "images"
        os.makedirs(app_image_dir, exist_ok=True)
        file_name = os.path.basename(file_path)
        dest_path = os.path.join(app_image_dir, file_name)

        # Копируем изображение в папку приложения
        import shutil
        shutil.copy(file_path, dest_path)

        with sqlite3.connect("mainV3.db") as db:
            cursor = db.cursor()
            cursor.execute("INSERT INTO image (day, image_path) VALUES (?, ?)", (day, dest_path))
            db.commit()

        # Загрузка и отображение изображения
        img = Image.open(dest_path)
        img.thumbnail((100, 100))
        img = ImageTk.PhotoImage(img)

        frmAAA = customtkinter.CTkFrame(frames[day].frmScrollImg)
        frmAAA.pack(side='left')

        imgBut = customtkinter.CTkButton(frmAAA, width=30, height=30, image=img, text='', fg_color="transparent",
                                         command=lambda fp=dest_path: open_image(fp, day))
        imgBut.image_path = dest_path
        imgBut.pack(side="top", padx=5, pady=5)


# Функция для загрузки изображений из базы данных
def load_images(day):
    with sqlite3.connect("mainV3.db") as db:
        cursor = db.cursor()
        cursor.execute("SELECT image_path FROM image WHERE day = ?", (day,))
        rows = cursor.fetchall()
        for row in rows:
            file_path = row[0]
            if not os.path.exists(file_path):
                continue  # Пропускаем отсутствующие файлы
            try:
                img = Image.open(file_path)
                img.thumbnail((100, 100))
                img = ImageTk.PhotoImage(img)

                frmAAA = customtkinter.CTkFrame(frames[day].frmScrollImg)
                frmAAA.pack(side='left')

                imgBut = customtkinter.CTkButton(frmAAA, width=30, height=30, image=img, text='',
                                                 fg_color="transparent",
                                                 command=lambda fp=file_path: open_image(fp, day))
                imgBut.image_path = file_path
                imgBut.pack(side="top", padx=5, pady=5)
            except Exception as e:
                print(f"Ошибка загрузки изображения {file_path}: {e}")


window = customtkinter.CTk()
window.geometry("700x600")
window.grid_rowconfigure(0, weight=1)
window.grid_columnconfigure(1, weight=1)

# Навигационная панель
navigation_frame = customtkinter.CTkFrame(window, corner_radius=0)
navigation_frame.grid(row=0, column=0, sticky="nsew")
navigation_frame.grid_rowconfigure(8, weight=1)

# Создание кнопок навигации
days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
for i, day in enumerate(days):
    button = customtkinter.CTkButton(navigation_frame, corner_radius=0, height=40, border_spacing=10, text=day,
                                     fg_color="transparent", text_color=("gray10", "gray90"),
                                     hover_color=("gray70", "gray30"),
                                     anchor="w", command=lambda d=day.lower(): select_frame_by_name(d))
    button.grid(row=i, column=0, sticky="ew")

notification_button = customtkinter.CTkButton(navigation_frame, corner_radius=0, height=40, border_spacing=10,
                                              text="Создать напоминание",
                                              fg_color="#4E51D8", text_color=("gray10", "gray90"),
                                              hover_color=("gray70", "gray30"),
                                              anchor="w", command=noti_window)
notification_button.grid(row=7, column=0, sticky="ew")

# Кнопка переключения темы
def toggle_theme():
    current_mode = customtkinter.get_appearance_mode()
    if current_mode == "Dark":
        new_mode = "Light"
        button_text = "Темная тема"
    else:
        new_mode = "Dark"
        button_text = "Светлая тема"
    customtkinter.set_appearance_mode(new_mode)
    theme_button.configure(text=button_text)

theme_button = customtkinter.CTkButton(
    navigation_frame,
    corner_radius=0,
    height=40,
    border_spacing=10,
    text="Темная тема" if customtkinter.get_appearance_mode() != "Dark" else "Светлая тема",
    fg_color="transparent",
    text_color=("gray10", "gray90"),
    hover_color=("gray70", "gray30"),
    anchor="w",
    command=toggle_theme
)
theme_button.grid(row=8, column=0, sticky="s")


# Основной фрейм для дней
frames = {}
for day in days:
    frame = customtkinter.CTkFrame(window, corner_radius=0, fg_color="transparent")
    frames[day.lower()] = frame

    btnFrame = customtkinter.CTkFrame(frame, fg_color="transparent", height=40)
    btnFrame.pack(side='top')
    btnSave = customtkinter.CTkButton(btnFrame, text="Сохранить",
                                      command=lambda d=day.lower(): save_text(d, frames[d].text_widget))
    btnSave.grid(row=0, column=0, pady=(10, 0), padx=5)

    lbl = customtkinter.CTkLabel(frame, text="Описание", height=40)
    lbl.pack(side='top')

    text_widget = customtkinter.CTkTextbox(frame, width=500, height=300)
    text_widget.pack(side='top')
    frames[day.lower()].text_widget = text_widget

    # Загрузка текста из файла при запуске
    text_widget.insert("1.0", load_text(day.lower()))

    frmImg = customtkinter.CTkFrame(frame)
    frmImg.pack(side='top', pady=10)

    btnAddImg = customtkinter.CTkButton(frmImg, width=35, height=35, text='+',
                                        command=lambda d=day.lower(): add_image(d))
    btnAddImg.grid(row=0, column=0)

    frmScrollImg = customtkinter.CTkScrollableFrame(frmImg, height=95, width=400, orientation='horizontal')
    frmScrollImg.grid(row=0, column=1, padx=(10, 5), pady=10)
    frames[day.lower()].frmScrollImg = frmScrollImg

    # Загрузка изображений при запуске
    load_images(day.lower())


# Функция для выбора фрейма
def select_frame_by_name(name):
    for day, frame in frames.items():
        if day == name:
            frame.grid(row=0, column=1, sticky="nsew")
        else:
            frame.grid_forget()




window.mainloop()