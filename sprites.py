"""Tüm görseller pygame.Surface ile programatik olarak çizilir (harici dosya yok)."""
import math
import random

import pygame

from settings import TILE, WIDTH, HEIGHT

T = TILE
_cache = {}
OUTLINE = (24, 24, 37)  # #181825


def new_alpha(size, color=(0, 0, 0, 0)):
    """Tüm ara yüzeyler için tek kaynak: daima SRCALPHA, önce (0, 0, 0, 0) ile
    temizlenir, istenirse sonra renkle (alfa dahil) doldurulur."""
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    if tuple(color) != (0, 0, 0, 0):
        surf.fill(color)
    return surf


def finalize(surf):
    """Ekran oluşturulduktan sonra yüzeyi ekran biçimine çevirir. Yalnızca
    convert_alpha() kullanılır (alfa kanalı korunur); ekran yoksa olduğu gibi döner."""
    if pygame.display.get_surface() is None:
        return surf
    try:
        return surf.convert_alpha()
    except pygame.error:
        return surf


_mask_cache = {}
_shadow_masks = {}


def blit_alpha(dest, img, pos):
    """Pikselart sprite'ı SDL alfa karıştırmasına güvenmeden çizer: maskedeki dolu
    pikselleri hedefe doğrudan kopyalar, saydam pikseller hedefe hiç dokunmaz
    (siyah dikdörtgen oluşamaz). Pikselart'ta her piksel ya tam opak ya tam saydamdır."""
    entry = _mask_cache.get(id(img))
    if entry is None or entry[0] is not img:
        entry = (img, pygame.mask.from_surface(img, 127))
        _mask_cache[id(img)] = entry
    entry[1].to_surface(dest, setsurface=img, unsetcolor=None, dest=(int(pos[0]), int(pos[1])))


def draw_shadow(dest, center, w, h, tone=166):
    """Yaratık altı gölge elipsi (~(0, 0, 0, 90) etkisi): ekranın o bölgesinin kopyası
    karartılır (BLEND_RGB_MULT) ve elips maskesiyle geri kopyalanır; alfa yüzey yok."""
    rect = pygame.Rect(0, 0, w, h)
    rect.center = (int(center[0]), int(center[1]))
    if not dest.get_rect().contains(rect):
        return
    mask = _shadow_masks.get((w, h))
    if mask is None:
        tmp = new_alpha((w, h))
        pygame.draw.ellipse(tmp, (255, 255, 255, 255), (0, 0, w, h))
        mask = pygame.mask.from_surface(tmp, 127)
        _shadow_masks[(w, h)] = mask
    under = dest.subsurface(rect).copy()
    under.fill((tone, tone, tone), special_flags=pygame.BLEND_RGB_MULT)
    mask.to_surface(dest, setsurface=under, unsetcolor=None, dest=rect.topleft)


def _new(w=T, h=T):
    return new_alpha((w, h))


def _outline(surf, color=OUTLINE):
    """Opak piksellerin etrafına 1 piksellik koyu kontur ekler (alfa korunur)."""
    size = surf.get_size()
    sil = new_alpha(size)
    pygame.mask.from_surface(surf, 20).to_surface(sil, setcolor=tuple(color[:3]) + (255,), unsetcolor=None)
    out = new_alpha(size)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        out.blit(sil, (dx, dy))
    out.blit(surf, (0, 0))
    return out


def _rect(s, c, x, y, w, h):
    pygame.draw.rect(s, c, (x, y, w, h))


def _circle(s, c, x, y, r):
    pygame.draw.circle(s, c, (x, y), r)


def _ellipse(s, c, x, y, w, h):
    pygame.draw.ellipse(s, c, (x, y, w, h))


def _poly(s, c, pts):
    pygame.draw.polygon(s, c, pts)


def _eye(s, x, y, big=3):
    pygame.draw.rect(s, (255, 255, 255), (x, y, big, big))
    pygame.draw.rect(s, (20, 18, 30), (x + big - 2, y + 1, 2, big - 1))


def _dots(s, rng, colors, n, size=2):
    for _ in range(n):
        x = rng.randrange(0, T - size + 1)
        y = rng.randrange(0, T - size + 1)
        s.fill(rng.choice(colors), (x, y, size, size))


# =============================================================================
#  KARO (TILE) ÇİZİMLERİ
# =============================================================================
FLOOR_THEMES = {
    0: ((198, 152, 104), (176, 130, 86)),
    1: ((124, 128, 144), (110, 114, 130)),
    2: ((88, 108, 156), (76, 94, 140)),
    3: ((76, 54, 100), (64, 44, 86)),
}
WALL_THEMES = {
    0: ((176, 196, 214), (130, 150, 172)),
    1: ((96, 100, 120), (64, 68, 88)),
    2: ((62, 80, 128), (40, 54, 92)),
    3: ((72, 46, 94), (46, 28, 66)),
}


def _grass(s, rng):
    s.fill((92, 170, 74))
    _dots(s, rng, [(78, 150, 62), (108, 188, 88), (70, 140, 58)], 16)
    for _ in range(5):
        x, y = rng.randrange(2, 30), rng.randrange(5, 30)
        pygame.draw.line(s, (62, 130, 52), (x, y), (x, y - 3))


def _path(s, rng):
    s.fill((216, 192, 142))
    _dots(s, rng, [(196, 170, 120), (228, 208, 162), (204, 180, 130)], 18)


def _tall_grass(s, rng):
    s.fill((44, 116, 54))
    for shade, count in (((28, 88, 42), 14), ((58, 146, 68), 16), ((84, 180, 90), 10)):
        for _ in range(count):
            x = rng.randrange(-1, 31)
            y = rng.randrange(8, 36)
            h = rng.randrange(6, 12)
            pygame.draw.polygon(s, shade, [(x, y), (x + 3, y), (x + 1, y - h)])


def _tree(s, rng):
    _grass(s, rng)
    _ellipse(s, (60, 120, 52), 4, 26, 24, 6)
    _rect(s, (112, 72, 42), 13, 20, 6, 10)
    _rect(s, (84, 52, 30), 13, 20, 2, 10)
    _circle(s, (30, 100, 44), 16, 14, 13)
    _circle(s, (40, 122, 54), 11, 11, 8)
    _circle(s, (40, 122, 54), 21, 12, 8)
    _circle(s, (58, 150, 68), 12, 8, 5)
    _circle(s, (24, 84, 38), 16, 21, 6)


def _fence(s, rng):
    _grass(s, rng)
    for x in (2, 15, 28):
        _rect(s, (120, 80, 46), x - 1, 8, 4, 20)
        _rect(s, (150, 104, 62), x - 1, 8, 2, 20)
    _rect(s, (168, 120, 70), 0, 11, 32, 4)
    _rect(s, (168, 120, 70), 0, 20, 32, 4)
    _rect(s, (120, 80, 46), 0, 14, 32, 1)
    _rect(s, (120, 80, 46), 0, 23, 32, 1)


def _roof(s, rng):
    s.fill((182, 74, 62))
    for r in range(4):
        y = r * 8
        _rect(s, (150, 52, 46), 0, y + 7, 32, 1)
        _rect(s, (210, 104, 88), 0, y, 32, 1)
        off = 0 if r % 2 == 0 else 8
        for x in range(off, 32, 16):
            _rect(s, (150, 52, 46), x, y, 1, 7)


def _lab_wall(s, rng):
    s.fill((238, 228, 200))
    _dots(s, rng, [(228, 216, 186), (246, 238, 214)], 10)
    _rect(s, (206, 192, 160), 0, 28, 32, 4)
    _rect(s, (252, 246, 228), 0, 0, 32, 2)


def _lab_window(s, rng):
    _lab_wall(s, rng)
    _rect(s, (120, 90, 60), 5, 5, 22, 20)
    _rect(s, (128, 196, 232), 7, 7, 18, 16)
    _rect(s, (120, 90, 60), 15, 7, 2, 16)
    _rect(s, (120, 90, 60), 7, 14, 18, 2)
    _rect(s, (210, 238, 250), 8, 8, 4, 4)


def _brick(s, rng):
    s.fill((132, 136, 152))
    for r in range(4):
        y = r * 8
        _rect(s, (92, 96, 114), 0, y + 7, 32, 1)
        off = 0 if r % 2 == 0 else 8
        for x in range(off, 32, 16):
            _rect(s, (92, 96, 114), x, y, 1, 7)
    for _ in range(7):
        s.fill((152, 156, 172), (rng.randrange(0, 26), rng.randrange(0, 28), 6, 2))


def _crenel(s, rng):
    _grass(s, rng)
    _rect(s, (150, 154, 170), 2, 3, 12, 9)
    _rect(s, (150, 154, 170), 18, 3, 12, 9)
    _rect(s, (172, 176, 192), 2, 3, 12, 2)
    _rect(s, (172, 176, 192), 18, 3, 12, 2)
    _rect(s, (92, 96, 114), 2, 11, 12, 1)
    _rect(s, (92, 96, 114), 18, 11, 12, 1)
    _rect(s, (116, 120, 138), 0, 12, 32, 20)
    _rect(s, (92, 96, 114), 0, 12, 32, 2)
    for r in range(3):
        y = 14 + r * 6
        _rect(s, (92, 96, 114), 0, y + 5, 32, 1)
        off = 0 if r % 2 == 0 else 8
        for x in range(off, 32, 16):
            _rect(s, (92, 96, 114), x, y, 1, 5)


def _tower_window(s, rng):
    _brick(s, rng)
    _rect(s, (60, 62, 80), 9, 4, 14, 22)
    _circle(s, (60, 62, 80), 16, 8, 7)
    _rect(s, (30, 28, 50), 11, 8, 10, 18)
    _circle(s, (30, 28, 50), 16, 9, 5)
    _rect(s, (255, 214, 110), 14, 12, 4, 6)
    _rect(s, (255, 238, 170), 15, 13, 2, 3)


def _door_pair(kind):
    """2 karo genişliğinde çift kanatlı kapı; sol ve sağ yarı döndürülür."""
    key = ("door", kind)
    if key in _cache:
        return _cache[key]
    rng = random.Random(5)
    base = _new()
    if kind == "lab":
        _lab_wall(base, rng)
        door, trim, plank = (134, 86, 52), (236, 196, 90), (108, 68, 40)
    else:
        _brick(base, rng)
        door, trim, plank = (84, 56, 38), (182, 182, 204), (60, 40, 28)
    big = _new(64, 32)
    big.blit(base, (0, 0))
    big.blit(base, (32, 0))
    pygame.draw.rect(big, trim, (4, 1, 56, 31), border_top_left_radius=18, border_top_right_radius=18)
    pygame.draw.rect(big, door, (7, 4, 50, 28), border_top_left_radius=15, border_top_right_radius=15)
    for x in range(11, 56, 8):
        _rect(big, plank, x, 6, 1, 26)
    _rect(big, (30, 20, 14), 31, 4, 2, 28)
    if kind != "lab":
        _rect(big, (54, 54, 66), 7, 14, 50, 2)
        _rect(big, (54, 54, 66), 7, 24, 50, 2)
    _circle(big, (250, 210, 80), 28, 20, 2)
    _circle(big, (250, 210, 80), 36, 20, 2)
    left = big.subsurface((0, 0, 32, 32)).copy()
    right = big.subsurface((32, 0, 32, 32)).copy()
    _cache[key] = (left, right)
    return _cache[key]


def _floor(s, theme, rng):
    a, b = FLOOR_THEMES.get(theme, FLOOR_THEMES[1])
    if theme == 0:
        s.fill(a)
        for r in range(4):
            y = r * 8
            _rect(s, b, 0, y + 7, 32, 1)
            x = (r * 11 + 5) % 32
            _rect(s, b, x, y, 1, 7)
        _dots(s, rng, [b, (210, 166, 116)], 6, 1)
    else:
        for qy in range(2):
            for qx in range(2):
                col = a if (qx + qy) % 2 == 0 else b
                _rect(s, col, qx * 16, qy * 16, 16, 16)
        _rect(s, tuple(max(0, v - 18) for v in b), 0, 0, 32, 1)
        _rect(s, tuple(max(0, v - 18) for v in b), 0, 0, 1, 32)
        if rng.random() < 0.5:
            pygame.draw.line(s, tuple(max(0, v - 24) for v in b), (6, 20), (11, 25))


def _int_wall(s, theme, rng):
    a, b = WALL_THEMES.get(theme, WALL_THEMES[1])
    s.fill(a)
    if theme == 0:
        _rect(s, tuple(min(255, v + 18) for v in a), 0, 0, 32, 3)
        _rect(s, b, 0, 24, 32, 8)
        _rect(s, tuple(max(0, v - 20) for v in b), 0, 24, 32, 2)
    else:
        for r in range(4):
            y = r * 8
            _rect(s, b, 0, y + 7, 32, 1)
            off = 0 if r % 2 == 0 else 8
            for x in range(off, 32, 16):
                _rect(s, b, x, y, 1, 7)
        _rect(s, tuple(min(255, v + 20) for v in a), 0, 0, 32, 2)
        _rect(s, b, 0, 28, 32, 4)


def _build_tile(ch, theme):
    rng = random.Random(ord(ch) * 97 + theme * 13)
    s = _new()
    if ch in ".*":
        _grass(s, rng)
        if ch == "*":
            for _ in range(3):
                x, y = rng.randrange(3, 28), rng.randrange(3, 28)
                col = rng.choice([(255, 255, 255), (255, 226, 90), (255, 140, 170), (170, 160, 255)])
                s.fill(col, (x, y, 3, 3))
                s.fill((255, 200, 60), (x + 1, y + 1, 1, 1))
    elif ch == ",":
        _path(s, rng)
    elif ch == '"':
        _tall_grass(s, rng)
    elif ch == "T":
        _tree(s, rng)
    elif ch == "F":
        _fence(s, rng)
    elif ch == "R":
        _roof(s, rng)
    elif ch == "W":
        _lab_wall(s, rng)
    elif ch == "V":
        _lab_window(s, rng)
    elif ch == "B":
        _brick(s, rng)
    elif ch == "Y":
        _crenel(s, rng)
    elif ch == "N":
        _tower_window(s, rng)
    elif ch in "Dd":
        s = _door_pair("lab")[0 if ch == "D" else 1]
    elif ch in "Gg":
        s = _door_pair("tower")[0 if ch == "G" else 1]
    elif ch == "f":
        _floor(s, theme, rng)
    elif ch == "I":
        _int_wall(s, theme, rng)
    elif ch == "L":
        _int_wall(s, theme, rng)
        _rect(s, (70, 60, 50), 14, 14, 4, 8)
        _rect(s, (90, 78, 66), 12, 20, 8, 3)
        _poly(s, (255, 130, 40), [(16, 3), (21, 12), (19, 16), (13, 16), (11, 12)])
        _poly(s, (255, 220, 90), [(16, 8), (19, 13), (17, 16), (14, 16), (13, 13)])
    elif ch == "K":
        _int_wall(s, theme, rng)
        _rect(s, (112, 74, 44), 1, 1, 30, 30)
        _rect(s, (84, 54, 32), 1, 11, 30, 2)
        _rect(s, (84, 54, 32), 1, 21, 30, 2)
        cols = [(200, 70, 70), (70, 110, 200), (90, 180, 90), (230, 200, 80), (160, 90, 190)]
        for row_y in (3, 13, 23):
            x = 3
            while x < 28:
                w = rng.choice([3, 4, 5])
                _rect(s, rng.choice(cols), x, row_y, w, 8)
                x += w + 1
    elif ch == "S":
        _floor(s, theme, rng)
        _rect(s, (96, 62, 36), 3, 24, 4, 6)
        _rect(s, (96, 62, 36), 25, 24, 4, 6)
        _rect(s, (150, 100, 58), 2, 12, 28, 14)
        _rect(s, (190, 138, 84), 2, 12, 28, 4)
        _rect(s, (120, 80, 46), 2, 24, 28, 2)
    elif ch == "H":
        _floor(s, theme, rng)
        _rect(s, (200, 204, 216), 4, 5, 24, 25)
        _rect(s, (238, 240, 248), 4, 5, 24, 3)
        _rect(s, (36, 54, 60), 8, 10, 16, 9)
        _rect(s, (90, 220, 140), 9, 11, 14, 7)
        _rect(s, (230, 60, 70), 14, 21, 4, 8)
        _rect(s, (230, 60, 70), 12, 23, 8, 4)
        _circle(s, (250, 220, 80), 8, 7, 1)
        _circle(s, (110, 230, 150), 24, 7, 1)
    elif ch == "P":
        _floor(s, theme, rng)
        _ellipse(s, (30, 26, 40), 5, 24, 22, 7)
        _rect(s, (186, 188, 202), 9, 4, 14, 24)
        _rect(s, (222, 224, 236), 9, 4, 4, 24)
        _rect(s, (140, 142, 160), 20, 4, 3, 24)
        _rect(s, (206, 208, 220), 6, 2, 20, 4)
        _rect(s, (206, 208, 220), 6, 26, 20, 4)
    elif ch == "c":
        _floor(s, theme, rng)
        _rect(s, (176, 42, 54), 4, 0, 24, 32)
        _rect(s, (236, 196, 80), 4, 0, 2, 32)
        _rect(s, (236, 196, 80), 26, 0, 2, 32)
        _rect(s, (206, 70, 80), 10, 0, 12, 32)
    elif ch == "X":
        _floor(s, theme, rng)
        if theme == 0:
            _rect(s, (150, 40, 44), 2, 6, 28, 22)
            _rect(s, (230, 190, 90), 4, 8, 24, 2)
            _rect(s, (230, 190, 90), 4, 24, 24, 2)
            _poly(s, (240, 240, 250), [(10, 14), (22, 14), (16, 22)])
        else:
            for i in range(4):
                shade = 70 - i * 14
                _rect(s, (shade, shade, shade + 18), 2, 4 + i * 6, 28, 6)
                _rect(s, (shade + 40, shade + 40, shade + 60), 2, 4 + i * 6, 28, 1)
            _poly(s, (240, 240, 250), [(11, 11), (21, 11), (16, 19)])
    elif ch == "U":
        _floor(s, theme, rng)
        for i in range(4):
            shade = 170 + i * 22
            _rect(s, (shade, shade, min(255, shade + 14)), 2, 22 - i * 6, 28, 6)
            _rect(s, (255, 244, 200), 2, 22 - i * 6, 28, 1)
        _poly(s, (255, 214, 90), [(16, 2), (24, 10), (8, 10)])
    else:
        _grass(s, rng)
    return s


def get_tile(ch, theme=0):
    key = ("tile", ch, theme)
    if key not in _cache:
        _cache[key] = finalize(_build_tile(ch, theme))
    return _cache[key]


def get_lock():
    """Kilitli merdiven üzerindeki bariyer."""
    key = ("lock",)
    if key not in _cache:
        s = _new()
        s.fill((200, 40, 70, 110))
        for i in range(-32, 32, 8):
            pygame.draw.line(s, (255, 120, 140, 150), (i, 0), (i + 32, 32), 2)
        pygame.draw.rect(s, (240, 240, 250), (12, 8, 8, 9), 2, border_radius=4)
        _rect(s, (250, 200, 70), 9, 14, 14, 11)
        _rect(s, (60, 40, 20), 15, 18, 2, 4)
        _cache[key] = finalize(s)
    return _cache[key]


def get_ball(color=(220, 60, 60), size=16):
    key = ("ball", color, size)
    if key not in _cache:
        s = _new(16, 16)
        _circle(s, (248, 248, 252), 8, 8, 7)
        pygame.draw.circle(s, color, (8, 8), 7, draw_top_right=True, draw_top_left=True)
        _rect(s, (28, 22, 36), 1, 7, 14, 2)
        _circle(s, (28, 22, 36), 8, 8, 3)
        _circle(s, (248, 248, 252), 8, 8, 2)
        s = _outline(s)
        if size != 16:
            s = pygame.transform.scale(s, (size, size))
        _cache[key] = finalize(s)
    return _cache[key]


# =============================================================================
#  OYUNCU
# =============================================================================
def _build_player(direction, frame):
    s = _new()
    skin, hair = (244, 204, 164), (92, 58, 38)
    cap, capd = (214, 56, 56), (160, 36, 40)
    shirt, shirtd = (52, 96, 208), (36, 70, 160)
    pants, shoe, bag = (52, 52, 88), (72, 46, 32), (240, 190, 60)
    side = direction in ("left", "right")

    # Bacaklar
    if side:
        offs = {0: (12, 17), 1: (9, 19), 2: (15, 15)}[frame]
        for x in offs:
            _rect(s, pants, x, 24, 4, 5)
            _rect(s, shoe, x, 28, 5, 2)
    else:
        lifts = {0: (0, 0), 1: (2, 0), 2: (0, 2)}[frame]
        for x, lift in ((11, lifts[0]), (17, lifts[1])):
            _rect(s, pants, x, 24, 4, 5 - lift)
            _rect(s, shoe, x - 1, 29 - lift, 5, 2)

    # Gövde
    _rect(s, shirt, 10, 15, 12, 10)
    _rect(s, shirtd, 10, 22, 12, 3)
    if side:
        _rect(s, shirtd, 14, 16, 5, 8)
        _rect(s, skin, 14, 23, 5, 2)
    else:
        _rect(s, shirtd, 7, 16, 3, 8)
        _rect(s, shirtd, 22, 16, 3, 8)
        _rect(s, skin, 7, 23, 3, 2)
        _rect(s, skin, 22, 23, 3, 2)

    # Sırt çantası
    if direction == "up":
        _rect(s, bag, 11, 16, 10, 8)
        _rect(s, (190, 140, 40), 11, 21, 10, 3)
    elif side:
        _rect(s, bag, 8, 16, 5, 8)

    # Kafa
    _rect(s, skin, 10, 6, 12, 10)
    if direction == "down":
        _rect(s, cap, 9, 3, 14, 5)
        _rect(s, capd, 9, 7, 14, 2)
        _rect(s, (20, 18, 30), 12, 11, 2, 3)
        _rect(s, (20, 18, 30), 18, 11, 2, 3)
        _rect(s, (206, 120, 110), 15, 14, 2, 1)
    elif direction == "up":
        _rect(s, hair, 10, 9, 12, 7)
        _rect(s, cap, 9, 3, 14, 7)
        _rect(s, capd, 9, 9, 14, 1)
    else:
        _rect(s, hair, 10, 8, 5, 8)
        _rect(s, cap, 9, 3, 14, 5)
        _rect(s, capd, 9, 7, 8, 2)
        _rect(s, capd, 20, 7, 6, 2)
        _rect(s, (20, 18, 30), 18, 11, 2, 3)
    s = _outline(s)
    if direction == "left":
        s = pygame.transform.flip(s, True, False)
    return s


def get_player(direction="down", frame=0):
    key = ("player", direction, frame)
    if key not in _cache:
        d = "right" if direction == "right" else direction
        if direction == "left":
            _cache[key] = finalize(pygame.transform.flip(_build_player("right", frame), True, False))
        else:
            _cache[key] = finalize(_build_player(d, frame))
    return _cache[key]


# =============================================================================
#  YARATIKLAR (40x40 tuval, sağa bakar; tam katlı nearest-neighbor büyütülür)
# =============================================================================
CR = 40
CR_OUTLINE = (24, 24, 37)  # #181825


def _mix(c, target, k):
    return tuple(int(c[i] + (target[i] - c[i]) * k) for i in range(3))


def _lite(c):
    return _mix(c, (255, 247, 226), 0.42)


def _dark(c):
    return _mix(c, (26, 18, 54), 0.40)


def _px(s, c, x, y, w=1, h=1):
    s.fill(c, (x, y, w, h))


def _blank(size):
    return new_alpha(size)


def _part(canvas, color, fn, rim=1, shade=True):
    """Bir gövde parçasını çizer: ana renk + sol-üst parlama + sağ-alt gölge."""
    size = canvas.get_size()
    tmp = _blank(size)
    fn(tmp, (255, 255, 255, 255))
    m = pygame.mask.from_surface(tmp, 127)
    layer = _blank(size)
    m.to_surface(layer, setcolor=tuple(color) + (255,), unsetcolor=None)
    if shade:
        hi = m.copy()
        hi.erase(m.overlap_mask(m, (rim, rim)), (0, 0))
        sh = m.copy()
        sh.erase(m.overlap_mask(m, (-rim, -rim)), (0, 0))
        hi.to_surface(layer, setcolor=_lite(color) + (255,), unsetcolor=None)
        sh.to_surface(layer, setcolor=_dark(color) + (255,), unsetcolor=None)
    canvas.blit(layer, (0, 0))


def _E(x, y, w, h):
    return lambda t, c: pygame.draw.ellipse(t, c, (x, y, w, h))


def _C(x, y, r):
    return lambda t, c: pygame.draw.circle(t, c, (x, y), r)


def _P(*pts):
    return lambda t, c: pygame.draw.polygon(t, c, pts)


def _R(x, y, w, h):
    return lambda t, c: pygame.draw.rect(t, c, (x, y, w, h))


def _eye2(s, x, y, w=4, h=5):
    _px(s, (255, 255, 255), x, y, w, h)
    _px(s, CR_OUTLINE, x + 1, y + 1, w - 1, h - 1)
    _px(s, (255, 255, 255), x + w - 2, y + 1, 1, 1)


def _c_pirolo(s):
    o, d, cream = (240, 126, 48), (196, 84, 36), (255, 226, 150)
    red, yel = (232, 64, 44), (255, 214, 64)
    _part(s, d, _P((12, 28), (4, 31), (1, 25), (3, 19), (8, 22)))
    _part(s, red, _P((0, 22), (1, 12), (5, 17), (7, 10), (9, 19), (5, 24)))
    _part(s, yel, _P((2, 20), (3, 14), (5, 18), (6, 14), (7, 20), (4, 22)), 1, False)
    _part(s, d, _E(9, 28, 9, 10))
    _part(s, d, _E(22, 29, 8, 9))
    for sx, sy in ((12, 15), (17, 13), (22, 13)):
        _part(s, red, _P((sx - 2, sy + 4), (sx, sy - 2), (sx + 3, sy + 4)))
    _part(s, o, _E(8, 16, 23, 16), 2)
    _part(s, cream, _E(14, 21, 14, 11))
    _part(s, red, _P((22, 8), (19, 1), (27, 6)))
    _part(s, red, _P((27, 6), (32, 1), (32, 9)))
    _part(s, o, _E(20, 4, 18, 16), 2)
    _part(s, o, _E(29, 9, 9, 8))
    _eye2(s, 28, 8)
    _px(s, (120, 40, 30), 36, 11, 1, 2)
    _px(s, (120, 40, 30), 31, 16, 5, 1)
    _px(s, red, 25, 14, 3, 2)
    _px(s, (255, 240, 200), 11, 36, 2, 1)
    _px(s, (255, 240, 200), 15, 36, 2, 1)
    _px(s, (255, 240, 200), 24, 36, 2, 1)


def _c_akuvi(s):
    b, lt, pale, dk = (70, 140, 230), (150, 210, 255), (205, 236, 255), (44, 98, 190)
    _part(s, lt, _P((12, 27), (3, 32), (0, 26), (2, 19), (8, 22)))
    _part(s, lt, _P((0, 27), (1, 14), (7, 21)))
    _part(s, dk, _E(9, 29, 9, 9))
    _part(s, dk, _E(21, 30, 9, 8))
    _part(s, lt, _P((22, 9), (16, 2), (23, 1), (29, 6)))
    _part(s, b, _E(6, 16, 25, 17), 2)
    _part(s, pale, _E(13, 23, 15, 10))
    for (x, y) in ((11, 21), (16, 19), (22, 20)):
        _part(s, lt, _C(x, y, 2), 1, False)
    _part(s, dk, _E(24, 24, 9, 6))
    _part(s, b, _E(19, 5, 19, 16), 2)
    _part(s, lt, _P((22, 16), (14, 17), (20, 22)))
    _part(s, pale, _E(30, 12, 8, 7), 1, False)
    _eye2(s, 27, 9)
    _px(s, (30, 60, 120), 36, 13, 1, 1)
    _px(s, (30, 60, 120), 31, 17, 5, 1)
    _px(s, (255, 150, 170), 24, 15, 3, 2)


def _c_yaprili(s):
    g, dg, mg = (104, 200, 88), (58, 144, 64), (74, 168, 76)
    cream, pink = (236, 240, 176), (255, 138, 182)
    _part(s, dg, _P((10, 30), (1, 33), (2, 26), (8, 26)))
    _part(s, dg, _E(9, 30, 8, 8))
    _part(s, dg, _E(22, 30, 8, 8))
    _part(s, g, _E(6, 19, 25, 15), 2)
    _part(s, cream, _E(13, 26, 14, 8))
    _part(s, mg, _P((7, 14), (0, 8), (2, 17)))
    _part(s, mg, _P((21, 14), (28, 9), (25, 18)))
    _part(s, dg, _C(14, 16, 8), 2)
    for (px_, py_) in ((14, 3), (10, 6), (18, 6), (11, 10), (17, 10)):
        _part(s, pink, _C(px_, py_, 3), 1)
    _part(s, (255, 220, 80), _C(14, 7, 2), 1, False)
    _part(s, dg, _P((25, 14), (22, 6), (31, 12)))
    _part(s, dg, _P((31, 12), (37, 6), (38, 14)))
    _part(s, g, _E(22, 11, 17, 15), 2)
    _eye2(s, 29, 15)
    _px(s, (30, 80, 40), 36, 19, 1, 1)
    _px(s, (30, 80, 40), 31, 22, 5, 1)
    _px(s, pink, 25, 20, 3, 2)


def _c_tuylus(s):
    b, dk, cream, pink = (180, 128, 86), (138, 92, 58), (244, 226, 196), (240, 150, 168)
    _part(s, (250, 250, 252), _C(6, 30, 5))
    _part(s, b, _E(21, 1, 7, 15))
    _part(s, pink, _E(23, 4, 3, 9), 1, False)
    _part(s, b, _E(28, 2, 7, 14))
    _part(s, pink, _E(30, 5, 3, 8), 1, False)
    _part(s, dk, _E(8, 32, 10, 6))
    _part(s, dk, _E(21, 33, 11, 5))
    _part(s, b, _E(7, 19, 23, 18), 2)
    _part(s, cream, _E(13, 26, 13, 10))
    _part(s, dk, _E(23, 27, 7, 5))
    _part(s, b, _E(19, 10, 19, 17), 2)
    _part(s, cream, _E(28, 18, 10, 8), 1, False)
    _eye2(s, 27, 14)
    _px(s, pink, 35, 19, 3, 2)
    _px(s, CR_OUTLINE, 31, 24, 4, 1)
    _px(s, (255, 255, 255), 32, 25, 2, 2)
    _px(s, pink, 23, 21, 3, 2)


def _c_ucari(s):
    y, w, cr, lt = (244, 212, 120), (214, 156, 80), (240, 120, 70), (255, 244, 196)
    org = (246, 160, 50)
    _part(s, cr, _P((11, 26), (0, 21), (1, 27), (0, 33), (12, 31)))
    _part(s, (200, 70, 50), _P((10, 27), (3, 24), (4, 28), (3, 31), (11, 30)), 1, False)
    _px(s, org, 15, 33, 2, 5)
    _px(s, org, 22, 33, 2, 5)
    _px(s, org, 13, 37, 6, 1)
    _px(s, org, 20, 37, 6, 1)
    _part(s, y, _E(8, 16, 23, 20), 2)
    _part(s, lt, _E(17, 22, 13, 13))
    _part(s, w, _P((10, 18), (21, 21), (19, 30), (9, 32), (4, 25)))
    for i in range(3):
        pygame.draw.line(s, (168, 112, 52), (7 + i, 23 + i * 3), (15, 24 + i * 3))
    _part(s, cr, _P((20, 8), (17, 2), (23, 6), (25, 1), (28, 7)))
    _part(s, y, _C(25, 14, 8), 2)
    _part(s, org, _P((31, 12), (39, 15), (31, 19)))
    _eye2(s, 26, 10)
    _px(s, (230, 80, 70), 24, 17, 3, 2)


def _c_kaya(s):
    st, dk, lt = (142, 144, 158), (100, 102, 120), (176, 178, 192)
    glow = (255, 208, 60)
    _part(s, dk, _R(10, 27, 8, 11))
    _part(s, dk, _R(22, 27, 8, 11))
    _part(s, st, _R(8, 35, 11, 3))
    _part(s, st, _R(21, 35, 11, 3))
    _part(s, dk, _R(2, 17, 7, 12))
    _part(s, dk, _R(31, 17, 7, 12))
    _part(s, st, _P((7, 14), (31, 12), (35, 26), (30, 33), (10, 33), (5, 25)), 2)
    _part(s, st, _C(7, 16, 6), 2)
    _part(s, st, _C(33, 16, 6), 2)
    _part(s, st, _C(5, 29, 5), 2)
    _part(s, st, _C(35, 29, 5), 2)
    _part(s, (110, 168, 86), _R(3, 12, 7, 2), 1, False)
    _part(s, (110, 168, 86), _R(26, 28, 6, 2), 1, False)
    pygame.draw.line(s, dk, (13, 26), (16, 31))
    pygame.draw.line(s, dk, (27, 18), (29, 24))
    _part(s, st, _P((14, 3), (28, 2), (31, 7), (29, 13), (14, 13), (12, 8)), 2)
    _part(s, lt, _P((15, 3), (18, 1), (21, 3)), 1, False)
    _part(s, dk, _R(17, 5, 13, 2), 1, False)
    _px(s, glow, 19, 8, 3, 3)
    _px(s, glow, 25, 8, 3, 3)
    _px(s, (255, 244, 170), 20, 8, 1, 1)
    _px(s, (255, 244, 170), 26, 8, 1, 1)
    _px(s, CR_OUTLINE, 20, 12, 8, 1)
    _part(s, (96, 206, 255), _P((20, 17), (25, 22), (20, 29), (15, 22)), 1)


def _c_firtina(s):
    t, tl, sp, gold = (40, 156, 176), (190, 240, 240), (130, 214, 255), (244, 220, 100)
    _part(s, t, _P((8, 34), (0, 34), (1, 28), (7, 29)))
    _part(s, t, _E(2, 25, 14, 13), 2)
    _part(s, t, _E(11, 27, 16, 11), 2)
    _part(s, t, _E(17, 17, 15, 16), 2)
    _part(s, tl, _E(5, 30, 9, 6), 1, False)
    _part(s, tl, _E(14, 31, 11, 5), 1, False)
    _part(s, tl, _E(21, 22, 8, 9), 1, False)
    for pts in (((7, 27), (10, 20), (12, 27)), ((14, 23), (17, 16), (19, 23)), ((21, 19), (25, 12), (26, 19))):
        _part(s, sp, _P(*pts))
    _part(s, (255, 232, 70), _P((22, 25), (27, 25), (24, 29), (29, 29), (21, 37), (23, 32), (19, 32)), 1, False)
    _part(s, t, _E(22, 9, 10, 15), 2)
    _part(s, gold, _P((26, 5), (23, 1), (29, 4)))
    _part(s, gold, _P((30, 4), (33, 1), (34, 6)))
    _part(s, t, _E(24, 3, 15, 12), 2)
    _part(s, t, _E(30, 6, 9, 8))
    _px(s, gold, 30, 7, 3, 3)
    _px(s, (200, 40, 40), 32, 8, 1, 2)
    _px(s, (255, 255, 255), 35, 13, 1, 2)
    _px(s, (255, 255, 255), 37, 13, 1, 2)


def _c_kule(s):
    robe, rd, gold, bone = (104, 52, 136), (62, 30, 86), (255, 210, 60), (238, 224, 212)
    _part(s, (255, 140, 40), _P((3, 37), (1, 19), (7, 25), (6, 9), (12, 19), (15, 4), (19, 18),
                                (25, 9), (25, 23), (31, 15), (30, 27), (37, 23), (36, 37)), 1, False)
    _part(s, (232, 72, 40), _P((6, 37), (5, 23), (10, 27), (10, 15), (15, 23), (17, 11), (20, 23),
                               (25, 15), (26, 27), (31, 23), (32, 37)), 1, False)
    _part(s, (130, 90, 54), _R(33, 9, 2, 29))
    _part(s, (255, 90, 60), _C(34, 7, 4))
    _px(s, (255, 214, 160), 33, 5, 2, 2)
    _part(s, robe, _P((10, 15), (26, 15), (31, 38), (5, 38)), 2)
    _part(s, rd, _P((15, 17), (22, 17), (24, 38), (13, 38)), 1, False)
    _part(s, gold, _R(11, 27, 16, 3), 1, False)
    _px(s, (230, 60, 60), 18, 28, 2, 1)
    _part(s, robe, _E(25, 18, 9, 7))
    _part(s, bone, _C(33, 25, 2), 1, False)
    _part(s, bone, _E(11, 5, 14, 13), 2)
    _px(s, (255, 60, 60), 14, 10, 3, 3)
    _px(s, (255, 60, 60), 20, 10, 3, 3)
    _px(s, (90, 40, 60), 18, 14, 2, 2)
    _px(s, (90, 40, 60), 14, 16, 9, 1)
    _part(s, gold, _P((10, 8), (10, 2), (14, 5), (18, 1), (22, 5), (26, 2), (26, 8)))


_DRAWERS = {
    "pirolo": _c_pirolo,
    "akuvi": _c_akuvi,
    "yaprili": _c_yaprili,
    "tuylus": _c_tuylus,
    "ucari": _c_ucari,
    "kaya_bekci": _c_kaya,
    "firtina_ejder": _c_firtina,
    "kule_efendisi": _c_kule,
}


def get_creature(species_id, size=160, flip=False):
    """40x40 piksel-art yaratığı `size` boyutuna keskin (nearest) büyütür.
    Bulanıklığı önlemek için size'ı 40'ın katı seç (80, 120, 160, 200)."""
    key = ("cr", species_id, size, flip)
    if key not in _cache:
        bkey = ("crbase", species_id)
        if bkey not in _cache:
            s = _blank((CR, CR))
            _DRAWERS[species_id](s)
            _cache[bkey] = _outline(s, CR_OUTLINE)
        img = pygame.transform.scale(_cache[bkey], (size, size))
        if flip:
            img = pygame.transform.flip(img, True, False)
        _cache[key] = finalize(img)
    return _cache[key]


# =============================================================================
#  ARKA PLANLAR
# =============================================================================
def make_battle_bg(kind="field"):
    key = ("bg", kind)
    if key in _cache:
        return _cache[key]
    s = pygame.Surface((WIDTH, HEIGHT))
    rng = random.Random(11)
    if kind == "tower":
        for y in range(HEIGHT):
            t = y / HEIGHT
            pygame.draw.line(s, (int(28 + 30 * t), int(22 + 22 * t), int(46 + 36 * t)), (0, y), (WIDTH, y))
        for row in range(0, 300, 26):
            off = 0 if (row // 26) % 2 == 0 else 30
            for x in range(-60, WIDTH, 60):
                pygame.draw.rect(s, (52, 44, 78), (x + off, row, 58, 24))
                pygame.draw.rect(s, (68, 58, 98), (x + off, row, 58, 3))
        pygame.draw.rect(s, (30, 24, 48), (0, 296, WIDTH, 10))
        for y in range(306, HEIGHT, 30):
            shade = 44 + (y - 306) // 12
            pygame.draw.line(s, (shade, shade - 6, shade + 20), (0, y), (WIDTH, y), 2)
        for i in range(-12, 13):
            pygame.draw.line(s, (50, 42, 74), (480 + i * 24, 306), (480 + i * 120, HEIGHT), 1)
        glow = new_alpha((WIDTH, HEIGHT))
        for tx in (140, 480, 820):
            for r, a in ((60, 18), (40, 28), (22, 44)):
                pygame.draw.circle(glow, (255, 150, 60, a), (tx, 120), r)
            pygame.draw.rect(glow, (90, 70, 60, 255), (tx - 3, 130, 6, 26))
            pygame.draw.polygon(glow, (255, 140, 40, 255), [(tx, 96), (tx + 8, 118), (tx - 8, 118)])
            pygame.draw.polygon(glow, (255, 220, 90, 255), [(tx, 106), (tx + 4, 118), (tx - 4, 118)])
        s.blit(glow, (0, 0))
    else:
        for y in range(300):
            t = y / 300
            pygame.draw.line(s, (int(110 + 96 * t), int(184 + 50 * t), int(236 + 14 * t)), (0, y), (WIDTH, y))
        for cx, cy, w in ((140, 70, 150), (520, 110, 190), (800, 60, 160), (330, 180, 120)):
            for dx, dy, rw, rh in ((0, 0, w, 34), (-w // 4, 8, w // 2, 26), (w // 4, 10, w // 2, 24)):
                pygame.draw.ellipse(s, (252, 252, 255), (cx + dx - rw // 2, cy + dy - rh // 2, rw, rh))
        pygame.draw.ellipse(s, (104, 176, 104), (-120, 230, 520, 160))
        pygame.draw.ellipse(s, (92, 164, 96), (420, 220, 640, 180))
        for y in range(290, HEIGHT):
            t = (y - 290) / (HEIGHT - 290)
            pygame.draw.line(s, (int(120 - 34 * t), int(192 - 38 * t), int(98 - 28 * t)), (0, y), (WIDTH, y))
        for y in range(300, HEIGHT, 26):
            pygame.draw.line(s, (96, 166, 80), (0, y), (WIDTH, y), 2)
        for _ in range(140):
            x, y = rng.randrange(WIDTH), rng.randrange(300, HEIGHT)
            pygame.draw.line(s, (70, 140, 62), (x, y), (x - 2, y - 6), 2)
        for _ in range(26):
            x, y = rng.randrange(WIDTH), rng.randrange(320, HEIGHT - 10)
            col = rng.choice([(255, 255, 255), (255, 226, 90), (255, 140, 170)])
            pygame.draw.rect(s, col, (x, y, 4, 4))
    _cache[key] = s
    return s
