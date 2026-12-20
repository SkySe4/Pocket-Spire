"""Ana harita, laboratuvar içi ve 3 katlı kule: hareket, çarpışma, etkileşim."""
import random

import pygame

import sprites
from data import (Creature, FLOORS, SPECIES, STARTER_IDS, TYPE_COLORS, random_wild_level, wild_pool)
from settings import (
    BAG_BUTTON_RECT, C_ACCENT, C_BG, C_TEXT, C_TEXT_DIM, ENCOUNTER_CHANCE, HEIGHT, PLAYER_SPEED,
    STATE_OVERWORLD, STATE_TOWER, TILE, WIDTH,
)
from ui import (Button, Scene, draw_hp_bar, draw_panel, draw_text, get_font, wrap_text)

BAG_RECT = pygame.Rect(BAG_BUTTON_RECT)
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
WALKABLE = set('.*,"DdGgfcXU')
FADE_MS = 280

# Laboratuvar masaları: (x, y) -> başlangıç yaratığı
LAB_TABLES = {(3, 3): "pirolo", (6, 3): "akuvi", (9, 3): "yaprili"}
BOSS_TILES = ((7, 3), (8, 3))


def build_overworld():
    w, h = 30, 20
    g = [["." for _ in range(w)] for _ in range(h)]
    rng = random.Random(7)

    def fill(x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = ch

    # Yollar
    fill(14, 6, 15, 12, ",")
    fill(8, 12, 21, 12, ",")
    fill(8, 12, 8, 18, ",")
    fill(21, 12, 21, 18, ",")
    fill(8, 18, 21, 18, ",")
    fill(3, 9, 26, 9, ",")
    fill(8, 9, 8, 12, ",")
    fill(21, 9, 21, 12, ",")
    # Çalılık kümeleri (köşeleri keserek doğal görünüm)
    clusters = [(2, 2, 6, 7), (23, 2, 27, 7), (2, 11, 6, 16), (23, 11, 27, 16), (9, 3, 11, 6), (18, 3, 20, 6)]
    for x0, y0, x1, y1 in clusters:
        fill(x0, y0, x1, y1, '"')
        for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            g[cy][cx] = "."
    # Süs çiçekleri
    for y in range(h):
        for x in range(w):
            if g[y][x] == "." and rng.random() < 0.06:
                g[y][x] = "*"
    # Çitler
    fill(10, 10, 13, 10, "F")
    fill(16, 10, 19, 10, "F")
    fill(9, 14, 10, 14, "F")
    fill(19, 14, 20, 14, "F")
    # Ağaçlar: çerçeve + dağınık kümeler (yollar ve çalılıklara dokunmaz)
    for x in range(w):
        g[0][x] = "T"
        g[h - 1][x] = "T"
    for y in range(h):
        g[y][0] = "T"
        g[y][w - 1] = "T"
    for _ in range(46):
        x, y = rng.randrange(1, w - 1), rng.randrange(1, h - 1)
        if g[y][x] in ".*" and not (12 <= x <= 17 and y <= 6) and not (10 <= x <= 19 and 13 <= y <= 17):
            g[y][x] = "T"
    # Kule (üst orta)
    fill(12, 1, 17, 1, "Y")
    fill(12, 2, 17, 4, "B")
    g[2][13] = "N"
    g[2][16] = "N"
    g[3][13] = "N"
    g[3][16] = "N"
    fill(12, 5, 17, 5, "B")
    g[5][14] = "G"
    g[5][15] = "g"
    # Laboratuvar (alt orta)
    fill(12, 14, 17, 15, "R")
    fill(12, 16, 17, 17, "W")
    g[16][13] = "V"
    g[16][16] = "V"
    g[17][14] = "D"
    g[17][15] = "d"
    return g


def build_lab():
    w, h = 16, 12
    g = [["f" for _ in range(w)] for _ in range(h)]
    for x in range(w):
        g[0][x] = "I"
        g[h - 1][x] = "I"
    for y in range(h):
        g[y][0] = "I"
        g[y][w - 1] = "I"
    for x in (1, 2, 3, 12, 13, 14):
        g[1][x] = "K"
    for (x, y) in LAB_TABLES:
        g[y][x] = "S"
    g[3][12] = "H"
    for y in range(5, 11):
        g[y][7] = "c"
        g[y][8] = "c"
    g[h - 1][7] = "X"
    g[h - 1][8] = "X"
    return g


def build_floor(index):
    w, h = 16, 12
    g = [["f" for _ in range(w)] for _ in range(h)]
    for x in range(w):
        g[0][x] = "I"
        g[h - 1][x] = "I"
    for y in range(h):
        g[y][0] = "I"
        g[y][w - 1] = "I"
    g[0][3] = "L"
    g[0][12] = "L"
    if index == 0:
        pillars = [(3, 4), (12, 4), (3, 7), (12, 7)]
    elif index == 1:
        pillars = [(4, 3), (11, 3), (4, 6), (11, 6), (4, 9), (11, 9)]
    else:
        pillars = [(3, 2), (12, 2), (3, 5), (12, 5), (3, 8), (12, 8), (5, 9), (10, 9)]
        for y in range(2, 11):
            g[y][7] = "c"
            g[y][8] = "c"
    for (x, y) in pillars:
        g[y][x] = "P"
    if index < 2:
        g[0][7] = "U"
        g[0][8] = "U"
    g[h - 1][7] = "X"
    g[h - 1][8] = "X"
    return g


class MapScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.maps = {
            "overworld": build_overworld(),
            "lab": build_lab(),
            "floor1": build_floor(0),
            "floor2": build_floor(1),
            "floor3": build_floor(2),
        }
        self.moving = False
        self.move_to = (0, 0)
        self.progress = 0.0
        self.parity = 0
        self.pending = None
        self.modal = None
        self._veil = None
        self.fade_until = 0
        self.flash_until = 0

    # -- Yardımcılar ---------------------------------------------------------
    @property
    def gs(self):
        return self.game.gs

    def grid(self):
        return self.maps[self.gs.map_name]

    def dims(self):
        g = self.grid()
        return len(g[0]), len(g)

    def offset(self):
        w, h = self.dims()
        return (WIDTH - w * TILE) // 2, (HEIGHT - h * TILE) // 2

    def theme(self):
        name = self.gs.map_name
        if name.startswith("floor"):
            return int(name[5:])
        return 0

    def floor_index(self):
        name = self.gs.map_name
        return int(name[5:]) - 1 if name.startswith("floor") else None

    def tile_at(self, x, y):
        w, h = self.dims()
        if 0 <= x < w and 0 <= y < h:
            return self.grid()[y][x]
        return None

    def boss_alive(self):
        fi = self.floor_index()
        return fi is not None and not self.gs.defeated[fi]

    def banner(self, text, ms=0):
        """Bilgilendirme mesajı: ekranın tam ortasında 'Tamam' butonlu modal kutu açar.
        (ms yalnızca eski çağrılarla uyum için; kutu Tamam'a basılana dek açık kalır.)"""
        font = get_font(22)
        inner_w = 470
        lines = wrap_text(text, font, inner_w)
        lh = font.get_linesize() + 6
        panel = pygame.Rect(0, 0, inner_w + 90, 40 + len(lines) * lh + 24 + 46 + 26)
        panel.center = (WIDTH // 2, HEIGHT // 2)
        button = pygame.Rect(0, 0, 170, 46)
        button.midbottom = (panel.centerx, panel.bottom - 24)
        self.modal = {"lines": lines, "panel": panel, "button": button, "lh": lh}

    def enter(self, **kwargs):
        self.modal = None
        self.moving = False
        self.pending = None
        self.progress = 0.0

    # -- Çarpışma --------------------------------------------------------------
    def can_walk(self, x, y, notify=True):
        ch = self.tile_at(x, y)
        if ch is None:
            return False
        if self.boss_alive() and (x, y) in BOSS_TILES:
            return False
        if ch in "Gg" and self.gs.map_name == "overworld" and self.gs.first_alive() is None:
            if notify:
                self.banner("Kuleye girmeden önce laboratuvardan ilk yaratığını seçmelisin!")
            return False
        if ch == "U":
            if self.boss_alive():
                if notify:
                    self.banner("Merdiven kilitli! Önce bu katın bekçisini yenmelisin.")
                return False
            return True
        return ch in WALKABLE

    # -- Girdi -------------------------------------------------------------------
    def handle_event(self, e):
        if self.modal:
            # Mesaj açıkken her olay burada tüketilir; haritaya sızmaz.
            closes_key = e.type == pygame.KEYDOWN and e.key in (
                pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e, pygame.K_ESCAPE)
            closes_click = (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1
                            and self.modal["button"].collidepoint(e.pos))
            if closes_key or closes_click:
                self.modal = None
            return
        if self.pending:
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_TAB, pygame.K_b, pygame.K_ESCAPE):
                self.game.open_bag()
            elif e.key in (pygame.K_e, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if not self.moving:
                    self.interact()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if BAG_RECT.collidepoint(e.pos):
                self.game.open_bag()

    def read_direction(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            return "up"
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            return "down"
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            return "left"
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            return "right"
        return None

    def try_move(self, d):
        gs = self.gs
        gs.facing = d
        dx, dy = DIRS[d]
        nx, ny = gs.pos[0] + dx, gs.pos[1] + dy
        if self.can_walk(nx, ny):
            self.moving = True
            self.move_to = (nx, ny)
            self.progress = 0.0
            return True
        return False

    def update(self, dt):
        now = pygame.time.get_ticks()
        if self.modal:
            return
        if self.pending:
            if now >= self.pending["at"]:
                p = self.pending
                self.pending = None
                self.game.start_battle(p["enemy"], p["boss"], p.get("index"))
            return
        carry = 0.0
        if self.moving:
            self.progress += dt * PLAYER_SPEED
            if self.progress >= 1.0:
                carry = min(0.5, self.progress - 1.0)
                self.gs.pos = self.move_to
                self.moving = False
                self.progress = 0.0
                self.parity ^= 1
                before = (self.gs.map_name, self.pending)
                self.on_arrive()
                if self.game.state not in (STATE_OVERWORLD, STATE_TOWER) or self.pending or self.modal:
                    return
                if before[0] != self.gs.map_name:
                    return
            else:
                return
        d = self.read_direction()
        if d and not self.moving:
            if self.try_move(d):
                self.progress = carry

    # -- Hareket sonrası olaylar -----------------------------------------------
    def on_arrive(self):
        gs = self.gs
        x, y = gs.pos
        ch = self.tile_at(x, y)
        name = gs.map_name
        if name == "overworld":
            if ch in "Dd":
                self.change_map("lab", (7, 10), "up")
            elif ch in "Gg":
                self.change_map("floor1", (7, 10), "up")
            elif ch == '"':
                self.grass_step()
        elif name == "lab":
            if ch == "X":
                self.change_map("overworld", (14, 18), "down")
        else:
            fi = self.floor_index()
            if ch == "X":
                if fi == 0:
                    self.change_map("overworld", (14, 6), "down")
                else:
                    self.change_map("floor%d" % fi, (7, 1), "down")
            elif ch == "U":
                self.change_map("floor%d" % (fi + 2), (7, 10), "up")
            elif self.boss_alive() and abs(x - 7.5) <= 2.5 and 1 <= y <= 5:
                self.start_boss()

    def grass_step(self):
        gs = self.gs
        if gs.starter_id is None:
            self.banner("Önce alt ortadaki laboratuvardan ilk yaratığını seçmelisin!", 3200)
            return
        # %5 olasılık: yalnızca yeni bir çalılık karesine adım atıldığında tek seferlik
        if random.random() < ENCOUNTER_CHANCE:
            species = random.choice(wild_pool(gs.starter_id))
            enemy = Creature(species, random_wild_level(gs.team))
            self.pending = {"enemy": enemy, "boss": False, "at": pygame.time.get_ticks() + 750, "kind": "wild"}

    def start_boss(self):
        if self.gs.first_alive() is None:
            self.banner("Bekçiyle savaşmak için bayılmamış bir yaratığın olmalı!")
            return
        fi = self.floor_index()
        info = FLOORS[fi]
        enemy = Creature(info["boss"], info["level"])
        self.pending = {"enemy": enemy, "boss": True, "index": fi, "at": pygame.time.get_ticks() + 900, "kind": "boss"}

    def change_map(self, name, pos, facing):
        gs = self.gs
        gs.map_name = name
        gs.pos = pos
        gs.facing = facing
        self.moving = False
        self.progress = 0.0
        self.fade_until = pygame.time.get_ticks() + FADE_MS
        target = STATE_TOWER if name.startswith("floor") else STATE_OVERWORLD
        if target != self.game.state:
            self.game.set_state(target)
        if name == "floor1" and not gs.defeated[0] and pos == (7, 10):
            self.banner("Kule'ye girdin. Her kat bir bekçi tarafından korunuyor!")

    # -- Etkileşim ---------------------------------------------------------------
    def interact(self):
        gs = self.gs
        dx, dy = DIRS[gs.facing]
        tx, ty = gs.pos[0] + dx, gs.pos[1] + dy
        ch = self.tile_at(tx, ty)
        if self.boss_alive() and (tx, ty) in BOSS_TILES:
            self.start_boss()
            return
        if gs.map_name == "lab":
            if ch == "S":
                if gs.starter_id is None:
                    idx = STARTER_IDS.index(LAB_TABLES[(tx, ty)])
                    self.game.set_state("STARTER_SELECT", index=idx)
                else:
                    self.banner("Masa boş. Zaten bir başlangıç yaratığı seçtin!")
            elif ch == "H":
                if not gs.team:
                    self.banner("İyileştirilecek yaratığın yok. Önce bir yaratık seç!")
                else:
                    gs.heal_all()
                    self.flash_until = pygame.time.get_ticks() + 500
                    self.banner("Takımın tamamen iyileşti! (Ücretsiz)")
            elif ch == "K":
                self.banner("Raflar yaratık ansiklopedileri ve araştırma notlarıyla dolu.")
        elif gs.map_name == "overworld":
            if ch in "Gg":
                self.banner("Kule'nin kapısı. İçeri yürümen yeterli!")
        elif ch == "U" and self.boss_alive():
            self.banner("Merdiven kilitli! Önce bu katın bekçisini yenmelisin.")

    # -- Çizim ---------------------------------------------------------------------
    def draw(self, screen):
        gs = self.gs
        now = pygame.time.get_ticks()
        screen.fill((18, 14, 26))
        ox, oy = self.offset()
        grid = self.grid()
        theme = self.theme()
        w, h = self.dims()
        for y in range(h):
            for x in range(w):
                screen.blit(sprites.get_tile(grid[y][x], theme), (ox + x * TILE, oy + y * TILE))
        # Masalardaki toplar
        if gs.map_name == "lab" and gs.starter_id is None:
            for (x, y), sid in LAB_TABLES.items():
                ball = sprites.get_ball(TYPE_COLORS[SPECIES[sid]["type"]], 20)
                screen.blit(ball, (ox + x * TILE + 6, oy + y * TILE + 2 + (1 if (now // 400) % 2 else 0)))
        # Kilitli merdiven
        if self.boss_alive() and gs.map_name.startswith("floor"):
            for x in (7, 8):
                screen.blit(sprites.get_lock(), (ox + x * TILE, oy))
        # Boss
        if self.boss_alive():
            fi = self.floor_index()
            img = sprites.get_creature(FLOORS[fi]["boss"], 80, True)
            bob = 2 if (now // 500) % 2 else 0
            screen.blit(img, (ox + 8 * TILE - 40, oy + 4 * TILE - 76 + bob))
        # Oyuncu
        px, py = gs.pos
        fx, fy = float(px), float(py)
        frame = 0
        if self.moving:
            t = self.progress
            fx = px + (self.move_to[0] - px) * t
            fy = py + (self.move_to[1] - py) * t
            frame = 1 if self.parity == 0 else 2
        pimg = sprites.get_player(gs.facing, frame)
        screen.blit(pimg, (ox + int(fx * TILE), oy + int(fy * TILE) - 4))
        if self.pending:
            if self.pending["kind"] == "boss":
                draw_text(screen, "!", (ox + int(8 * TILE), oy + 2 * TILE + 4), 40, (255, 90, 90), True, "center")
            draw_text(screen, "!", (ox + int(fx * TILE) + 16, oy + int(fy * TILE) - 22), 34, C_ACCENT, True, "center")
            if (now // 90) % 2 == 0:
                screen.blit(sprites.new_alpha((WIDTH, HEIGHT), (255, 255, 255, 70)), (0, 0))
        if now < self.flash_until:
            glow = sprites.new_alpha((WIDTH, HEIGHT), (120, 255, 170, int(110 * (self.flash_until - now) / 500)))
            screen.blit(glow, (0, 0))
        self.draw_hud(screen, now)
        if now < self.fade_until:
            fade = sprites.new_alpha((WIDTH, HEIGHT), (0, 0, 0, int(255 * (self.fade_until - now) / FADE_MS)))
            screen.blit(fade, (0, 0))
        if self.modal:
            self.draw_modal(screen)

    def draw_modal(self, screen):
        m = self.modal
        if self._veil is None:
            self._veil = sprites.new_alpha((WIDTH, HEIGHT), (0, 0, 0, 110))
        screen.blit(self._veil, (0, 0))
        draw_panel(screen, m["panel"])
        y = m["panel"].y + 38
        for line in m["lines"]:
            draw_text(screen, line, (m["panel"].centerx, y), 22, C_TEXT, False, "midtop")
            y += m["lh"]
        btn = m["button"]
        Button(btn, "Tamam").draw(screen, btn.collidepoint(pygame.mouse.get_pos()), True)

    def location_name(self):
        name = self.gs.map_name
        if name == "overworld":
            return "Başlangıç Ovası"
        if name == "lab":
            return "Yaratık Laboratuvarı"
        return "Kule - " + FLOORS[int(name[5:]) - 1]["name"]

    def draw_hud(self, screen, now):
        gs = self.gs
        # Konum ve takım özeti
        panel = pygame.Rect(10, 10, 240, 36 + max(1, len(gs.team)) * 30 - 4 if gs.team else 38)
        draw_panel(screen, panel)
        draw_text(screen, self.location_name(), (panel.x + 12, panel.y + 8), 18, C_ACCENT, True)
        for i, c in enumerate(gs.team):
            y = panel.y + 36 + i * 30
            draw_text(screen, "%s Sv.%d" % (c.name, c.level), (panel.x + 12, y), 14, C_TEXT, True)
            draw_hp_bar(screen, pygame.Rect(panel.x + 130, y + 2, 98, 12), c.hp, c.max_hp)
        # Çanta butonu (sabit konum)
        rect = BAG_RECT
        Button(rect, "Çanta (TAB)").draw(screen, rect.collidepoint(pygame.mouse.get_pos()))
        # Görev ipucu: üst ortadaki boş alanda, tek satırlık yarı saydam rozet
        if gs.starter_id is None and not self.pending and not self.modal:
            if gs.map_name == "overworld":
                msg = "Hedef: Laboratuvara gir ve ilk yaratığını seç!"
            elif gs.map_name == "lab":
                msg = "Hedef: Bir masadaki topa bak ve E'ye bas."
            else:
                msg = "Hedef: Önce laboratuvardan bir yaratık seç!"
            font = get_font(17, True)
            badge = pygame.Rect(0, 0, font.size(msg)[0] + 32, 30)
            badge.midtop = (WIDTH // 2, 14)
            plate = sprites.new_alpha(badge.size)
            pygame.draw.rect(plate, (10, 10, 24, 175), plate.get_rect(), border_radius=9)
            screen.blit(plate, badge.topleft)
            pygame.draw.rect(screen, C_ACCENT, badge, 2, border_radius=9)
            draw_text(screen, msg, badge.center, 17, C_ACCENT, True, "center")
