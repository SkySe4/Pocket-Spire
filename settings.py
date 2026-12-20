"""Oyun sabitleri, renkler, HP eşikleri ve pencere ayarları."""
import math
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --- Pencere ---------------------------------------------------------------
WIDTH = 960
HEIGHT = 640
FPS = 60
TILE = 32
GAME_TITLE = "Pocket Spire"

# --- Oyun kuralları --------------------------------------------------------
ENCOUNTER_CHANCE = 0.05      # Yalnızca yeni bir çalılık karesine adım atınca hesaplanır
CATCH_CHANCE = 0.50          # Canı kırmızıyken yakalama şansı
MAX_TEAM = 3
MAX_LEVEL = 50
PLAYER_SPEED = 5.6           # saniyede kaç kare
INPUT_BLOCK_MS = 160         # Sahne geçişlerinde artık olayları yutmak için

# --- HP eşikleri -----------------------------------------------------------
HP_GREEN_ABOVE = 0.50        # oran > 0.50  -> yeşil
HP_YELLOW_ABOVE = 0.25       # 0.25 < oran <= 0.50 -> sarı, oran <= 0.25 -> kırmızı

# --- Durumlar (State Machine) ---------------------------------------------
STATE_TITLE = "TITLE"
STATE_STARTER = "STARTER_SELECT"
STATE_OVERWORLD = "OVERWORLD"
STATE_TOWER = "TOWER_FLOOR"
STATE_BATTLE = "BATTLE"
STATE_BAG = "BAG_MENU"
STATE_POKEMON = "POKEMON_MENU"
STATE_CONFIRM = "CONFIRM_EXIT"
STATE_VICTORY = "VICTORY"
STATE_GAMEOVER = "GAME_OVER"

# --- Renkler ---------------------------------------------------------------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
C_BG = (14, 12, 24)
C_TEXT = (244, 244, 250)
C_TEXT_DIM = (170, 176, 200)
C_PANEL = (26, 30, 54)
C_PANEL_BORDER = (236, 236, 246)
C_BTN = (54, 66, 118)
C_BTN_HOVER = (82, 100, 172)
C_BTN_DISABLED = (48, 50, 62)
C_ACCENT = (255, 214, 90)
C_DANGER = (224, 70, 60)
C_OK = (90, 210, 110)

HP_COLORS = {
    "green": (80, 204, 92),
    "yellow": (242, 202, 62),
    "red": (226, 72, 62),
}

# --- Sabit arayüz yerleşimi (x, y, genişlik, yükseklik) ---------------------
BAG_BUTTON_RECT = (826, 12, 122, 40)
ENEMY_INFO_RECT = (30, 34, 340, 82)
PLAYER_INFO_RECT = (590, 340, 340, 126)
BATTLE_ACTIONS_RECT = (556, 496, 384, 132)
MESSAGE_BOX_RECT = (20, 496, 520, 132)


# --- HP yardımcıları (savaş, menü ve yakalama için TEK kaynak) -------------
def get_hp_zone(hp, max_hp):
    """'green' | 'yellow' | 'red' döndürür. Arayüz rengi ve yakalama uygunluğu
    daima bu fonksiyondan gelir, bu yüzden asla çelişmez."""
    if max_hp <= 0:
        return "red"
    ratio = hp / max_hp
    if ratio > HP_GREEN_ABOVE:
        return "green"
    if ratio > HP_YELLOW_ABOVE:
        return "yellow"
    return "red"


def hp_percent(hp, max_hp):
    """Yüzdeyi yukarı yuvarlar; böylece gösterilen % ile bölge daima uyumlu olur
    (ör. %51 -> yeşil, %50 -> sarı, %25 -> kırmızı)."""
    if max_hp <= 0 or hp <= 0:
        return 0
    return min(100, int(math.ceil(hp * 100 / max_hp - 1e-9)))
