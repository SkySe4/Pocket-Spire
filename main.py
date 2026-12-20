"""Pocket Spire - oyun döngüsü ve sahne yöneticisi (State Machine).

Çalıştırma:  pip install pygame && python main.py
"""
import sys

import pygame

from battle_scene import BattleScene
from data import Creature, GameState
from map_scene import MapScene
from settings import (
    FPS, GAME_TITLE, HEIGHT, INPUT_BLOCK_MS, STATE_BAG, STATE_BATTLE, STATE_CONFIRM,
    STATE_GAMEOVER, STATE_OVERWORLD, STATE_POKEMON, STATE_STARTER,
    STATE_TITLE, STATE_TOWER, STATE_VICTORY, WIDTH,
)
from ui import (
    BagMenuScene, ConfirmExitScene, GameOverScene, PokemonMenuScene,
    StarterSelectScene, TitleScene, VictoryScene,
)


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(GAME_TITLE)
        self.clock = pygame.time.Clock()
        self.gs = GameState()
        self.map = MapScene(self)
        self.battle = BattleScene(self)
        self.bag = BagMenuScene(self)
        self.scenes = {
            STATE_TITLE: TitleScene(self),
            STATE_STARTER: StarterSelectScene(self),
            STATE_OVERWORLD: self.map,
            STATE_TOWER: self.map,
            STATE_BATTLE: self.battle,
            STATE_BAG: self.bag,
            STATE_POKEMON: PokemonMenuScene(self),
            STATE_CONFIRM: ConfirmExitScene(self),
            STATE_VICTORY: VictoryScene(self),
            STATE_GAMEOVER: GameOverScene(self),
        }
        self.state = None
        self.input_block_until = 0
        self.set_state(STATE_TITLE)

    # ------------------------------------------------------------ durum geçişi
    def set_state(self, new_state, **kwargs):
        """Her geçişte bekleyen olayları temizler ve kısa süre girdiyi yutar;
        böylece bir sahnenin tıklaması/tuşu bir sonrakine sızmaz."""
        self.state = new_state
        pygame.event.clear()
        self.input_block_until = pygame.time.get_ticks() + INPUT_BLOCK_MS
        self.scenes[new_state].enter(**kwargs)

    def map_state(self):
        return STATE_TOWER if self.gs.map_name.startswith("floor") else STATE_OVERWORLD

    def close_to_map(self):
        self.set_state(self.map_state())

    def open_bag(self):
        self.set_state(STATE_BAG, snapshot=self.screen.copy())

    def open_confirm_exit(self):
        self.set_state(STATE_CONFIRM, return_state=self.state, snapshot=self.screen.copy())

    def quit_game(self):
        pygame.quit()
        sys.exit()

    # ------------------------------------------------------------ oyun akışı
    def new_game(self):
        self.gs.reset()
        self.set_state(STATE_OVERWORLD)
        self.map.banner("Hoş geldin! Önce alt ortadaki laboratuvara gidip ilk yaratığını seç.", 4200)

    def choose_starter(self, species_id):
        gs = self.gs
        creature = Creature(species_id, 5)
        gs.team = [creature]
        gs.starter_id = species_id
        self.set_state(self.map_state())
        self.map.banner("%s takımına katıldı! Artık çalılıklarda yaratık arayabilirsin." % creature.name, 3600)

    def start_battle(self, enemy, is_boss=False, boss_index=None):
        if self.gs.first_alive() is None:
            # Savaşa sürülecek yaratık yok (takım boş ya da hepsi bayılmış): çökme yerine uyarı.
            self.set_state(self.map_state())
            if not self.gs.team:
                self.map.banner("Savaşa girmek için önce laboratuvardan ilk yaratığını seçmelisin!")
            else:
                self.map.banner("Tüm yaratıkların bayılmış! Önce laboratuvarda iyileştirmelisin.")
            return
        self.battle.start(enemy, is_boss, boss_index)
        self.set_state(STATE_BATTLE)

    def finish_battle(self, outcome):
        b = self.battle
        gs = self.gs
        if outcome == "lose":
            self.set_state(STATE_GAMEOVER)
            return
        if b.is_boss and outcome == "win":
            gs.defeated[b.boss_index] = True
            if b.boss_index == 2:
                self.set_state(STATE_VICTORY)
                return
            self.set_state(self.map_state())
            self.map.banner("Bekçi yenildi! Yukarı çıkan merdiven açıldı.", 3600)
            return
        self.set_state(self.map_state())
        if outcome == "caught":
            self.map.banner("Yeni yaratık yakaladın!", 2600)
        elif outcome == "fled":
            self.map.banner("Savaştan kaçtın.", 2000)
        elif outcome == "win":
            self.map.banner("Savaşı kazandın!", 2000)

    def retry_after_defeat(self):
        self.gs.heal_all()
        self.gs.respawn_position()
        self.set_state(STATE_OVERWORLD)
        self.map.banner("Laboratuvarın önünde uyandın. Takımın tamamen iyileşti.", 3600)

    # ------------------------------------------------------------ ana döngü
    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit_game()
                if pygame.time.get_ticks() < self.input_block_until:
                    continue
                state_before = self.state
                self.scenes[state_before].handle_event(event)
                if self.state != state_before:
                    break
            self.scenes[self.state].update(dt)
            self.scenes[self.state].draw(self.screen)
            pygame.display.flip()


def main():
    Game().run()


if __name__ == "__main__":
    main()
