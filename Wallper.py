"""
Программа улучшенного слайд-шоу обоев на рабочий стол

Имеет возможность определять время года и часть дня для установки подходящих изображений
Строит изображение по размерам и положениям нескольких мониторов
"""

import ctypes
import os
import random
import sys
import time
import winreg

from datetime import datetime, timedelta
from PIL import Image
from screeninfo import get_monitors










if getattr(sys, 'frozen', False):
    app_data_path = os.getenv('LOCALAPPDATA')
    WALLPAPER_PATH = os.path.join(app_data_path, 'Wallper', 'Обои')
    ACTUAL_IMAGE_PATH = os.path.join(app_data_path, 'Wallper', "Actual image")
else:
    WALLPAPER_PATH = os.path.join(os.getcwd(), "Обои")
    ACTUAL_IMAGE_PATH = os.path.join(os.getcwd(), "Actual image")

SEASONS = {
    "Зима": [12, 1, 2],
    "Весна": [3, 4, 5],
    "Лето": [6, 7, 8],
    "Осень": [9, 10, 11],
}

PART_DAY = {
    "Утро": range(6, 12),
    "День": range(12, 18),
    "Вечер": range(18, 24),
    "Ночь": range(0, 6),
}





def creating_wallpaper_folders():
    # Создание папок сезонов и частей суток

    for season in SEASONS:
        for part_day in PART_DAY:
            path = os.path.join(WALLPAPER_PATH, season, part_day)

            os.makedirs(path, exist_ok=True)



def background_image_position():
    # Установка положения фона в настройках Windows 10 на "Расширение"

    path = r"Control Panel\Desktop"

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_READ) as key:
        style, _ = winreg.QueryValueEx(key, "WallpaperStyle")
        tile, _ = winreg.QueryValueEx(key, "TileWallpaper")

    if (style != "22") or (tile != "0"):
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "WallpaperStyle", 0, winreg.REG_SZ, "22")
            winreg.SetValueEx(key, "TileWallpaper", 0, winreg.REG_SZ, "0")

        ctypes.windll.user32.SystemParametersInfoW(20, 0, None, 1 | 2)



def get_current_season() -> str:
    '''
    Получение актуального сезона

    :return season: актуальный сезон
    '''

    month_now = datetime.now().month

    for season, months in SEASONS.items():
        if month_now in months:
            return season



def get_current_part_day() -> str:
    '''
    Получение актуальной части суток

    :return part_day: актуальная часть суток
    '''

    hour_now = datetime.now().hour

    for part_day, hours in PART_DAY.items():
        if hour_now in hours:
            return part_day



def get_monitors_rects() -> list:
    '''
    Получение положений и размеров мониторов

    :return rects_monitors: rects мониторов
    '''

    monitors = get_monitors()

    if not monitors:
        sys.exit()

    rects_monitors = [
        {
            "x": m.x,
            "y": m.y,
            "w": m.width,
            "h": m.height
        }
        for m in monitors
    ]

    return rects_monitors



def get_virtual_bounds(monitors: list):
    '''
    Получение границ виртуального рабочего стола

    :param monitors: положения и размеры мониторов
    :return min_x, min_y, max_x, max_y: границы виртуального рабочего стола
    '''

    min_x = min(m["x"] for m in monitors)
    min_y = min(m["y"] for m in monitors)

    max_x = max(m["x"] + m["w"] for m in monitors)
    max_y = max(m["y"] + m["h"] for m in monitors)

    return min_x, min_y, max_x, max_y



def build_wallpaper(folder: str, monitors: list) -> str:
    '''
    Построение единых обоев для рабочего стола

    :param folder: путь выбранной папки обоев
    :param monitors: положение и размеры мониторов
    :return finished_image_path: путь построеных обоев
    '''

    images = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith((".jpg", ".png"))]

    if not images:
        images = ["C:\Windows\Web\Wallpaper\Windows\img0.jpg"]

    if len(images) >= len(monitors):
        selected_images = random.sample(images, len(monitors))
    else:
        selected_images = [images[0]] * len(monitors)

    min_x, min_y, max_x, max_y = get_virtual_bounds(monitors)

    canvas_width = max_x - min_x
    canvas_height = max_y - min_y

    canvas = Image.new("RGB", (canvas_width, canvas_height))

    for i, m in enumerate(monitors):
        img = Image.open(selected_images[i])

        img = img.resize((m["w"], m["h"]), Image.LANCZOS)

        x = m["x"] - min_x
        y = m["y"] - min_y

        canvas.paste(img, (x, y))

    if not(os.path.isdir("Actual image")):
        os.makedirs(ACTUAL_IMAGE_PATH, exist_ok=True)

    finished_image_path = os.path.join(ACTUAL_IMAGE_PATH, "actl_img.jpg")
    canvas.save(finished_image_path, "JPEG", quality=95)

    return finished_image_path



def set_wallpaper(image_path: str):
    '''
    Установка единого изображения на рабочий стол

    :param image_path: путь к изображению
    '''

    ctypes.windll.user32.SystemParametersInfoW(20, 0, image_path, 3)



def change_wallpaper():
    season = get_current_season()
    part_day = get_current_part_day()

    selected_folder = os.path.join(WALLPAPER_PATH, season, part_day)
    monitors = get_monitors_rects()

    actual_image = build_wallpaper(selected_folder, monitors)

    if actual_image:
        set_wallpaper(actual_image)



def wait_until_next_hour():
    # Установка ожидания до следующего часа

    now = datetime.now()
    next_hour = (now + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    seconds = (next_hour - now).total_seconds()

    time.sleep(seconds)



def main():
    if not (os.path.isdir("Обои")):
        creating_wallpaper_folders()

    background_image_position()

    while True:
        change_wallpaper()
        wait_until_next_hour()





if __name__ == "__main__":
    main()
