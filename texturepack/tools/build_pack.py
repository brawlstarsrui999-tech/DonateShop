#!/usr/bin/env python3
"""
Сборка текстурпака DonateShop Purple (Minecraft 1.21.11, pack_format 75)
из авторских картинок texturepack/source/:

    background.png   — фон окна 3x9 (нарисован целиком: рамка, шапка, ячейки, полоса «Инвентарь»)
    label_shop.png   — надпись DONATE SHOP   (главное меню)
    label_ranks.png  — надпись RANKS         (привилегии)
    label_items.png  — надпись ITEMS         (предметы)
    label_time.png   — надпись DURATION      (выбор срока)
    label_buy.png    — надпись CONFIRM       (подтверждение покупки)

Скрипт ничего не перерисовывает: фон только масштабируется кусками так, чтобы его ячейки
встали ровно на ячейки игры (сетка у картинки неравномерная), надписи копируются как есть.

    pip install pillow
    python3 texturepack/tools/build_pack.py

Результат: texturepack/DonateShop-Purple/ и texturepack/DonateShop-Purple.zip
"""
import json
import os
import shutil
import zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "source")
PACK = os.path.join(ROOT, "DonateShop-Purple")
ASSETS = os.path.join(PACK, "assets")

K = 4  # во сколько раз текстура детальнее ванильной (256 -> 1024)

# ---------------------------------------------------------------------------
# Разметка ванильного generic_54.png (координаты в «игровых» пикселях 256x256):
#   верх  y 0..70  — шапка (0..16) + 3 ряда ячеек; рамка ячейки: 17, 35, 53, 71
#   низ   y 126..221 — инвентарь игрока (рамки 139, 157, 175, 193) и хотбар (197..215)
# Столбцы: рамки ячеек x = 7 + 18*k, k = 0..9.
#
# Привязка к исходному background.png (линии сетки в пикселях картинки, найдены по картинке;
# сетка у рисунка неравномерная — последняя колонка уже остальных, поэтому масштаб кусочный).
# ---------------------------------------------------------------------------
X_MAP = [  # (игровой x, x в картинке)
    (0, 71), (7, 117), (25, 234), (43, 352), (61, 470), (79, 587),
    (97, 705), (115, 822), (133, 939), (151, 1057), (169, 1146), (176, 1181),
]
Y_TOP = [  # верхняя часть (3 ряда)
    (0, 76), (17, 187), (35, 305), (53, 422), (71, 539),
]
Y_BOTTOM = [  # нижняя часть: игровые y (текстура) -> y в картинке
    (126, 539), (139, 661), (157, 777), (175, 894), (193, 1011),
    (197, 1039), (215, 1158), (222, 1204),
]

# Надписи окон: файл -> символ шрифта (должны совпадать с MenuManager.java)
LABELS = [
    ("shop", "\ue101"),    # DONATE SHOP — главное меню
    ("ranks", "\ue102"),   # RANKS       — привилегии
    ("items", "\ue103"),   # ITEMS       — предметы
    ("time", "\ue104"),    # DURATION    — выбор срока
    ("buy", "\ue105"),     # CONFIRM     — подтверждение покупки
]

# Надпись — картинка 176x24, сама плашка 164x17 прижата к низу-слева.
# Заголовок контейнера рисуется в (8, 6): верх глифа = y + 7 - ascent.
# Плашка должна занять шапку: x = 6..169, y = 0..16  (7 прозрачных строк сверху картинки).
LABEL_W, LABEL_H = 176, 24
TITLE_X, TITLE_Y = 8, 6
BANNER_X, BANNER_Y, BANNER_ROWS_ABOVE = 6, 0, 7
SHIFT = BANNER_X - TITLE_X                                   # -2
ASCENT = TITLE_Y + 7 - (BANNER_Y - BANNER_ROWS_ABOVE)        # 20


def premul_resize(img, size, box):
    """Масштаб куска картинки без тёмной каймы на прозрачных краях."""
    pm = img.convert("RGBa")
    out = pm.resize(size, Image.LANCZOS, box=box)
    return out.convert("RGBA")


def paste_grid(canvas, src, xs, ys):
    """Собрать область canvas из кусков src по сеткам привязки xs, ys."""
    for (gy0, sy0), (gy1, sy1) in zip(ys, ys[1:]):
        for (gx0, sx0), (gx1, sx1) in zip(xs, xs[1:]):
            tile = premul_resize(src, ((gx1 - gx0) * K, (gy1 - gy0) * K), (sx0, sy0, sx1, sy1))
            canvas.paste(tile, (gx0 * K, gy0 * K))


# На рисунке в полосе над инвентарём уже нарисовано слово «Инвентарь», а игра рисует своё
# (тёмно-серое, поверх фона) ровно на том же месте — два слоя текста мешали бы друг другу.
# Поэтому буквы закрашиваются цветом самой плашки (рисунок плашки и орнамент не трогаются).
# Чтобы оставить нарисованную надпись как есть, поставьте False.
ERASE_BAKED_INVENTORY_LABEL = True
LABEL_BOX = (126, 592, 445, 647)      # область надписи в пикселях background.png
PLATE_COLOR = (9, 5, 22, 253)         # цвет тёмной плашки под надписью


def erase_baked_label(img):
    from PIL import ImageFilter
    x0, y0, x1, y1 = LABEL_BOX
    region = img.crop(LABEL_BOX)
    # светлые пиксели букв (плашка очень тёмная), с запасом на сглаженные края
    mask = region.convert("L").point(lambda v: 255 if v > 70 else 0)
    mask = mask.filter(ImageFilter.MaxFilter(5))
    plate = Image.new("RGBA", region.size, PLATE_COLOR)
    img.paste(Image.composite(plate, region, mask), (x0, y0))
    return img


def build_background():
    src = Image.open(os.path.join(SRC, "background.png")).convert("RGBA")
    if ERASE_BAKED_INVENTORY_LABEL:
        src = erase_baked_label(src)
    canvas = Image.new("RGBA", (256 * K, 256 * K), (0, 0, 0, 0))
    paste_grid(canvas, src, X_MAP, Y_TOP)          # y 0..70
    paste_grid(canvas, src, X_MAP, Y_BOTTOM)       # y 126..221

    # Сундуки на 4-6 рядов (и другие меню): ряды 4..6 = копии последнего ряда ячеек (y 53..70),
    # чтобы между верхом и низом не было дыры. Для окон магазина (3 ряда) не видно.
    band = canvas.crop((0, 53 * K, 176 * K, 71 * K))
    for i in range(3):
        canvas.paste(band, (0, (71 + 18 * i) * K))
    canvas.paste(band.crop((0, 17 * K, 176 * K, 18 * K)), (0, 125 * K))
    return canvas


def save(img, rel):
    path = os.path.join(PACK, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)


def write_json(path, data, ascii_only=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=ascii_only, indent=2)
        f.write("\n")


def main():
    if os.path.isdir(PACK):
        shutil.rmtree(PACK)
    os.makedirs(PACK)

    write_json(os.path.join(PACK, "pack.mcmeta"), {
        "pack": {
            "pack_format": 75,
            "description": [
                {"text": "DonateShop Purple", "color": "#a855f7", "bold": True},
                {"text": "\nПиксельные фиолетовые GUI для магазина", "color": "#c4b5fd"},
            ],
        }
    })

    # 1) общий фон всех сундучных окон 3x9
    save(build_background(), "assets/minecraft/textures/gui/container/generic_54.png")

    # 2) шрифт donateshop:gui — плашка-заголовок на каждое окно (глиф) + сдвиг курсора
    providers = [{"type": "space", "advances": {"\ue000": float(SHIFT)}}]
    for wid, glyph in LABELS:
        img = Image.open(os.path.join(SRC, "label_%s.png" % wid)).convert("RGBA")
        assert img.size == (LABEL_W, LABEL_H), "label_%s.png должен быть %dx%d" % (wid, LABEL_W, LABEL_H)
        save(img, "assets/donateshop/textures/font/label_%s.png" % wid)
        providers.append({
            "type": "bitmap",
            "file": "donateshop:font/label_%s.png" % wid,
            "ascent": ASCENT,
            "height": LABEL_H,
            "chars": [glyph],
        })
    write_json(os.path.join(ASSETS, "donateshop/font/gui.json"), {"providers": providers},
               ascii_only=True)

    zip_path = os.path.join(ROOT, "DonateShop-Purple.zip")
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, _, files in os.walk(PACK):
            for name in sorted(files):
                full = os.path.join(folder, name)
                z.write(full, os.path.relpath(full, PACK))
    print("OK:", PACK, zip_path)


if __name__ == "__main__":
    main()
