"""Sıra tabanlı savaş: hamleler, yakalama, değişim, XP/seviye atlama."""
import math
import random

import pygame

import sprites
from data import MOVES, TYPE_COLORS, TYPE_NAMES, type_multiplier
from settings import (
    BATTLE_ACTIONS_RECT, C_ACCENT, C_TEXT, C_TEXT_DIM, CATCH_CHANCE, ENEMY_INFO_RECT,
    HEIGHT, MAX_TEAM, MESSAGE_BOX_RECT, PLAYER_INFO_RECT, WIDTH, get_hp_zone,
)
from ui import (
    Button, ButtonMenu, Scene, action_button_rects, dim, draw_hp_bar, draw_info_box,
    draw_panel, draw_text, draw_wrapped, hp_text,
)

MSG_MIN_MS = 350       # Mesajı geçmek için asgari bekleme
MSG_AUTO_MS = 1450     # Otomatik ilerleme süresi
HP_ANIM_SPEED = 1.0    # saniyede max_hp oranı
ENEMY_BASE = (690, 292)
PLAYER_BASE = (250, 452)
MESSAGE_BOX = pygame.Rect(MESSAGE_BOX_RECT)
ACTION_RECT = pygame.Rect(BATTLE_ACTIONS_RECT)
ENEMY_INFO = pygame.Rect(ENEMY_INFO_RECT)
PLAYER_INFO = pygame.Rect(PLAYER_INFO_RECT)


def calc_damage(att, dfn, move_name):
    mv = MOVES[move_name]
    base = ((2 * att.level / 5 + 2) * mv["power"] * att.atk / max(1, dfn.defense)) / 50 + 2
    stab = 1.5 if mv["type"] == att.type else 1.0
    eff = type_multiplier(mv["type"], dfn.type)
    crit = random.random() < 1 / 16
    rnd = random.uniform(0.85, 1.0)
    dmg = max(1, int(base * stab * eff * (1.5 if crit else 1.0) * rnd))
    return dmg, eff, crit


class BattleScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.enemy = None
        self.menu = None
        self.finished = True

    # ------------------------------------------------------------------ başlatma
    def start(self, enemy, is_boss=False, boss_index=None):
        gs = self.game.gs
        self.enemy = enemy
        self.is_boss = is_boss
        self.boss_index = boss_index
        self.team = gs.team
        self.active = gs.first_alive()
        self.participants = {id(self.active)}
        self.hp_disp = {id(c): float(c.hp) for c in self.team + [enemy]}
        self.queue = []
        self.current = None
        self._pending = None
        self.advance_req = False
        self.over = False
        self.finished = False
        self._reported = False
        self.outcome = None
        self.lunge = {}
        self.hit = {}
        self.faint = {}
        self.catching = False
        self.catch_start = 0
        self.message = ""
        self.msg_start = 0
        self.prompt = ""
        self.menu = None
        self.menu_items = []
        self.new_catch = None
        self.ename = enemy.name if is_boss else "Vahşi " + enemy.name
        self.bg = sprites.make_battle_bg("tower" if is_boss else "field")
        self.mode = "QUEUE"
        if is_boss:
            self.say("%s yolunu kesti!" % enemy.name)
        else:
            self.say("%s belirdi!" % self.ename)
        self.say("Hadi %s!" % self.active.name)

    def enter(self, **kwargs):
        self.advance_req = False

    # --------------------------------------------------------------- olay kuyruğu
    def say(self, text, fn=None, tag=None):
        target = self._pending if self._pending is not None else self.queue
        target.append(("say", text, fn, tag))

    def do(self, fn, tag=None):
        target = self._pending if self._pending is not None else self.queue
        target.append(("do", None, fn, tag))

    def _run(self, fn):
        self._pending = []
        try:
            fn()
        finally:
            inserted = self._pending
            self._pending = None
            self.queue[0:0] = inserted

    def cancel_turn(self):
        self.queue = [e for e in self.queue if e[3] != "turn"]

    def anims_settled(self):
        for c in self.team + [self.enemy]:
            if abs(self.hp_disp.get(id(c), c.hp) - c.hp) > 0.5:
                return False
        return True

    def process_queue(self, now):
        while True:
            if self.current is not None:
                elapsed = now - self.msg_start
                if elapsed >= MSG_AUTO_MS or (self.advance_req and elapsed >= MSG_MIN_MS):
                    self.current = None
                    self.advance_req = False
                else:
                    return
            if self.mode != "QUEUE" or self.finished:
                return
            if not self.queue:
                if self.anims_settled():
                    self.set_mode("MENU")
                return
            ev = self.queue.pop(0)
            if ev[0] == "say":
                self.message = ev[1]
                self.msg_start = now
                self.current = "say"
                self.advance_req = False
                if ev[2]:
                    self._run(ev[2])
                return
            self._run(ev[2])

    # --------------------------------------------------------------------- modlar
    def team_alive_others(self):
        return [c for c in self.team if c.hp > 0 and c is not self.active]

    def set_mode(self, mode):
        self.mode = mode
        self.menu = None
        self.menu_items = []
        panel = ACTION_RECT
        if mode == "MENU":
            self.prompt = "Ne yapmalı %s?" % self.active.name
            rects = action_button_rects(panel, 4)
            self.menu = ButtonMenu([
                Button(rects[0], "Saldır"),
                Button(rects[1], "Yakala", "Sadece vahşi" if self.is_boss else None, enabled=not self.is_boss),
                Button(rects[2], "Pokémonlar", enabled=bool(self.team_alive_others())),
                Button(rects[3], "Kaç", "Boss'tan kaçılmaz" if self.is_boss else None, enabled=not self.is_boss),
            ], cols=2)
        elif mode == "MOVES":
            self.prompt = "Hangi hamleyi kullanacaksın?"
            rects = action_button_rects(panel, 4)
            buttons = []
            for i, mv in enumerate(self.active.moves):
                info = MOVES[mv]
                buttons.append(Button(rects[i], mv, "%s • Güç %d" % (TYPE_NAMES[info["type"]], info["power"]),
                                      accent=TYPE_COLORS[info["type"]]))
            buttons.append(Button(rects[3], "Geri"))
            self.menu = ButtonMenu(buttons, cols=2)
        elif mode in ("SWITCH", "FORCE_SWITCH"):
            self.prompt = "Hangi yaratığı göndereceksin?"
            buttons = []
            for i, c in enumerate(self.team):
                ok = c.hp > 0 and c is not self.active
                sub = "BAYILDI" if c.hp <= 0 else ("Savaşta" if c is self.active else None)
                buttons.append(Button(self.modal_row(i), "%s  Sv.%d" % (c.name, c.level), sub, enabled=ok, accent=TYPE_COLORS[c.type]))
                self.menu_items.append(c)
            if mode == "SWITCH":
                buttons.append(Button(self.modal_row(len(self.team), small=True), "Geri"))
            self.menu = ButtonMenu(buttons)
        elif mode == "REPLACE":
            self.prompt = "Takımın dolu! Kimi bırakacaksın?"
            buttons = []
            for i, c in enumerate(self.team):
                buttons.append(Button(self.modal_row(i + 1), "Bırak: %s  Sv.%d" % (c.name, c.level), None, accent=TYPE_COLORS[c.type]))
                self.menu_items.append(c)
            buttons.append(Button(self.modal_row(len(self.team) + 1), "Yenisini bırak: %s" % self.new_catch.name))
            self.menu = ButtonMenu(buttons)

    def modal_rect(self):
        return pygame.Rect(WIDTH // 2 - 290, 130, 580, 380)

    def modal_row(self, i, small=False):
        m = self.modal_rect()
        return pygame.Rect(m.x + 24, m.y + 70 + i * 72, m.w - 48, 62 if not small else 50)

    # ---------------------------------------------------------------------- girdi
    def handle_event(self, e):
        if self.mode == "QUEUE":
            if (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e)) or \
                    (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1):
                self.advance_req = True
            return
        if self.menu is None:
            return
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            if self.mode in ("MOVES", "SWITCH"):
                self.set_mode("MENU")
            return
        idx = self.menu.handle_event(e)
        if idx is not None:
            self.on_select(idx)

    def on_select(self, idx):
        mode = self.mode
        if mode == "MENU":
            if idx == 0:
                self.set_mode("MOVES")
            elif idx == 1:
                self.try_catch()
            elif idx == 2:
                self.set_mode("SWITCH")
            elif idx == 3:
                self.flee()
        elif mode == "MOVES":
            if idx < len(self.active.moves):
                self.choose_move(idx)
            else:
                self.set_mode("MENU")
        elif mode == "SWITCH":
            if idx < len(self.team):
                self.switch_to(self.menu_items[idx])
            else:
                self.set_mode("MENU")
        elif mode == "FORCE_SWITCH":
            self.send_out(self.menu_items[idx])
        elif mode == "REPLACE":
            if idx < len(self.team):
                self.resolve_replace(self.menu_items[idx])
            else:
                self.resolve_replace(None)

    # ------------------------------------------------------------------ aksiyonlar
    def player_first(self):
        a, b = self.active.spd, self.enemy.spd
        return a > b or (a == b and random.random() < 0.5)

    def choose_move(self, idx):
        move = self.active.moves[idx]
        self.mode = "QUEUE"
        steps = [("do", None, lambda: self.step_player(move), "turn"),
                 ("do", None, self.step_enemy, "turn")]
        if not self.player_first():
            steps.reverse()
        self.queue.extend(steps)

    def step_player(self, move):
        if self.over or self.active.hp <= 0 or self.enemy.hp <= 0:
            return
        self.attack(self.active, self.enemy, move, True)

    def pick_enemy_move(self):
        moves = self.enemy.moves
        if random.random() < 0.6:
            return max(moves, key=lambda m: MOVES[m]["power"] * type_multiplier(MOVES[m]["type"], self.active.type)
                       * (1.5 if MOVES[m]["type"] == self.enemy.type else 1.0))
        return random.choice(moves)

    def step_enemy(self):
        if self.over or self.enemy.hp <= 0 or self.active.hp <= 0:
            return
        self.attack(self.enemy, self.active, self.pick_enemy_move(), False)

    def attack(self, att, dfn, move_name, att_is_player):
        dmg, eff, crit = calc_damage(att, dfn, move_name)
        att_name = att.name if att_is_player else self.ename

        def hit():
            now = pygame.time.get_ticks()
            dfn.hp = max(0, dfn.hp - dmg)
            self.lunge[id(att)] = now
            self.hit[id(dfn)] = now

        self.say("%s %s kullandı!" % (att_name, move_name), fn=hit)
        if crit:
            self.say("Kritik vuruş!")
        if eff > 1:
            self.say("Çok etkili!")
        elif eff < 1:
            self.say("Pek etkili değil...")
        self.do(lambda: self.check_faint(dfn, not att_is_player))

    def mark_faint(self, c):
        self.faint[id(c)] = pygame.time.get_ticks()

    def check_faint(self, dfn, is_player_side):
        if dfn.hp > 0:
            return
        if is_player_side:
            self.say("%s bayıldı!" % dfn.name, fn=lambda: self.mark_faint(dfn))
            self.cancel_turn()
            if any(c.hp > 0 for c in self.team):
                self.do(lambda: self.set_mode("FORCE_SWITCH"))
            else:
                self.say("Tüm yaratıkların bayıldı...")
                self.do(lambda: self.end_battle("lose"))
        else:
            if self.is_boss:
                self.say("%s yenildi!" % dfn.name, fn=lambda: self.mark_faint(dfn))
            else:
                self.say("%s bayıldı!" % self.ename, fn=lambda: self.mark_faint(dfn))
            self.cancel_turn()
            self.award_xp()
            self.do(lambda: self.end_battle("win"))

    def award_xp(self):
        e = self.enemy
        base = max(1, e.species["exp"] * e.level // 4)
        others = []
        for c in self.team:
            if c.hp <= 0:
                continue
            if id(c) in self.participants:
                self.say("%s %d XP kazandı!" % (c.name, base), fn=lambda c=c, a=base: self.give_xp(c, a))
            else:
                others.append(c)
        if others:
            half = max(1, base // 2)
            self.say("Takımdaki diğer yaratıklar da %d XP kazandı." % half,
                     fn=lambda: [self.give_xp(c, half) for c in others])

    def give_xp(self, c, amount):
        for lvl, new_moves in c.gain_xp(amount):
            self.say("%s %d. seviyeye ulaştı!" % (c.name, lvl))
            for m in new_moves:
                self.say("%s yeni hamle öğrendi: %s!" % (c.name, m))

    def switch_to(self, c):
        old = self.active
        self.mode = "QUEUE"
        self.say("Geri dön, %s!" % old.name)

        def enter_new():
            self.active = c
            self.participants.add(id(c))

        self.say("Hadi %s!" % c.name, fn=enter_new)
        self.queue.append(("do", None, self.step_enemy, "turn"))

    def send_out(self, c):
        self.mode = "QUEUE"

        def enter_new():
            self.active = c
            self.participants.add(id(c))

        self.say("Hadi %s!" % c.name, fn=enter_new)

    def flee(self):
        if self.is_boss:
            return
        self.mode = "QUEUE"
        self.say("Başarıyla kaçtın!")
        self.do(lambda: self.end_battle("fled"))

    def try_catch(self):
        e = self.enemy
        if self.is_boss:
            return
        self.mode = "QUEUE"
        # Uygunluk: bayılmamış ve KIRMIZI bölgede (get_hp_zone ile ortak kural)
        if e.hp <= 0 or get_hp_zone(e.hp, e.max_hp) != "red":
            self.say("Yakalama için canı kırmızıya (%25 ve altı) düşürmelisin!")
            return
        success = random.random() < CATCH_CHANCE

        def start_anim():
            self.catching = True
            self.catch_start = pygame.time.get_ticks()

        self.say("Yakalama topu fırlatıldı!", fn=start_anim)
        self.say("Top sallanıyor...")
        if success:
            self.say("%s yakalandı!" % e.name)
            self.do(self.after_capture)
        else:
            def stop_anim():
                self.catching = False

            self.say("%s topu kırıp kurtuldu!" % e.name, fn=stop_anim)
            self.queue.append(("do", None, self.step_enemy, "turn"))

    def after_capture(self):
        e = self.enemy
        if len(self.team) < MAX_TEAM:
            self.team.append(e)
            self.say("%s takımına katıldı!" % e.name)
            self.do(lambda: self.end_battle("caught"))
        else:
            self.new_catch = e
            self.say("Takımın dolu! Bir yaratığı bırakman gerek.")
            self.do(lambda: self.set_mode("REPLACE"))

    def resolve_replace(self, old):
        e = self.new_catch
        self.mode = "QUEUE"
        if old is None:
            self.say("%s serbest bırakıldı." % e.name)
        else:
            idx = self.team.index(old)
            self.team[idx] = e
            self.say("%s serbest bırakıldı." % old.name)
            self.say("%s takımına katıldı!" % e.name)
        self.do(lambda: self.end_battle("caught"))

    def end_battle(self, outcome):
        self.outcome = outcome
        self.finished = True
        self.over = True
        self.queue = []

    # --------------------------------------------------------------------- update
    def update(self, dt):
        now = pygame.time.get_ticks()
        if self.enemy is None:
            return
        for c in self.team + [self.enemy]:
            cur = self.hp_disp.get(id(c), float(c.hp))
            speed = max(8.0, c.max_hp * HP_ANIM_SPEED) * dt
            if cur > c.hp:
                cur = max(float(c.hp), cur - speed)
            elif cur < c.hp:
                cur = min(float(c.hp), cur + speed)
            self.hp_disp[id(c)] = cur
        if self.mode == "QUEUE":
            self.process_queue(now)
        if self.finished and not self._reported and self.current is None:
            self._reported = True
            self.game.finish_battle(self.outcome)

    # ----------------------------------------------------------------------- çizim
    def draw_creature(self, screen, c, base, size, flip, is_player, now):
        t_f = self.faint.get(id(c))
        if t_f is not None and (now - t_f) / 600.0 >= 1.0:
            return
        img = sprites.get_creature(c.species_id, size, flip)
        ox = 0.0
        oy = 0.0
        visible = True
        if t_f is None:
            # Hafif nefes alma / yukarı-aşağı salınım (idle bob)
            oy += math.sin(now / 430.0 + (0.0 if is_player else 1.7)) * 3.0
        t = (now - self.lunge.get(id(c), -9999)) / 320.0
        if 0 <= t < 1:
            amp = math.sin(t * math.pi) * 34
            d = 1 if is_player else -1
            ox += d * amp
            oy -= d * amp * 0.4
        t = (now - self.hit.get(id(c), -9999)) / 420.0
        if 0 <= t < 1:
            ox += math.sin(t * 40) * 7
            if int(t * 9) % 2 == 0:
                visible = False
        if t_f is not None:
            tf = (now - t_f) / 600.0
            oy += tf * 70
            if int(tf * 10) % 2 == 1:
                visible = False
        if visible:
            sprites.blit_alpha(screen, img, (base[0] - size // 2 + ox, base[1] - size + oy))

    def draw(self, screen):
        now = pygame.time.get_ticks()
        screen.blit(self.bg, (0, 0))
        for center, w, h in ((ENEMY_BASE, 260, 52), (PLAYER_BASE, 300, 60)):
            sprites.draw_shadow(screen, (center[0], center[1] - 6), w, h)
        # Düşman
        esize = 200 if self.is_boss else 160
        if self.catching:
            wob = math.sin((now - self.catch_start) / 110.0) * 12
            ball = sprites.get_ball((220, 60, 60), 56)
            sprites.blit_alpha(screen, ball, (ENEMY_BASE[0] - 28 + wob, ENEMY_BASE[1] - 70))
        else:
            self.draw_creature(screen, self.enemy, ENEMY_BASE, esize, True, False, now)
        # Oyuncu
        if self.active is not None:
            self.draw_creature(screen, self.active, PLAYER_BASE, 200, False, True, now)
        # Bilgi kutuları
        draw_info_box(screen, ENEMY_INFO, self.enemy, self.hp_disp.get(id(self.enemy)), False, self.ename)
        draw_info_box(screen, PLAYER_INFO, self.active, self.hp_disp.get(id(self.active)), True)
        # Mesaj kutusu
        draw_panel(screen, MESSAGE_BOX)
        text = self.message if self.mode == "QUEUE" else self.prompt
        draw_wrapped(screen, text, pygame.Rect(MESSAGE_BOX.x + 20, MESSAGE_BOX.y + 16, MESSAGE_BOX.w - 40, MESSAGE_BOX.h - 32))
        if self.mode == "QUEUE" and self.current is not None and (now // 400) % 2 == 0:
            draw_text(screen, "▼", (MESSAGE_BOX.right - 24, MESSAGE_BOX.bottom - 26), 16, C_ACCENT, True, "center")
        # Aksiyon paneli ve modallar
        if self.mode in ("MENU", "MOVES"):
            draw_panel(screen, ACTION_RECT)
            self.menu.draw(screen)
        elif self.mode in ("SWITCH", "FORCE_SWITCH", "REPLACE"):
            dim(screen, 170)
            m = self.modal_rect()
            draw_panel(screen, m)
            title = {"SWITCH": "Pokémonlar", "FORCE_SWITCH": "Sıradaki yaratığını seç", "REPLACE": "Takım dolu!"}[self.mode]
            draw_text(screen, title, (m.centerx, m.y + 34), 26, C_ACCENT, True, "center")
            if self.mode == "REPLACE":
                draw_text(screen, "Yeni: %s Sv.%d — kimi bırakacaksın?" % (self.new_catch.name, self.new_catch.level),
                          (m.centerx, m.y + 62), 16, C_TEXT_DIM, False, "center")
                self.menu.draw(screen)
                for i, c in enumerate(self.team):
                    r = self.modal_row(i + 1)
                    self.draw_row_hp(screen, r, c)
            else:
                self.menu.draw(screen)
                for i, c in enumerate(self.team):
                    self.draw_row_hp(screen, self.modal_row(i), c)

    def draw_row_hp(self, screen, r, c):
        bar = pygame.Rect(r.right - 210, r.y + 12, 190, 12)
        draw_hp_bar(screen, bar, c.hp, c.max_hp)
        draw_text(screen, hp_text(c.hp, c.max_hp), (bar.centerx, bar.bottom + 10), 13, C_TEXT, False, "center")
