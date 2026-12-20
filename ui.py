"""Ortak arayüz bileşenleri ve menü sahneleri (Başlık, Başlangıç seçimi, Çanta,
Pokémonlar, Çıkış onayı, Zafer, Oyun Bitti)."""
import math
import random
import sys

import pygame

import sprites
from data import (Creature, MOVES, SPECIES, STARTER_IDS, TYPE_COLORS, TYPE_NAMES)
from settings import (
    BLACK, C_ACCENT, C_BG, C_BTN, C_BTN_DISABLED, C_BTN_HOVER, C_DANGER, C_OK,
    C_PANEL, C_PANEL_BORDER, C_TEXT, C_TEXT_DIM, GAME_TITLE,
    HEIGHT, HP_COLORS, MAX_TEAM, STATE_BAG,
    STATE_OVERWORLD, STATE_POKEMON, WHITE, WIDTH, get_hp_zone, hp_percent,
)

# =============================================================================
#  Yazı tipi (Türkçe karakter desteği için fallback zinciri)
# =============================================================================
_FONT_CANDIDATES = [
    "dejavusans", "dejavu sans", "arial", "liberationsans", "verdana",
    "tahoma", "segoeui", "notosans", "freesans", "helvetica", "calibri",
]
_font_path = None
_font_path_checked = False
_font_cache = {}


def _find_font_path():
    global _font_path, _font_path_checked
    if _font_path_checked:
        return _font_path
    _font_path_checked = True
    for name in _FONT_CANDIDATES:
        try:
            path = pygame.font.match_font(name)
        except Exception:
            path = None
        if path:
            _font_path = path
            break
    return _font_path


def get_font(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        path = _find_font_path()
        try:
            font = pygame.font.Font(path, size) if path else pygame.font.SysFont(None, size + 6)
        except Exception:
            font = pygame.font.Font(None, size + 6)
        font.set_bold(bold and not path)
        _font_cache[key] = font
    return _font_cache[key]


def draw_text(surf, text, pos, size=20, color=C_TEXT, bold=False, anchor="topleft", shadow=True):
    font = get_font(size, bold)
    img = font.render(str(text), True, color)
    rect = img.get_rect(**{anchor: pos})
    if shadow:
        sh = font.render(str(text), True, (10, 8, 18))
        surf.blit(sh, rect.move(1, 2))
    surf.blit(img, rect)
    return rect


def wrap_text(text, font, max_width):
    """Kelimeleri kutuya sığacak şekilde satırlara böler (uzun kelimeler harf harf bölünür)."""
    lines = []
    for paragraph in str(text).split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            trial = word if not current else current + " " + word
            if font.size(trial)[0] <= max_width:
                current = trial
                continue
            if current:
                lines.append(current)
                current = ""
            while font.size(word)[0] > max_width and len(word) > 1:
                cut = len(word)
                while cut > 1 and font.size(word[:cut])[0] > max_width:
                    cut -= 1
                lines.append(word[:cut])
                word = word[cut:]
            current = word
        lines.append(current)
    return lines


def draw_wrapped(surf, text, rect, sizes=(22, 20, 18, 16), color=C_TEXT, line_gap=4):
    """Metni en büyük uygun yazı boyutunda, kutudan taşmadan çizer."""
    for size in sizes:
        font = get_font(size)
        lines = wrap_text(text, font, rect.w)
        lh = font.get_linesize() + line_gap
        if len(lines) * lh <= rect.h or size == sizes[-1]:
            y = rect.y
            for line in lines:
                if y + lh > rect.bottom + lh // 2:
                    break
                draw_text(surf, line, (rect.x, y), size, color)
                y += lh
            return


def draw_panel(surf, rect, fill=C_PANEL, border=C_PANEL_BORDER, width=3):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, (8, 8, 16), rect.move(3, 4), border_radius=8)
    pygame.draw.rect(surf, fill, rect, border_radius=8)
    pygame.draw.rect(surf, border, rect, width, border_radius=8)
    pygame.draw.rect(surf, (70, 78, 120), rect.inflate(-8, -8), 1, border_radius=6)


def dim(surf, alpha=150):
    overlay = sprites.new_alpha((WIDTH, HEIGHT), (6, 6, 14, alpha))
    surf.blit(overlay, (0, 0))


# =============================================================================
#  Buton ve menü
# =============================================================================
class Button:
    def __init__(self, rect, label, sub=None, enabled=True, accent=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.sub = sub
        self.enabled = enabled
        self.accent = accent

    def draw(self, surf, hover=False, selected=False):
        r = self.rect
        if not self.enabled:
            fill, txt = C_BTN_DISABLED, (168, 172, 190)
        else:
            fill = C_BTN_HOVER if (hover or selected) else C_BTN
            txt = C_TEXT
        pygame.draw.rect(surf, (8, 8, 16), r.move(2, 3), border_radius=7)
        pygame.draw.rect(surf, fill, r, border_radius=7)
        if self.accent:
            pygame.draw.rect(surf, self.accent, (r.x, r.y + 4, 6, r.h - 8), border_radius=3)
        border = C_ACCENT if (selected and self.enabled) else (140, 148, 190)
        pygame.draw.rect(surf, border, r, 3 if selected else 2, border_radius=7)
        cx = r.centerx + (3 if self.accent else 0)
        if self.sub:
            draw_text(surf, self.label, (cx, r.y + r.h * 0.33), 19, txt, True, "center")
            draw_text(surf, self.sub, (cx, r.y + r.h * 0.73), 15, (206, 212, 234), False, "center")
        else:
            draw_text(surf, self.label, (cx, r.centery), 20, txt, True, "center")


class ButtonMenu:
    """Fare + klavye ile gezilebilen buton grubu (cols>1 ise ızgara)."""

    def __init__(self, buttons, cols=1):
        self.buttons = buttons
        self.cols = cols
        self.sel = 0
        for i, b in enumerate(buttons):
            if b.enabled:
                self.sel = i
                break

    def handle_event(self, e):
        """Etkinleştirilen butonun indeksini döndürür, yoksa None."""
        n = len(self.buttons)
        if n == 0:
            return None
        if e.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(e.pos) and b.enabled:
                    self.sel = i
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(e.pos) and b.enabled:
                    self.sel = i
                    return i
        elif e.type == pygame.KEYDOWN:
            k = e.key
            step = 0
            if self.cols == 1:
                if k in (pygame.K_UP, pygame.K_w, pygame.K_LEFT, pygame.K_a):
                    step = -1
                elif k in (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_d):
                    step = 1
            else:
                if k in (pygame.K_LEFT, pygame.K_a):
                    step = -1
                elif k in (pygame.K_RIGHT, pygame.K_d):
                    step = 1
                elif k in (pygame.K_UP, pygame.K_w):
                    step = -self.cols
                elif k in (pygame.K_DOWN, pygame.K_s):
                    step = self.cols
            if step:
                new = self.sel + step
                if 0 <= new < n:
                    self.sel = new
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e):
                if self.buttons[self.sel].enabled:
                    return self.sel
        return None

    def draw(self, surf):
        mouse = pygame.mouse.get_pos()
        for i, b in enumerate(self.buttons):
            b.draw(surf, b.rect.collidepoint(mouse) and b.enabled, i == self.sel)


def action_button_rects(panel, n=4):
    pad, gap = 10, 8
    rows = (n + 1) // 2
    w = (panel.w - 2 * pad - gap) // 2
    h = (panel.h - 2 * pad - gap * (rows - 1)) // rows
    rects = []
    for i in range(n):
        r, c = divmod(i, 2)
        rects.append(pygame.Rect(panel.x + pad + c * (w + gap), panel.y + pad + r * (h + gap), w, h))
    return rects


# =============================================================================
#  HP barı, tür etiketi, bilgi kutusu
# =============================================================================
def draw_hp_bar(surf, rect, hp, max_hp):
    rect = pygame.Rect(rect)
    hp_i = int(math.ceil(max(0, hp) - 1e-9))
    pygame.draw.rect(surf, (20, 20, 30), rect, border_radius=5)
    inner = rect.inflate(-4, -4)
    ratio = max(0.0, min(1.0, hp / max_hp)) if max_hp > 0 else 0.0
    w = int(inner.w * ratio)
    if hp_i > 0 and w < 1:
        w = 1
    if w > 0:
        zone = get_hp_zone(hp_i, max_hp)
        pygame.draw.rect(surf, HP_COLORS[zone], (inner.x, inner.y, w, inner.h), border_radius=4)
        shine = sprites.new_alpha((w, max(2, inner.h // 3)), (255, 255, 255, 60))
        surf.blit(shine, (inner.x, inner.y))
    pygame.draw.rect(surf, (200, 204, 224), rect, 2, border_radius=5)


def hp_text(hp, max_hp):
    hp_i = int(math.ceil(max(0, hp) - 1e-9))
    return "HP %d/%d  (%%%d)" % (hp_i, max_hp, hp_percent(hp_i, max_hp))


def draw_type_chip(surf, pos, type_id):
    font = get_font(14, True)
    text = TYPE_NAMES[type_id]
    w = font.size(text)[0] + 14
    r = pygame.Rect(pos[0], pos[1], w, 20)
    pygame.draw.rect(surf, TYPE_COLORS[type_id], r, border_radius=10)
    pygame.draw.rect(surf, (20, 18, 30), r, 2, border_radius=10)
    draw_text(surf, text, r.center, 14, (20, 18, 30), True, "center", shadow=False)
    return r


def draw_info_box(surf, rect, c, disp_hp=None, show_xp=False, name_override=None):
    rect = pygame.Rect(rect)
    draw_panel(surf, rect)
    hp = c.hp if disp_hp is None else disp_hp
    draw_text(surf, name_override or c.name, (rect.x + 14, rect.y + 8), 22, C_TEXT, True)
    draw_text(surf, "Sv. %d" % c.level, (rect.right - 14, rect.y + 10), 20, C_ACCENT, True, "topright")
    draw_type_chip(surf, (rect.x + 14, rect.y + 36), c.type)
    bar = pygame.Rect(rect.x + 14, rect.y + 60, rect.w - 28, 14)
    draw_hp_bar(surf, bar, hp, c.max_hp)
    draw_text(surf, hp_text(hp, c.max_hp), (rect.right - 14, rect.y + 36), 15, C_TEXT, False, "topright")
    if show_xp:
        draw_text(surf, "XP", (rect.x + 14, rect.y + 82), 15, (150, 205, 255), True)
        draw_text(surf, "%d / %d" % (c.xp, c.xp_needed()), (rect.right - 14, rect.y + 82), 15, C_TEXT, False, "topright")
        xb = pygame.Rect(rect.x + 14, rect.y + 104, rect.w - 28, 10)
        pygame.draw.rect(surf, (20, 20, 30), xb, border_radius=5)
        ratio = min(1.0, c.xp / max(1, c.xp_needed()))
        if ratio > 0:
            pygame.draw.rect(surf, (90, 170, 255), (xb.x, xb.y, max(4, int(xb.w * ratio)), xb.h), border_radius=5)
        pygame.draw.rect(surf, (200, 204, 224), xb, 1, border_radius=5)


# =============================================================================
#  Sahne tabanı
# =============================================================================
class Scene:
    def __init__(self, game):
        self.game = game

    def enter(self, **kwargs):
        self.kwargs = kwargs

    def handle_event(self, e):
        self.last_event = e

    def update(self, dt):
        self.last_dt = dt

    def draw(self, screen):
        screen.fill(C_BG)


def confirm_key(e):
    return e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e)


# =============================================================================
#  TITLE
# =============================================================================
class TitleScene(Scene):
    def enter(self, **kwargs):
        cx = WIDTH // 2
        self.menu = ButtonMenu([
            Button((cx - 130, 330, 260, 54), "Başla"),
            Button((cx - 130, 398, 260, 54), "Oyundan Çık"),
        ])

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.game.open_confirm_exit()
            return
        idx = self.menu.handle_event(e)
        if idx == 0:
            self.game.new_game()
        elif idx == 1:
            self.game.open_confirm_exit()

    def draw(self, screen):
        screen.blit(sprites.make_battle_bg("field"), (0, 0))
        t = pygame.time.get_ticks() / 1000.0
        for i, sid in enumerate(STARTER_IDS):
            bob = int(math.sin(t * 2 + i) * 5)
            img = sprites.get_creature(sid, 80, flip=(i == 1))
            screen.blit(img, (220 + i * 240, 554 + bob))
        draw_text(screen, GAME_TITLE, (WIDTH // 2, 150), 64, C_ACCENT, True, "center")
        draw_text(screen, "Sıra tabanlı yaratık macerası", (WIDTH // 2, 214), 24, WHITE, False, "center")
        draw_text(screen, "3 katlı kuleyi fethet!", (WIDTH // 2, 250), 20, C_TEXT, False, "center")
        self.menu.draw(screen)
        panel = pygame.Rect(WIDTH // 2 - 300, 462, 600, 84)
        draw_panel(screen, panel)
        draw_text(screen, "WASD / Yön Tuşları: Yürü     E / Enter / Space: Etkileşim", (panel.centerx, panel.y + 20), 17, C_TEXT, False, "center")
        draw_text(screen, "TAB / B / ESC: Çanta     Fare ile de tıklayabilirsin", (panel.centerx, panel.y + 44), 17, C_TEXT, False, "center")
        draw_text(screen, "Çalılıklarda yaratıklar çıkar. Kırmızı canlıları yakalayabilirsin!", (panel.centerx, panel.y + 66), 15, C_TEXT_DIM, False, "center")


# =============================================================================
#  STARTER_SELECT
# =============================================================================
class StarterSelectScene(Scene):
    def enter(self, index=0, **kwargs):
        self.sel = max(0, min(2, index))
        self.cards = [pygame.Rect(45 + i * 300, 100, 270, 380) for i in range(3)]
        self.menu = None
        self.build_menu()

    def build_menu(self):
        name = SPECIES[STARTER_IDS[self.sel]]["name"]
        self.menu = ButtonMenu([
            Button((WIDTH // 2 - 290, 520, 280, 54), "Seç: " + name),
            Button((WIDTH // 2 + 10, 520, 280, 54), "Vazgeç"),
        ])

    def choose(self):
        self.game.choose_starter(STARTER_IDS[self.sel])

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_LEFT, pygame.K_a):
                self.sel = (self.sel - 1) % 3
                self.build_menu()
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self.sel = (self.sel + 1) % 3
                self.build_menu()
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e):
                self.choose()
            elif e.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.game.close_to_map()
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.cards):
                if r.collidepoint(e.pos):
                    self.sel = i
                    self.build_menu()
                    return
        if e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            idx = self.menu.handle_event(e)
            if idx == 0:
                self.choose()
            elif idx == 1:
                self.game.close_to_map()

    def draw(self, screen):
        screen.blit(sprites.make_battle_bg("field"), (0, 0))
        dim(screen, 120)
        draw_text(screen, "İlk Yaratığını Seç", (WIDTH // 2, 50), 40, C_ACCENT, True, "center")
        draw_text(screen, "← → ile gez, Enter ile seç", (WIDTH // 2, 84), 16, C_TEXT_DIM, False, "center")
        for i, r in enumerate(self.cards):
            sid = STARTER_IDS[i]
            sp = SPECIES[sid]
            selected = i == self.sel
            draw_panel(screen, r, fill=(40, 46, 82) if selected else C_PANEL,
                       border=C_ACCENT if selected else C_PANEL_BORDER, width=4 if selected else 3)
            bob = int(math.sin(pygame.time.get_ticks() / 300.0) * 4) if selected else 0
            screen.blit(sprites.get_creature(sid, 120), (r.centerx - 60, r.y + 18 + bob))
            draw_text(screen, sp["name"], (r.centerx, r.y + 160), 26, C_TEXT, True, "center")
            draw_type_chip(screen, (r.centerx - 28, r.y + 180), sp["type"])
            draw_wrapped(screen, sp["desc"], pygame.Rect(r.x + 16, r.y + 210, r.w - 32, 44), (16, 14), C_TEXT_DIM)
            stats = (("Can", sp["hp"]), ("Saldırı", sp["atk"]), ("Savunma", sp["def"]), ("Hız", sp["spd"]))
            for j, (label, val) in enumerate(stats):
                y = r.y + 262 + j * 18
                draw_text(screen, label, (r.x + 18, y), 14, C_TEXT_DIM, False, shadow=False)
                bar = pygame.Rect(r.x + 100, y + 3, 150, 9)
                pygame.draw.rect(screen, (20, 20, 30), bar, border_radius=4)
                pygame.draw.rect(screen, TYPE_COLORS[sp["type"]], (bar.x, bar.y, int(bar.w * min(1, val / 100)), bar.h), border_radius=4)
            moves = [m for lvl, m in sp["learnset"] if lvl <= 5]
            draw_text(screen, "Hamleler: " + ", ".join(moves), (r.centerx, r.bottom - 22), 13, C_TEXT, False, "center", shadow=False)
        self.menu.draw(screen)


# =============================================================================
#  BAG_MENU
# =============================================================================
class BagMenuScene(Scene):
    def enter(self, snapshot=None, **kwargs):
        if snapshot is not None:
            self.snapshot = snapshot
        elif not hasattr(self, "snapshot"):
            self.snapshot = None
        self.panel = pygame.Rect(WIDTH // 2 - 190, 190, 380, 270)
        x, w = self.panel.x + 30, self.panel.w - 60
        self.menu = ButtonMenu([
            Button((x, self.panel.y + 70, w, 56), "Pokémonlar"),
            Button((x, self.panel.y + 140, w, 56), "Oyundan Çıkış"),
        ])

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_TAB, pygame.K_b):
            self.game.close_to_map()
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and not self.panel.collidepoint(e.pos):
            self.game.close_to_map()
            return
        idx = self.menu.handle_event(e)
        if idx == 0:
            self.game.set_state(STATE_POKEMON)
        elif idx == 1:
            self.game.open_confirm_exit()

    def draw(self, screen):
        if self.snapshot is not None:
            screen.blit(self.snapshot, (0, 0))
        else:
            screen.fill(C_BG)
        dim(screen, 150)
        draw_panel(screen, self.panel)
        draw_text(screen, "ÇANTA", (self.panel.centerx, self.panel.y + 34), 30, C_ACCENT, True, "center")
        self.menu.draw(screen)
        draw_text(screen, "ESC / TAB / B: Kapat", (self.panel.centerx, self.panel.bottom - 28), 16, C_TEXT_DIM, False, "center")


# =============================================================================
#  POKEMON_MENU
# =============================================================================
class PokemonMenuScene(Scene):
    def enter(self, **kwargs):
        self.confirm_index = None
        self.confirm_menu = None
        self.menu = None
        self.note = ""
        self.note_until = 0
        self.back = Button((WIDTH // 2 - 110, 578, 220, 48), "Geri")

    @property
    def team(self):
        return self.game.gs.team

    def card_rects(self, i):
        card = pygame.Rect(30, 70 + i * 168, 900, 158)
        act = Button((card.right - 214, card.y + 22, 200, 54), "Aktif (1. Sıra) Yap",
                     enabled=(i != 0 and not self.team[i].fainted))
        rel = Button((card.right - 214, card.y + 86, 200, 54), "Serbest Bırak", enabled=len(self.team) > 1)
        return card, act, rel

    def handle_event(self, e):
        if self.confirm_menu is not None:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                self.confirm_index = None
                self.confirm_menu = None
                return
            idx = self.confirm_menu.handle_event(e)
            if idx == 0:
                gone = self.game.gs.release(self.confirm_index)
                if gone is not None:
                    self.note = "%s serbest bırakıldı." % gone.name
                    self.note_until = pygame.time.get_ticks() + 2200
                self.confirm_index = None
                self.confirm_menu = None
            elif idx == 1:
                self.confirm_index = None
                self.confirm_menu = None
            return
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_TAB, pygame.K_b, pygame.K_BACKSPACE):
            self.game.set_state(STATE_BAG)
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.back.rect.collidepoint(e.pos):
                self.game.set_state(STATE_BAG)
                return
            for i in range(len(self.team)):
                _, act, rel = self.card_rects(i)
                if act.enabled and act.rect.collidepoint(e.pos):
                    self.game.gs.make_active(i)
                    self.note = "%s artık aktif yaratık!" % self.game.gs.team[0].name
                    self.note_until = pygame.time.get_ticks() + 2200
                    return
                if rel.enabled and rel.rect.collidepoint(e.pos):
                    self.confirm_index = i
                    cx = WIDTH // 2
                    self.confirm_menu = ButtonMenu([
                        Button((cx - 170, 360, 150, 48), "Evet"),
                        Button((cx + 20, 360, 150, 48), "Hayır"),
                    ])
                    self.confirm_menu.sel = 1
                    return

    def draw(self, screen):
        screen.fill((20, 22, 40))
        draw_text(screen, "Pokémonlar", (WIDTH // 2, 36), 34, C_ACCENT, True, "center")
        mouse = pygame.mouse.get_pos()
        for i, c in enumerate(self.team):
            card, act, rel = self.card_rects(i)
            draw_panel(screen, card, fill=(38, 44, 78) if i == 0 else C_PANEL)
            screen.blit(sprites.get_creature(c.species_id, 120), (card.x + 10, card.y + 19))
            x = card.x + 140
            draw_text(screen, c.name, (x, card.y + 10), 26, C_TEXT, True)
            draw_type_chip(screen, (x + 170, card.y + 14), c.type)
            draw_text(screen, "Sv. %d" % c.level, (x + 250, card.y + 12), 22, C_ACCENT, True)
            if i == 0:
                draw_text(screen, "AKTİF", (x + 310, card.y + 14), 16, C_OK, True)
            if c.fainted:
                draw_text(screen, "BAYILDI", (x + 310, card.y + 14), 16, C_DANGER, True)
            draw_hp_bar(screen, pygame.Rect(x, card.y + 48, 270, 18), c.hp, c.max_hp)
            draw_text(screen, hp_text(c.hp, c.max_hp), (x, card.y + 70), 15, C_TEXT)
            xb = pygame.Rect(x, card.y + 100, 270, 10)
            pygame.draw.rect(screen, (20, 20, 30), xb, border_radius=5)
            ratio = min(1.0, c.xp / max(1, c.xp_needed()))
            if ratio > 0:
                pygame.draw.rect(screen, (90, 170, 255), (xb.x, xb.y, int(xb.w * ratio), xb.h), border_radius=5)
            pygame.draw.rect(screen, (200, 204, 224), xb, 1, border_radius=5)
            draw_text(screen, "XP %d/%d" % (c.xp, c.xp_needed()), (x, card.y + 114), 14, C_TEXT_DIM)
            draw_text(screen, "Hamleler", (x + 310, card.y + 44), 15, C_TEXT_DIM, True)
            for j, mv in enumerate(c.moves):
                info = MOVES[mv]
                y = card.y + 66 + j * 26
                pygame.draw.rect(screen, TYPE_COLORS[info["type"]], (x + 310, y + 3, 8, 16), border_radius=3)
                draw_text(screen, "%s  (Güç %d)" % (mv, info["power"]), (x + 326, y), 16, C_TEXT)
            for b in (act, rel):
                b.draw(screen, b.enabled and b.rect.collidepoint(mouse))
        self.back.draw(screen, self.back.rect.collidepoint(mouse), True)
        if self.note and pygame.time.get_ticks() < self.note_until:
            draw_text(screen, self.note, (WIDTH // 2, 556), 18, C_OK, True, "center")
        if self.confirm_menu is not None:
            dim(screen, 170)
            panel = pygame.Rect(WIDTH // 2 - 230, 270, 460, 160)
            draw_panel(screen, panel)
            name = self.team[self.confirm_index].name if self.confirm_index is not None and self.confirm_index < len(self.team) else ""
            draw_text(screen, "%s serbest bırakılsın mı?" % name, (panel.centerx, panel.y + 44), 22, C_TEXT, True, "center")
            draw_text(screen, "Bu işlem geri alınamaz.", (panel.centerx, panel.y + 76), 16, C_TEXT_DIM, False, "center")
            self.confirm_menu.draw(screen)


# =============================================================================
#  CONFIRM_EXIT
# =============================================================================
class ConfirmExitScene(Scene):
    def enter(self, return_state=STATE_OVERWORLD, snapshot=None, **kwargs):
        self.return_state = return_state
        self.snapshot = snapshot
        self.panel = pygame.Rect(WIDTH // 2 - 250, 230, 500, 190)
        cx = WIDTH // 2
        self.menu = ButtonMenu([
            Button((cx - 190, 340, 170, 52), "Evet"),
            Button((cx + 20, 340, 170, 52), "Hayır"),
        ])
        self.menu.sel = 1

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.game.set_state(self.return_state)
            return
        idx = self.menu.handle_event(e)
        if idx == 0:
            self.game.quit_game()
        elif idx == 1:
            self.game.set_state(self.return_state)

    def draw(self, screen):
        if self.snapshot is not None:
            screen.blit(self.snapshot, (0, 0))
        else:
            screen.fill(C_BG)
        dim(screen, 180)
        draw_panel(screen, self.panel)
        draw_text(screen, "Çıkmak istediğine emin misin?", (self.panel.centerx, self.panel.y + 48), 26, C_TEXT, True, "center")
        draw_text(screen, "(Evet / Hayır)", (self.panel.centerx, self.panel.y + 84), 18, C_TEXT_DIM, False, "center")
        self.menu.draw(screen)


# =============================================================================
#  VICTORY / GAME_OVER
# =============================================================================
class VictoryScene(Scene):
    def enter(self, **kwargs):
        self.confetti = []
        rng = random.Random()
        for _ in range(90):
            self.confetti.append([rng.uniform(0, WIDTH), rng.uniform(-HEIGHT, 0), rng.uniform(60, 160),
                                  rng.choice([(255, 214, 90), (240, 100, 110), (110, 200, 255), (130, 230, 140)]), rng.uniform(0, 6)])
        cx = WIDTH // 2
        self.menu = ButtonMenu([
            Button((cx - 130, 430, 260, 54), "Tekrar Oyna"),
            Button((cx - 130, 498, 260, 54), "Oyundan Çık"),
        ])

    def handle_event(self, e):
        idx = self.menu.handle_event(e)
        if idx == 0:
            self.game.new_game()
        elif idx == 1:
            self.game.open_confirm_exit()

    def update(self, dt):
        for p in self.confetti:
            p[1] += p[2] * dt
            p[0] += math.sin(p[4] + p[1] / 40.0) * 30 * dt
            if p[1] > HEIGHT:
                p[1] = -10

    def draw(self, screen):
        screen.blit(sprites.make_battle_bg("tower"), (0, 0))
        dim(screen, 90)
        for x, y, _, col, _ in self.confetti:
            pygame.draw.rect(screen, col, (int(x), int(y), 6, 6))
        screen.blit(sprites.get_creature("kule_efendisi", 120, True), (WIDTH // 2 - 60, 70))
        draw_text(screen, "ZAFER!", (WIDTH // 2, 230), 64, C_ACCENT, True, "center")
        draw_text(screen, "Tebrikler, 3 Katlı Kuleyi Tamamladın!", (WIDTH // 2, 310), 32, C_TEXT, True, "center")
        draw_text(screen, "Üç kat bekçisini de yendin ve Kule'nin efendisi oldun.", (WIDTH // 2, 356), 18, C_TEXT_DIM, False, "center")
        self.menu.draw(screen)


class GameOverScene(Scene):
    def enter(self, **kwargs):
        cx = WIDTH // 2
        self.menu = ButtonMenu([
            Button((cx - 130, 360, 260, 54), "Tekrar Dene"),
            Button((cx - 130, 428, 260, 54), "Oyundan Çık"),
        ])

    def handle_event(self, e):
        idx = self.menu.handle_event(e)
        if idx == 0:
            self.game.retry_after_defeat()
        elif idx == 1:
            self.game.open_confirm_exit()

    def draw(self, screen):
        screen.fill((16, 8, 14))
        for i in range(0, HEIGHT, 8):
            pygame.draw.line(screen, (22, 10, 18), (0, i), (WIDTH, i))
        draw_text(screen, "YENİLDİN...", (WIDTH // 2, 170), 64, C_DANGER, True, "center")
        draw_text(screen, "Tüm yaratıkların bayıldı.", (WIDTH // 2, 250), 26, C_TEXT, False, "center")
        draw_text(screen, "Takımın iyileşecek ve laboratuvarın önünde uyanacaksın.", (WIDTH // 2, 290), 18, C_TEXT_DIM, False, "center")
        draw_text(screen, "Yenilen bossların ilerlemesi korunur.", (WIDTH // 2, 318), 16, C_TEXT_DIM, False, "center")
        self.menu.draw(screen)
