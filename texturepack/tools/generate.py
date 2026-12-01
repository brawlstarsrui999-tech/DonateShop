#!/usr/bin/env python3
"""
Генератор текстурпака DonateShop Purple (Minecraft 1.21.11, pack_format 75).

Рисует все PNG процедурно (нужен только Pillow: pip install pillow), чтобы
стиль можно было быстро поменять и пересобрать пак:

    python3 texturepack/tools/generate.py

Результат — папка texturepack/DonateShop-Purple и zip рядом с ней.
Сам плагин не затрагивается.
"""
import json
import os
import shutil
import zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PACK = os.path.join(ROOT, "DonateShop-Purple")
ASSETS = os.path.join(PACK, "assets")

# ------------------------------------------------------------------ палитра
OUTLINE = (20, 7, 36, 255)
HI = (214, 186, 255, 255)        # светлая кромка рамки
HI2 = (178, 140, 244, 255)
PANEL_A = (150, 112, 214, 255)   # поле окна (светлое — под тёмный текст "Инвентарь")
PANEL_B = (156, 118, 220, 255)
PANEL_SH = (104, 66, 168, 255)   # тень рамки
HEAD_A = (38, 16, 70, 255)       # шапка (заголовки плагина светлые -> нужен тёмный фон)
HEAD_B = (44, 20, 80, 255)
HEAD_LINE = (124, 58, 237, 255)  # #7c3aed
HEAD_LINE2 = (192, 132, 252, 255)
SLOT_D = (30, 11, 56, 255)       # тёмная кромка ячейки
SLOT_L = (176, 130, 250, 255)    # светлая кромка ячейки
SLOT_A = (62, 30, 110, 255)
SLOT_B = (68, 34, 118, 255)
GEM = (233, 213, 255, 255)
GEM2 = (192, 132, 252, 255)
GEM3 = (124, 58, 237, 255)
TRANSPARENT = (0, 0, 0, 0)

# ------------------------------------------------------------ мини-шрифт 5x7
FONT = {
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10101", "10011", "10001", "10001"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
}


def put(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), c)


def rect(img, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(img, x, y, c)


def text_width(text):
    return len(text) * 6 - 1


def draw_text(img, x, y, text, color, shadow=None):
    cx = x
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    if shadow:
                        put(img, cx + gx + 1, y + gy + 1, shadow)
                    put(img, cx + gx, y + gy, color)
        cx += 6


def gem(img, cx, cy):
    """Маленький аметист-ромб 5x5."""
    pts = {
        (0, -2): GEM3, (-1, -1): GEM2, (0, -1): GEM, (1, -1): GEM2,
        (-2, 0): GEM3, (-1, 0): GEM, (0, 0): GEM, (1, 0): GEM2, (2, 0): GEM3,
        (-1, 1): GEM2, (0, 1): GEM2, (1, 1): GEM3, (0, 2): GEM3,
    }
    for (dx, dy), c in pts.items():
        put(img, cx + dx, cy + dy, c)
    # тёмный контур
    for (dx, dy) in [(0, -3), (-1, -2), (1, -2), (-2, -1), (2, -1), (-3, 0), (3, 0),
                     (-2, 1), (2, 1), (-1, 2), (1, 2), (0, 3)]:
        put(img, cx + dx, cy + dy, OUTLINE)


# ------------------------------------------------------- фон контейнера
LABEL_W, LABEL_H = 42, 11


def make_label(text):
    """Плашка-надпись окна 42x11: рисуется глифом шрифта в заголовке окна."""
    img = Image.new("RGBA", (LABEL_W, LABEL_H), TRANSPARENT)
    rect(img, 0, 0, LABEL_W - 1, LABEL_H - 1, OUTLINE)
    rect(img, 1, 1, LABEL_W - 2, LABEL_H - 2, HEAD_A)
    for x in range(1, LABEL_W - 1):
        put(img, x, 1, HEAD_LINE)                  # верхний блик
        put(img, x, LABEL_H - 2, (24, 9, 44, 255))  # нижняя тень
    for (x, y) in [(0, 0), (LABEL_W - 1, 0), (0, LABEL_H - 1), (LABEL_W - 1, LABEL_H - 1)]:
        put(img, x, y, TRANSPARENT)                # срезанные углы
    tx = 1 + (LABEL_W - 2 - text_width(text)) // 2
    draw_text(img, tx, 2, text, GEM, shadow=(88, 28, 135, 255))
    put(img, 3, 5, GEM2)
    put(img, LABEL_W - 4, 5, GEM2)
    return img


def draw_container():
    img = Image.new("RGBA", (256, 256), TRANSPARENT)
    W = 176

    # -- верхняя часть: шапка + 6 рядов ячеек (до y=125), нижняя: 126..221
    def panel(y0, y1):
        for y in range(y0, y1 + 1):
            for x in range(W):
                put(img, x, y, PANEL_A if (x + y) % 2 == 0 else PANEL_B)

    panel(0, 125)
    panel(126, 221)

    # шапка (заголовок)
    for y in range(1, 17):
        for x in range(1, W - 1):
            put(img, x, y, HEAD_A if (x // 2 + y // 2) % 2 == 0 else HEAD_B)
    # зубчатая нижняя кромка шапки
    for x in range(1, W - 1):
        put(img, x, 16, HEAD_LINE if x % 4 < 2 else HEAD_LINE2)
    # аметисты справа в шапке
    gem(img, 166, 8)
    for x in (158, 150):
        put(img, x, 8, HEAD_LINE2)
        put(img, x - 1, 8, HEAD_LINE)

    # ячейки контейнера: 6 рядов x 9 (интерьер 16x16 в (8+18c, 18+18r))
    def slot(x, y):
        # кромка 18x18 начиная с (x-1, y-1)
        rect(img, x - 1, y - 1, x + 16, y + 16, SLOT_D)
        rect(img, x, y, x + 16, y + 16, SLOT_L)       # низ/право светлые
        for yy in range(y, y + 16):
            for xx in range(x, x + 16):
                put(img, xx, yy, SLOT_A if (xx + yy) % 2 == 0 else SLOT_B)
        # возвращаем тёмные верх/лево (кромка 1px вокруг интерьера)
        for xx in range(x - 1, x + 16):
            put(img, xx, y - 1, SLOT_D)
        for yy in range(y - 1, y + 16):
            put(img, x - 1, yy, SLOT_D)
        for xx in range(x, x + 17):
            put(img, xx, y + 16, SLOT_L)
        for yy in range(y, y + 17):
            put(img, x + 16, yy, SLOT_L)

    for r in range(6):
        for c in range(9):
            slot(8 + 18 * c, 18 + 18 * r)
    # инвентарь игрока (3 ряда) и хотбар — как в оригинале
    for r in range(3):
        for c in range(9):
            slot(8 + 18 * c, 140 + 18 * r)
    for c in range(9):
        slot(8 + 18 * c, 198)

    # ---- внешняя рамка
    def frame(y0, y1, top, bottom):
        for y in range(y0, y1 + 1):
            put(img, 0, y, OUTLINE)
            put(img, W - 1, y, OUTLINE)
            put(img, 1, y, HI)
            put(img, W - 2, y, PANEL_SH)
        if top:
            for x in range(W):
                put(img, x, y0, OUTLINE)
            for x in range(1, W - 1):
                put(img, x, y0 + 1, HI)
        if bottom:
            for x in range(W):
                put(img, x, y1, OUTLINE)
            for x in range(1, W - 1):
                put(img, x, y1 - 1, PANEL_SH)

    frame(0, 125, True, False)
    frame(126, 221, False, True)
    # срезанные уголки как в ванили
    put(img, 0, 0, TRANSPARENT)
    put(img, 1, 0, OUTLINE)
    put(img, 0, 1, OUTLINE)
    put(img, 1, 1, HI)
    put(img, 0, 221, TRANSPARENT)
    put(img, W - 1, 221, TRANSPARENT)
    put(img, 1, 221, OUTLINE)
    put(img, W - 2, 221, OUTLINE)
    put(img, 0, 220, OUTLINE)
    put(img, W - 1, 220, OUTLINE)
    put(img, W - 1, 0, TRANSPARENT)
    put(img, W - 2, 0, OUTLINE)
    put(img, W - 1, 1, OUTLINE)

    # декор: аметисты в нижних углах рамки и по бокам полосы «Инвентарь»
    # россыпь пикселей по нижнему краю
    for x in range(10, 170, 8):
        put(img, x, 218, HI2 if (x // 8) % 2 == 0 else PANEL_SH)

    return img


# ------------------------------------------------------- плитка рамки
def draw_pane():
    img = Image.new("RGBA", (16, 16), TRANSPARENT)
    base = (109, 40, 217, 255)       # #6d28d9
    base2 = (115, 46, 224, 255)
    lite = (139, 92, 246, 255)       # #8b5cf6
    dark = (76, 29, 149, 255)        # #4c1d95
    darker = (46, 16, 101, 255)
    for y in range(16):
        for x in range(16):
            put(img, x, y, base if (x + y) % 2 == 0 else base2)
    for i in range(16):
        put(img, i, 0, lite)
        put(img, 0, i, lite)
        put(img, i, 15, darker)
        put(img, 15, i, darker)
        put(img, i, 14, dark) if i not in (0, 15) else None
        put(img, 14, i, dark) if i not in (0, 15) else None
    put(img, 15, 0, lite)
    put(img, 0, 15, dark)
    # пиксельная 4-лучевая искра по центру
    core = (245, 234, 255, 255)
    arm = (196, 181, 253, 255)
    tip = (167, 139, 250, 255)
    for (x, y) in [(7, 7), (8, 7), (7, 8), (8, 8)]:
        put(img, x, y, core)
    for (x, y) in [(7, 6), (8, 6), (7, 9), (8, 9), (6, 7), (6, 8), (9, 7), (9, 8)]:
        put(img, x, y, arm)
    for (x, y) in [(7, 5), (8, 5), (7, 10), (8, 10), (5, 7), (5, 8), (10, 7), (10, 8)]:
        put(img, x, y, tip)
    # мелкие звёздочки по углам плитки
    for (x, y) in [(3, 3), (12, 3), (3, 12), (12, 12)]:
        put(img, x, y, tip)
    return img


# ------------------------------------------------------------- сборка пака
def write_json(path, data, ascii_only=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=ascii_only, indent=2)
        f.write("\n")


def save(img, rel):
    path = os.path.join(PACK, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)


def u(s):
    """Строка -> \\uXXXX (файлы .properties читаются как ISO-8859-1)."""
    return "".join(c if ord(c) < 128 else "\\u%04x" % ord(c) for c in s)


# Окна плагина: (id, надпись, символ глифа). Символы должны совпадать с MenuManager.
# Заголовок окна = [сдвиг вправо U+E000][глиф][сдвиг назад U+E001] + обычный заголовок.
WINDOWS = [
    ("shop", "SHOP", "\ue101"),     # главное меню
    ("ranks", "RANKS", "\ue102"),   # список привилегий
    ("items", "ITEMS", "\ue103"),   # список предметов
    ("time", "TIME", "\ue104"),     # выбор срока
    ("buy", "BUY", "\ue105"),       # подтверждение покупки
]

# Заголовок контейнера рисуется в (8, 6) без тени (AbstractContainerScreen.renderLabels),
# плашка должна стоять в полосе над инвентарём игрока: x = 128..169, верх на y = 72.
LABEL_X = 128
LABEL_TOP = 72
TITLE_X, TITLE_Y = 8, 6
SHIFT_FWD = LABEL_X - TITLE_X                 # 120
ADVANCE = LABEL_W + 1                         # шаг bitmap-глифа = ширина + 1
SHIFT_BACK = -(SHIFT_FWD + ADVANCE)           # -163
ASCENT = TITLE_Y + 7 - LABEL_TOP              # верх глифа = y + 7 - ascent  -> -59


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

    # 1) общий фон всех сундучных окон 3x9.
    #    Если в texturepack/source/ лежит свой generic_54.png (авторский фон) — берётся он,
    #    иначе рисуется встроенный.
    custom_bg = os.path.join(ROOT, "source", "generic_54.png")
    if os.path.exists(custom_bg):
        dst = os.path.join(PACK, "assets/minecraft/textures/gui/container/generic_54.png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(custom_bg, dst)
    else:
        save(draw_container(), "assets/minecraft/textures/gui/container/generic_54.png")

    # 2) плитка рамки меню. Это ОТДЕЛЬНАЯ модель предмета donateshop:pane: плагин ставит её
    #    (компонент item_model) только на панели рамки в окнах DonateShop. Обычные фиолетовые
    #    стеклянные панели в остальной игре (инвентарь, чужие меню, рука, блок) остаются ванильными.
    custom_pane = os.path.join(ROOT, "source", "pane.png")
    if os.path.exists(custom_pane):
        dst = os.path.join(PACK, "assets/donateshop/textures/item/pane.png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(custom_pane, dst)
    else:
        save(draw_pane(), "assets/donateshop/textures/item/pane.png")
    write_json(os.path.join(ASSETS, "donateshop/models/item/pane.json"), {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": "donateshop:item/pane"},
    })
    write_json(os.path.join(ASSETS, "donateshop/items/pane.json"), {
        "model": {"type": "minecraft:model", "model": "donateshop:item/pane"},
    })

    # 3) шрифт donateshop:gui — надпись на каждое окно (плашка-глиф) + пробелы-сдвиги
    providers = [{"type": "space",
                  "advances": {"\ue000": float(SHIFT_FWD), "\ue001": float(SHIFT_BACK)}}]
    for wid, label, glyph in WINDOWS:
        save(make_label(label), "assets/donateshop/textures/font/label_%s.png" % wid)
        providers.append({
            "type": "bitmap",
            "file": "donateshop:font/label_%s.png" % wid,
            "ascent": ASCENT,
            "height": LABEL_H,
            "chars": [glyph],
        })
    write_json(os.path.join(ASSETS, "donateshop/font/gui.json"), {"providers": providers},
               ascii_only=True)

    # zip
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
