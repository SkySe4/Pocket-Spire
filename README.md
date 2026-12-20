# Pocket-Spire

Python ve Pygame kullanılarak geliştirilmiş, harici görsel veya ses dosyası gerektirmeyen (programatik piksel-art çizimli) 2D sıra tabanlı RPG oyunudur.

## Oyun Ne Yapar?

- **Başlangıç seçimi:** Alt ortadaki laboratuvardan 3 farklı başlangıç yaratığından biri seçilir.
- **Vahşi karşılaşmalar:** Dış alandaki çalılıklarda yürürken **%5** şansla savaş başlar. Karşılaşma havuzu; seçilmeyen 2 başlangıç yaratığı ile 2 ek vahşi yaratıktan (toplam 4 farklı tür) oluşur.
- **Renkli can barı sistemi:** Can oranına göre bar rengi **Yeşil** (`%51–100`), **Sarı** (`%26–50`) ve **Kırmızı** (`%0–25`) olarak değişir.
- **Yakalama ve takım sınırı:** Yalnızca canı kırmızı bölgede olan vahşi yaratıklar **%50** şansla yakalanabilir (kule boss'ları yakalanamaz ve boss savaşlarından kaçılamaz). Aktif takımda en fazla **3 yaratık** bulunabilir.
- **3 katlı kule:** Haritanın üst kısmında, her katında farklı bir boss barındıran 3 katlı kule yer alır. 3. kat bossu yenildiğinde oyun tamamlanır.
- **Çanta menüsü:** Takımdaki yaratıkları görüntüleyip yönetme (`Pokémonlar`) ve onaylı `Oyundan Çıkış` seçeneklerini içerir.

## Kontroller

- **Hareket:** `WASD` veya Yön Tuşları
- **Etkileşim / Mesaj geçme:** `E`, `Enter` veya `Space`
- **Çanta menüsü:** `TAB`, `B` veya `ESC`
- Menü ve savaş butonlarına **fare ile** de tıklanabilir.

## Dosya Yapısı

- `main.py` — Oyun döngüsü ve sahne yöneticisi
- `settings.py` — Pencere ayarları, renkler ve sabitler
- `data.py` — Yaratık, saldırı ve boss verileri
- `sprites.py` — `pygame.Surface` ile programatik piksel-art çizimleri
- `map_scene.py` — Ana harita, çarpışma ve 3 katlı kule mantığı
- `battle_scene.py` — Sıra tabanlı savaş, can barı, yakalama ve XP/seviye sistemi
- `ui.py` — Çanta, Pokémonlar ekranı ve ortak arayüz bileşenleri

## Nasıl Çalıştırılır?

Oyun `Python 3` ve `Pygame` (veya güncel Python sürümleriyle uyumlu `pygame-ce`) gerektirir. Depoda harici medya dosyası yoktur.

Örnek test ortamı: **Linux — Python 3.14.7, Pygame 2.6.1**

### Windows
```bat
py -m pip install pygame-ce
py main.py
```
> **Not:** `py` komutu tanınmazsa yerine `python` kullanın. Python 3.14+ üzerinde standart `pygame` yerine `pygame-ce` kurulması gerekir (kodda `import pygame` değişikliği gerekmez). Önceden standart `pygame` kuruluysa çakışmaması için önce `py -m pip uninstall pygame` çalıştırın.

### Linux / macOS
```bash
python3 -m pip install pygame-ce
python3 main.py
```
Arch / CachyOS tabanlı dağıtımlarda doğrudan sistem paketi de kullanılabilir:
```bash
sudo pacman -S python-pygame
python main.py
```

## Yapay Zeka Kullanımı

Bu proje geliştirilirken iki yapay zeka aracından farklı aşamalarda destek alındı:

- **Gemini:** Oyun kurallarının netleştirilip yapılandırılmış teknik promptlara dönüştürülmesi, test sırasında alınan ekran görüntülerinin ve terminal hata çıktılarının (`traceback`) analiz edilip hedefli düzeltme promptlarının hazırlanması, GitHub'a yükleme adımları ve `README.md` dokümantasyonunun oluşturulması için kullanıldı.
- **Claude (Sonnet 5.5):** Modüler 7 Python dosyasının ve programatik piksel-art yaratık/harita çizimlerinin ilk kod üretimi ile revizyon süreçlerinde (istenmeyen `Layout` özelliğinin kaldırılması, savaş ekranındaki saydamlık/siyah arka plan dikdörtgeni sorununun ve takım boşken kuleye girildiğinde boss savaşında oluşan `AttributeError` çökmesinin giderilmesi) kullanıldı.

Tüm oyun içi testler, hata/UX tespitleri (oyun adının `Pocket Spire` olarak güncellenmesi ve ortalanmış bilgilendirme kutuları dahil) ve GitHub yükleme süreci manuel olarak kontrol edilip doğrulandı.
