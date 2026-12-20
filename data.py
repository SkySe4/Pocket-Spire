"""Yaratık verileri, saldırılar, element çarpanları, kat/boss verileri ve oyun durumu."""
import random

from settings import MAX_LEVEL, MAX_TEAM

# --- Elementler --------------------------------------------------------------
TYPE_NAMES = {"ates": "Ateş", "su": "Su", "cimen": "Çimen", "normal": "Normal"}
TYPE_COLORS = {
    "ates": (238, 112, 52),
    "su": (70, 144, 232),
    "cimen": (92, 192, 82),
    "normal": (172, 172, 182),
}
_ADVANTAGE = {("ates", "cimen"), ("cimen", "su"), ("su", "ates")}


def type_multiplier(attack_type, defend_type):
    """Ateş > Çimen > Su > Ateş. Diğer her şey nötr (x1)."""
    if (attack_type, defend_type) in _ADVANTAGE:
        return 2.0
    if (defend_type, attack_type) in _ADVANTAGE:
        return 0.5
    return 1.0


# --- Saldırılar --------------------------------------------------------------
MOVES = {
    "Vuruş": {"type": "normal", "power": 40},
    "Hızlı Çarpma": {"type": "normal", "power": 45},
    "Gövde Atışı": {"type": "normal", "power": 55},
    "Kor Püskürtme": {"type": "ates", "power": 50},
    "Alev Topu": {"type": "ates", "power": 65},
    "Su Fışkırtması": {"type": "su", "power": 50},
    "Dalga Darbesi": {"type": "su", "power": 65},
    "Yaprak Bıçağı": {"type": "cimen", "power": 50},
    "Sarmaşık Kırbacı": {"type": "cimen", "power": 65},
    "Kaya Yıkımı": {"type": "normal", "power": 55},
    "Yer Sarsıntısı": {"type": "normal", "power": 60},
    "Şimşek Kuyruğu": {"type": "su", "power": 50},
    "Fırtına Çarpması": {"type": "su", "power": 60},
    "Kara Büyü": {"type": "normal", "power": 50},
    "Cehennem Alevi": {"type": "ates", "power": 60},
}

# --- Türler --------------------------------------------------------------------
# hp/atk/def/spd: taban değerler, exp: kazanılan XP çarpanı
SPECIES = {
    # Başlangıç yaratıkları
    "pirolo": {
        "name": "Pirolo", "type": "ates", "kind": "starter",
        "hp": 45, "atk": 54, "def": 44, "spd": 56, "exp": 60,
        "learnset": [(1, "Vuruş"), (1, "Kor Püskürtme"), (8, "Alev Topu")],
        "desc": "Kuyruğundaki alev, keyfine göre büyür.",
    },
    "akuvi": {
        "name": "Akuvi", "type": "su", "kind": "starter",
        "hp": 52, "atk": 46, "def": 52, "spd": 44, "exp": 60,
        "learnset": [(1, "Vuruş"), (1, "Su Fışkırtması"), (8, "Dalga Darbesi")],
        "desc": "Yüzgeçleriyle suyu yayına çevirir.",
    },
    "yaprili": {
        "name": "Yaprili", "type": "cimen", "kind": "starter",
        "hp": 52, "atk": 48, "def": 50, "spd": 42, "exp": 60,
        "learnset": [(1, "Vuruş"), (1, "Yaprak Bıçağı"), (8, "Sarmaşık Kırbacı")],
        "desc": "Sırtındaki çiçek güneşle birlikte açar.",
    },
    # Vahşi yaratıklar
    "tuylus": {
        "name": "Tüylüş", "type": "normal", "kind": "wild",
        "hp": 50, "atk": 48, "def": 46, "spd": 54, "exp": 58,
        "learnset": [(1, "Vuruş"), (1, "Hızlı Çarpma"), (9, "Gövde Atışı")],
        "desc": "Çalılıkların yumuşak tüylü sakini.",
    },
    "ucari": {
        "name": "Uçarı", "type": "normal", "kind": "wild",
        "hp": 44, "atk": 52, "def": 42, "spd": 66, "exp": 58,
        "learnset": [(1, "Vuruş"), (1, "Hızlı Çarpma"), (9, "Gövde Atışı")],
        "desc": "Çok hızlı, çok meraklı bir kuş.",
    },
    # Kule bossları
    "kaya_bekci": {
        "name": "Kaya Bekçisi", "type": "normal", "kind": "boss",
        "hp": 66, "atk": 60, "def": 62, "spd": 36, "exp": 110,
        "learnset": [(1, "Gövde Atışı"), (1, "Kaya Yıkımı"), (1, "Vuruş")],
        "desc": "Kule'nin ilk katını yüzyıllardır bekler.",
    },
    "firtina_ejder": {
        "name": "Fırtına Ejderi", "type": "su", "kind": "boss",
        "hp": 60, "atk": 54, "def": 50, "spd": 60, "exp": 140,
        "learnset": [(1, "Fırtına Çarpması"), (1, "Şimşek Kuyruğu"), (1, "Vuruş")],
        "desc": "Gök gürültüsüyle birlikte süzülür.",
    },
    "kule_efendisi": {
        "name": "Kule Efendisi", "type": "ates", "kind": "boss",
        "hp": 66, "atk": 56, "def": 52, "spd": 54, "exp": 180,
        "learnset": [(1, "Cehennem Alevi"), (1, "Kara Büyü"), (1, "Yer Sarsıntısı")],
        "desc": "Kule'nin tepesindeki alevli hükümdar.",
    },
}

STARTER_IDS = ["pirolo", "akuvi", "yaprili"]
WILD_IDS = ["tuylus", "ucari"]

FLOORS = [
    {"name": "Kat 1", "boss": "kaya_bekci", "level": 7, "title": "Kat 1 Bekçisi"},
    {"name": "Kat 2", "boss": "firtina_ejder", "level": 10, "title": "Kat 2 Bekçisi"},
    {"name": "Kat 3", "boss": "kule_efendisi", "level": 13, "title": "Kule Efendisi"},
]


def wild_pool(starter_id):
    """Çalılık havuzu: seçilmeyen 2 başlangıç + 2 vahşi = tam 4 tür."""
    return [s for s in STARTER_IDS if s != starter_id] + list(WILD_IDS)


def random_wild_level(team):
    top = max([c.level for c in team], default=5)
    lo = max(2, top - 2)
    hi = min(MAX_LEVEL, top + 1)
    return random.randint(lo, hi)


# --- Yaratık nesnesi ---------------------------------------------------------
class Creature:
    def __init__(self, species_id, level):
        self.species_id = species_id
        self.level = level
        self.xp = 0
        self.moves = self.compute_moves()
        self.hp = self.max_hp

    # Tür bilgileri
    @property
    def species(self):
        return SPECIES[self.species_id]

    @property
    def name(self):
        return self.species["name"]

    @property
    def type(self):
        return self.species["type"]

    # İstatistikler (Pokémon tarzı formül)
    @property
    def max_hp(self):
        return (2 * self.species["hp"] * self.level) // 100 + self.level + 10

    def _stat(self, base):
        return (2 * base * self.level) // 100 + 5

    @property
    def atk(self):
        return self._stat(self.species["atk"])

    @property
    def defense(self):
        return self._stat(self.species["def"])

    @property
    def spd(self):
        return self._stat(self.species["spd"])

    def compute_moves(self):
        result = []
        for lvl, move in self.species["learnset"]:
            if lvl <= self.level and move not in result:
                result.append(move)
        return result[:3]

    def xp_needed(self):
        return 10 * self.level + 20

    @property
    def fainted(self):
        return self.hp <= 0

    def heal(self):
        self.hp = self.max_hp

    def gain_xp(self, amount):
        """XP ekler. Her seviye atlaması için (yeni_seviye, [yeni_hamleler]) listesi döndürür."""
        results = []
        if self.level >= MAX_LEVEL:
            return results
        self.xp += amount
        while self.level < MAX_LEVEL and self.xp >= self.xp_needed():
            self.xp -= self.xp_needed()
            old_max = self.max_hp
            old_moves = list(self.moves)
            self.level += 1
            if self.hp > 0:
                self.hp += self.max_hp - old_max
            self.moves = self.compute_moves()
            results.append((self.level, [m for m in self.moves if m not in old_moves]))
        if self.level >= MAX_LEVEL:
            self.xp = 0
        return results


# --- Oyun durumu ---------------------------------------------------------------
class GameState:
    def __init__(self):
        self.reset()

    def reset(self):
        self.team = []
        self.starter_id = None
        self.defeated = [False, False, False]
        self.respawn_position()

    def respawn_position(self):
        self.map_name = "overworld"
        self.pos = (14, 18)
        self.facing = "up"

    def heal_all(self):
        for c in self.team:
            c.heal()

    def first_alive(self):
        for c in self.team:
            if c.hp > 0:
                return c
        return None

    def make_active(self, index):
        if 0 <= index < len(self.team):
            self.team.insert(0, self.team.pop(index))

    def release(self, index):
        if len(self.team) > 1 and 0 <= index < len(self.team):
            return self.team.pop(index)
        return None

    def can_add(self):
        return len(self.team) < MAX_TEAM
