import os
from PIL import Image, ImageTk
from tkinter import messagebox

IMAGES_FOLDER = "images"


def ensure_images_folder():
    if not os.path.exists(IMAGES_FOLDER):
        os.makedirs(IMAGES_FOLDER)


def load_image(image_path, size=(80, 60)):
    """Загружает и изменяет размер изображения"""
    try:
        if not image_path or not os.path.exists(image_path):
            image_path = os.path.join(IMAGES_FOLDER, "picture.png")
            if not os.path.exists(image_path):
                return None

        img = Image.open(image_path)
        img = img.resize(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)
    except:
        return None


def show_error(title, msg):
    messagebox.showerror(title, msg)


def show_info(title, msg):
    messagebox.showinfo(title, msg)


def show_question(title, msg):
    return messagebox.askyesno(title, msg)