import pygame
import sys
import math
import time
import random
import os

pygame.init()
pygame.mixer.init()

# ─── Constants ───────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 1100, 700
FPS = 60

# Colors
BG_DARK     = (8, 12, 18)
BG_PANEL    = (12, 18, 28)
GREEN_MAIN  = (0, 255, 100)
GREEN_DIM   = (0, 160, 60)
GREEN_GLOW  = (0, 255, 100, 60)
CYAN        = (0, 220, 255)
RED_ERR     = (255, 60, 60)
GOLD        = (255, 200, 40)
WHITE       = (240, 245, 255)
GREY        = (100, 115, 130)
DARK_GREY   = (30, 40, 55)
SHOP_BG     = (10, 16, 26)
SHOP_BORDER = (0, 180, 80)

RES = os.path.join(os.path.dirname(__file__), "res")

# ─── Helpers ─────────────────────────────────────────────────────────────────
def load_img(name, size=None):
    path = os.path.join(RES, name)
    if not os.path.exists(path):
        return None
    img = pygame.image.load(path).convert_alpha()
    if size:
        img = pygame.transform.smoothscale(img, size)
    return img

def load_sound(name):
    path = os.path.join(RES, name)
    if not os.path.exists(path):
        return None
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        return None

def draw_glowing_rect(surf, color, rect, border=2, glow=8):
    for i in range(glow, 0, -2):
        alpha = max(10, 60 - i * 6)
        s = pygame.Surface((rect[2] + i*2, rect[3] + i*2), pygame.SRCALPHA)
        pygame.draw.rect(s, (*color[:3], alpha), s.get_rect(), border_radius=10)
        surf.blit(s, (rect[0]-i, rect[1]-i))
    pygame.draw.rect(surf, color, rect, border, border_radius=8)

def draw_text(surf, text, font, color, x, y, anchor="topleft", shadow=True):
    if shadow:
        shadow_surf = font.render(text, True, (0, 0, 0))
        sr = shadow_surf.get_rect(**{anchor: (x+2, y+2)})
        surf.blit(shadow_surf, sr)
    ts = font.render(text, True, color)
    r = ts.get_rect(**{anchor: (x, y)})
    surf.blit(ts, r)
    return r

def fmt_num(n):
    if n >= 1_000_000_000:
        return f"{n/1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(int(n))

# ─── Fonts ───────────────────────────────────────────────────────────────────
pygame.font.init()
FONT_TITLE  = pygame.font.SysFont("Consolas", 42, bold=True)
FONT_BIG    = pygame.font.SysFont("Consolas", 32, bold=True)
FONT_MED    = pygame.font.SysFont("Consolas", 22, bold=True)
FONT_SMALL  = pygame.font.SysFont("Consolas", 16)
FONT_TINY   = pygame.font.SysFont("Consolas", 13)

# ─── Particles ───────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1.5, 5)
        self.x = x + random.uniform(-10, 10)
        self.y = y + random.uniform(-10, 10)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 1
        self.life = random.randint(20, 40)
        self.max_life = self.life
        self.color = random.choice([GREEN_MAIN, CYAN, (180, 255, 180)])
        self.size = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.life -= 1

    def draw(self, surf):
        a = self.life / self.max_life
        c = (*self.color[:3], int(255 * a))
        s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, c, (self.size, self.size), max(1, int(self.size * a)))
        surf.blit(s, (int(self.x)-self.size, int(self.y)-self.size))

# ─── Floating score text ──────────────────────────────────────────────────────
class FloatText:
    def __init__(self, x, y, text, color=GREEN_MAIN):
        self.x = x
        self.y = y
        self.text = text
        self.life = 55
        self.max_life = 55
        self.color = color
        self.vy = -2

    def update(self):
        self.y += self.vy
        self.vy *= 0.93
        self.life -= 1

    def draw(self, surf):
        a = int(255 * self.life / self.max_life)
        c = (*self.color[:3], a)
        s = FONT_MED.render(self.text, True, c)
        surf.blit(s, s.get_rect(center=(int(self.x), int(self.y))))

# ─── Login Screen ─────────────────────────────────────────────────────────────
class LoginScreen:
    def __init__(self, screen):
        self.screen = screen
        self.nickname = ""
        self.password = ""
        self.active_field = "nick"   # "nick" | "pass"
        self.error = ""
        self.done = False
        self.tick = 0
        self.matrix_chars = []
        self._init_matrix()

    def _init_matrix(self):
        for _ in range(60):
            self.matrix_chars.append({
                "x": random.randint(0, SCREEN_W),
                "y": random.uniform(-SCREEN_H, 0),
                "speed": random.uniform(1.5, 4),
                "char": random.choice("01アイウエオカキクケコABCDEF$#@!"),
                "alpha": random.randint(30, 120),
            })

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.active_field = "pass" if self.active_field == "nick" else "nick"
            elif event.key == pygame.K_RETURN:
                self._try_login()
            elif event.key == pygame.K_BACKSPACE:
                if self.active_field == "nick":
                    self.nickname = self.nickname[:-1]
                else:
                    self.password = self.password[:-1]
            else:
                ch = event.unicode
                if ch.isprintable():
                    if self.active_field == "nick" and len(self.nickname) < 20:
                        self.nickname += ch
                    elif self.active_field == "pass" and len(self.password) < 30:
                        self.password += ch

    def _try_login(self):
        if len(self.nickname.strip()) == 0:
            self.error = "[ ERROR ] Nickname не должен быть пустым"
            return
        if len(self.password) == 0:
            self.error = "[ ERROR ] Password не должен быть пустым"
            return
        # STUB: always accept
        self.done = True

    def update(self):
        self.tick += 1
        for m in self.matrix_chars:
            m["y"] += m["speed"]
            if m["y"] > SCREEN_H:
                m["y"] = random.uniform(-100, 0)
                m["x"] = random.randint(0, SCREEN_W)
                m["char"] = random.choice("01アイウエオカキクケコABCDEF$#@!>/\\")

    def draw(self):
        self.screen.fill(BG_DARK)
        # Matrix rain
        for m in self.matrix_chars:
            c = (*GREEN_MAIN[:3], m["alpha"])
            s = FONT_TINY.render(m["char"], True, c)
            self.screen.blit(s, (m["x"], int(m["y"])))

        cx = SCREEN_W // 2
        # Panel
        panel = pygame.Surface((480, 380), pygame.SRCALPHA)
        panel.fill((10, 18, 28, 210))
        self.screen.blit(panel, (cx-240, 150))
        draw_glowing_rect(self.screen, GREEN_MAIN, (cx-240, 150, 480, 380), border=2, glow=14)

        # Title
        pulse = 0.7 + 0.3 * math.sin(self.tick * 0.06)
        tc = (int(GREEN_MAIN[0]*pulse), int(GREEN_MAIN[1]*pulse), int(GREEN_MAIN[2]*pulse))
        draw_text(self.screen, "BUG BOUNTY CLICKER", FONT_TITLE, tc, cx, 175, anchor="midtop")
        draw_text(self.screen, "[ AUTHENTICATE ]", FONT_SMALL, CYAN, cx, 222, anchor="midtop")

        # Nickname field
        nick_active = self.active_field == "nick"
        nick_color = GREEN_MAIN if nick_active else GREY
        draw_text(self.screen, "NICKNAME:", FONT_SMALL, GREEN_DIM, cx-200, 285)
        nick_rect = pygame.Rect(cx-200, 305, 400, 38)
        pygame.draw.rect(self.screen, DARK_GREY, nick_rect, border_radius=5)
        draw_glowing_rect(self.screen, nick_color, nick_rect, border=2, glow=6 if nick_active else 2)
        nick_display = self.nickname + ("|" if nick_active and self.tick % 60 < 30 else "")
        draw_text(self.screen, nick_display, FONT_MED, WHITE, nick_rect.x+10, nick_rect.y+7)

        # Password field
        pass_active = self.active_field == "pass"
        pass_color = GREEN_MAIN if pass_active else GREY
        draw_text(self.screen, "PASSWORD:", FONT_SMALL, GREEN_DIM, cx-200, 360)
        pass_rect = pygame.Rect(cx-200, 380, 400, 38)
        pygame.draw.rect(self.screen, DARK_GREY, pass_rect, border_radius=5)
        draw_glowing_rect(self.screen, pass_color, pass_rect, border=2, glow=6 if pass_active else 2)
        pass_display = "*" * len(self.password) + ("|" if pass_active and self.tick % 60 < 30 else "")
        draw_text(self.screen, pass_display, FONT_MED, WHITE, pass_rect.x+10, pass_rect.y+7)

        # Login button
        btn_rect = pygame.Rect(cx-100, 438, 200, 44)
        pygame.draw.rect(self.screen, (0, 80, 30), btn_rect, border_radius=8)
        draw_glowing_rect(self.screen, GREEN_MAIN, btn_rect, border=2, glow=8)
        draw_text(self.screen, "[ LOGIN ]", FONT_MED, GREEN_MAIN, cx, 455, anchor="midtop")

        # Error
        if self.error:
            draw_text(self.screen, self.error, FONT_SMALL, RED_ERR, cx, 496, anchor="midtop")

        draw_text(self.screen, "TAB to switch fields  |  ENTER to login", FONT_TINY, GREY, cx, 528, anchor="midtop")

    def get_click(self, pos):
        cx = SCREEN_W // 2
        # field clicks
        if pygame.Rect(cx-200, 305, 400, 38).collidepoint(pos):
            self.active_field = "nick"
        elif pygame.Rect(cx-200, 380, 400, 38).collidepoint(pos):
            self.active_field = "pass"
        elif pygame.Rect(cx-100, 438, 200, 44).collidepoint(pos):
            self._try_login()

# ─── Leaderboard (stub) ───────────────────────────────────────────────────────
LEADERBOARD_STUB = [
    {"rank": 1, "name": "0xSh4d0w",    "score": 9_840_000},
    {"rank": 2, "name": "n3tR4nger",   "score": 5_210_000},
    {"rank": 3, "name": "v0idH4x",     "score": 3_100_000},
    {"rank": 4, "name": "bl4ckH00d",   "score": 1_870_000},
    {"rank": 5, "name": "xpl0itGod",   "score":   990_000},
    {"rank": 6, "name": "r3dT34m",     "score":   450_000},
    {"rank": 7, "name": "null_ptr",    "score":   210_000},
    {"rank": 8, "name": "B1tCr4ck",    "score":    88_000},
]

# ─── Shop ─────────────────────────────────────────────────────────────────────
class Shop:
    BASE_PRICES = [50, 200, 10]
    PRICE_MULT  = [2.0, 3.0, 1.0]   # price multiplier per purchase (item 3 can't be rebought)
    NAMES = [
        "+1 CLICK POWER",
        "AUTO-CLICKER  (×1)",
        "BUY A PLANE ✈  FLY INTO SUNSET",
    ]
    DESCS = [
        "Оттачивай скиллы хакинга.\nКаждый клик находит больше багов.",
        "Задеплой бота. Пассивный доход.\n+1 баг каждые 0.2 сек.",
        "Отставка. Купить личный джет.\n[ЭКСТРЕМАЛЬНО ДОРОГО]  [WARNING]",
    ]

    def __init__(self):
        self.open = False
        self.prices = list(self.BASE_PRICES)
        self.counts = [0, 0, 0]   # purchased counts

    def get_price(self, idx):
        return int(self.prices[idx])

    def try_buy(self, idx, score):
        price = self.get_price(idx)
        if score >= price:
            self.prices[idx] = int(self.prices[idx] * self.PRICE_MULT[idx]) if idx < 2 else self.prices[idx]
            self.counts[idx] += 1
            return True, price
        return False, 0

# ─── Main Game ────────────────────────────────────────────────────────────────
class Game:
    def __init__(self, screen, nickname):
        self.screen = screen
        self.nickname = nickname
        self.score = 0
        self.click_power = 1
        self.auto_clickers = 0
        self.tick = 0
        self.particles = []
        self.float_texts = []
        self.shop = Shop()
        self.last_auto = time.time()

        # Bug scale animation
        self.bug_scale = 1.0
        self.bug_pulse = 0.0   # 0..1, counts down

        # Screamer state
        self.screamer_active = False
        self.screamer_tick = 0
        self.screamer_duration = FPS * 2.6  # 4 seconds

        # Bug level images
        self.bug_imgs = [
            load_img("bug_1.png", (170, 170)),
            load_img("bug_2.png", (170, 170)),
            load_img("bug_3.png", (170, 170)),
            load_img("bug_4.png", (170, 170)),
        ]
        self.fallback_bug_color = [(200, 60, 220), (240, 120, 30), (60, 200, 255), (255, 60, 60)]

        self.screamer_img  = load_img("screamer.png")
        self.screamer_snd  = load_sound("screamer.mp3")
        self.shop_icon_img = load_img("shop_icon.png", (36, 36))

        # Leaderboard (stub fetch)
        self.leaderboard = list(LEADERBOARD_STUB)

        # HEX matrix background lines
        self.hex_lines = [
            {"x": random.randint(0, SCREEN_W), "y": random.uniform(0, SCREEN_H),
             "speed": random.uniform(0.3, 1.0), "text": hex(random.randint(0, 0xFFFF))[2:].upper()}
            for _ in range(25)
        ]

    # ── Bug level ──────────────────────────────────────────────────────────────
    @property
    def bug_level(self):
        cp = self.shop.counts[0]
        if cp >= 30: return 3
        if cp >= 15: return 2
        if cp >= 5:  return 1
        return 0

    # ── Auto click ────────────────────────────────────────────────────────────
    def update_auto(self):
        if self.auto_clickers == 0:
            return
        now = time.time()
        interval = 0.2
        while now - self.last_auto >= interval:
            self.last_auto += interval
            gained = self.auto_clickers
            self.score += gained
            # small float text at auto position
            bx, by = self._bug_center()
            self.float_texts.append(
                FloatText(bx + random.randint(-30, 30),
                          by - 80 + random.randint(-20, 20),
                          f"+{gained}", GREEN_DIM)
            )

    def _bug_center(self):
        return (SCREEN_W // 2 - 30, SCREEN_H // 2 - 20)

    # ── Handle click on bug ───────────────────────────────────────────────────
    def on_bug_click(self, pos):
        bx, by = self._bug_center()
        br = pygame.Rect(bx - 85, by - 85, 170, 170)
        if br.collidepoint(pos):
            gained = self.click_power
            self.score += gained
            self.bug_pulse = 1.0
            for _ in range(12):
                self.particles.append(Particle(*pos))
            self.float_texts.append(FloatText(pos[0], pos[1]-20, f"+{gained}"))
            return True
        return False

    # ── Update ────────────────────────────────────────────────────────────────
    def update(self):
        self.tick += 1
        self.update_auto()

        # Pulse animation
        if self.bug_pulse > 0:
            self.bug_pulse -= 0.08
            self.bug_scale = 1.0 + 0.18 * math.sin(self.bug_pulse * math.pi)
        else:
            self.bug_pulse = 0
            self.bug_scale = 1.0

        # Particles
        self.particles = [p for p in self.particles if p.life > 0]
        for p in self.particles:
            p.update()

        # Float texts
        self.float_texts = [f for f in self.float_texts if f.life > 0]
        for f in self.float_texts:
            f.update()

        # Hex scrolling bg
        for h in self.hex_lines:
            h["y"] += h["speed"]
            if h["y"] > SCREEN_H:
                h["y"] = 0
                h["x"] = random.randint(0, SCREEN_W)
                h["text"] = hex(random.randint(0, 0xFFFFFF))[2:].upper()

        # Screamer timer
        if self.screamer_active:
            self.screamer_tick += 1
            if self.screamer_tick >= self.screamer_duration:
                self.screamer_active = False

    # ── Draw background ───────────────────────────────────────────────────────
    def draw_bg(self):
        self.screen.fill(BG_DARK)
        for h in self.hex_lines:
            c = (*GREEN_MAIN, 18)
            s = FONT_TINY.render(h["text"], True, c)
            self.screen.blit(s, (h["x"], int(h["y"])))

    # ── Draw HUD (score, nick, power) ─────────────────────────────────────────
    def draw_hud(self):
        # Top bar
        pygame.draw.rect(self.screen, BG_PANEL, (0, 0, SCREEN_W, 60))
        pygame.draw.line(self.screen, GREEN_DIM, (0, 60), (SCREEN_W, 60), 1)

        draw_text(self.screen, f"[ {self.nickname.upper()} ]", FONT_MED, CYAN, 20, 18)
        score_str = f"BUGS: {fmt_num(self.score)}"
        draw_text(self.screen, score_str, FONT_BIG, GREEN_MAIN, SCREEN_W//2, 12, anchor="midtop")
        draw_text(self.screen, f"CLICK PWR: {self.click_power}  |  AUTOCLICKERS: {self.auto_clickers}",
                  FONT_SMALL, GREY, SCREEN_W - 20, 22, anchor="topright")

    # ── Draw bug ──────────────────────────────────────────────────────────────
    def draw_bug(self):
        bx, by = self._bug_center()
        lvl = self.bug_level
        img = self.bug_imgs[lvl] if lvl < len(self.bug_imgs) else None

        size = int(170 * self.bug_scale)
        if img:
            scaled = pygame.transform.smoothscale(img, (size, size))
            self.screen.blit(scaled, scaled.get_rect(center=(bx, by)))
        else:
            # Fallback drawn bug
            col = self.fallback_bug_color[lvl]
            # Glow
            for i in range(30, 0, -5):
                gs = pygame.Surface((size + i*2, size + i*2), pygame.SRCALPHA)
                pygame.draw.circle(gs, (*col, max(5, 40-i*2)), (size//2+i, size//2+i), size//2+i//2)
                self.screen.blit(gs, (bx - size//2 - i, by - size//2 - i))
            pygame.draw.circle(self.screen, col, (bx, by), size//2)
            # Simple bug face
            pygame.draw.circle(self.screen, (0, 0, 0), (bx-18, by-12), 8)
            pygame.draw.circle(self.screen, (0, 0, 0), (bx+18, by-12), 8)
            pygame.draw.circle(self.screen, (255, 255, 255), (bx-16, by-12), 4)
            pygame.draw.circle(self.screen, (255, 255, 255), (bx+20, by-12), 4)
            # Antennae
            pygame.draw.line(self.screen, (0, 0, 0), (bx-15, by-size//2+5), (bx-30, by-size//2-15), 2)
            pygame.draw.line(self.screen, (0, 0, 0), (bx+15, by-size//2+5), (bx+30, by-size//2-15), 2)
            lvl_text = ["CVE-0", "CVE-1", "0-DAY", "RCE!!"][lvl]
            draw_text(self.screen, lvl_text, FONT_SMALL, WHITE, bx, by+12, anchor="midtop")

        # Glow ring when pulsing
        if self.bug_pulse > 0.1:
            ring_s = pygame.Surface((260, 260), pygame.SRCALPHA)
            alpha = int(120 * self.bug_pulse)
            pygame.draw.circle(ring_s, (*GREEN_MAIN, alpha), (130, 130), int(100 * self.bug_scale), 3)
            self.screen.blit(ring_s, (bx - 130, by - 130))

    # ── Draw particles + floats ───────────────────────────────────────────────
    def draw_effects(self):
        for p in self.particles:
            p.draw(self.screen)
        for f in self.float_texts:
            f.draw(self.screen)

    # ── Draw leaderboard (right panel) ────────────────────────────────────────
    def draw_leaderboard(self):
        lx, ly = SCREEN_W - 230, 80
        lw, lh = 215, 42 + len(self.leaderboard) * 30 + 20

        # Panel
        panel = pygame.Surface((lw, lh), pygame.SRCALPHA)
        panel.fill((8, 16, 28, 200))
        self.screen.blit(panel, (lx, ly))
        draw_glowing_rect(self.screen, GREEN_DIM, (lx, ly, lw, lh), border=1, glow=6)

        draw_text(self.screen, "// LEADERBOARD", FONT_SMALL, CYAN, lx + 10, ly + 8)
        draw_text(self.screen, "[STUB DATA]", FONT_TINY, GREY, lx + 10, ly + 26)

        for i, entry in enumerate(self.leaderboard):
            ey = ly + 50 + i * 30
            rank_color = [GOLD, (200, 200, 200), (180, 130, 60)][i] if i < 3 else GREY
            draw_text(self.screen, f"#{entry['rank']}", FONT_SMALL, rank_color, lx + 8, ey)
            draw_text(self.screen, entry["name"][:10], FONT_SMALL, WHITE, lx + 42, ey)
            draw_text(self.screen, fmt_num(entry["score"]), FONT_SMALL, GREEN_DIM, lx + lw - 8, ey, anchor="topright")

        # Player's own score blinking hint
        if self.tick % 80 < 50:
            draw_text(self.screen, f"> YOU: {fmt_num(self.score)}", FONT_SMALL, GREEN_MAIN, lx + 8, ly + lh - 24)

    # ── Draw shop button ──────────────────────────────────────────────────────
    def draw_shop_button(self):
        bx, by = 30, SCREEN_H - 70
        btn = pygame.Rect(bx, by, 160, 50)
        pygame.draw.rect(self.screen, (0, 60, 20), btn, border_radius=8)
        draw_glowing_rect(self.screen, GREEN_MAIN, btn, border=2, glow=8)
        if self.shop_icon_img:
            self.screen.blit(self.shop_icon_img, (bx + 8, by + 7))
            draw_text(self.screen, "[ SHOP ]", FONT_MED, GREEN_MAIN, bx + 52, by + 13)
        else:
            draw_text(self.screen, "[ SHOP ]", FONT_MED, GREEN_MAIN, bx + 80, by + 13, anchor="midtop")

    # ── Draw shop overlay ─────────────────────────────────────────────────────
    def draw_shop(self):
        # Dim background
        dim = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 180))
        self.screen.blit(dim, (0, 0))

        sw, sh = 680, 460
        sx = SCREEN_W//2 - sw//2
        sy = SCREEN_H//2 - sh//2

        panel = pygame.Surface((sw, sh), pygame.SRCALPHA)
        panel.fill((8, 16, 28, 240))
        self.screen.blit(panel, (sx, sy))
        draw_glowing_rect(self.screen, GREEN_MAIN, (sx, sy, sw, sh), border=2, glow=14)

        draw_text(self.screen, "// SHOP — BUG BOUNTY STORE", FONT_BIG, GREEN_MAIN, SCREEN_W//2, sy+14, anchor="midtop")
        draw_text(self.screen, f"YOUR BUGS: {fmt_num(self.score)}", FONT_MED, CYAN, SCREEN_W//2, sy+50, anchor="midtop")

        item_colors = [GREEN_MAIN, CYAN, (255, 80, 80)]
        for i in range(3):
            iy = sy + 90 + i * 110
            ir = pygame.Rect(sx+20, iy, sw-40, 95)
            col = item_colors[i]
            # Highlight if can afford
            if self.score >= self.shop.get_price(i):
                bg_col = (0, 40, 15) if i < 2 else (40, 0, 0)
            else:
                bg_col = (15, 20, 30)
            pygame.draw.rect(self.screen, bg_col, ir, border_radius=8)
            draw_glowing_rect(self.screen, col, ir, border=1, glow=6)

            draw_text(self.screen, self.shop.NAMES[i], FONT_MED, col, sx+36, iy+8)
            for li, line in enumerate(self.shop.DESCS[i].split("\n")):
                draw_text(self.screen, line, FONT_SMALL, GREY, sx+36, iy+30+li*18)
            price_str = f"COST: {fmt_num(self.shop.get_price(i))} bugs"
            if i == 1 and self.shop.counts[1] > 0:
                price_str += f"  [owned: {self.shop.counts[1]}]"
            draw_text(self.screen, price_str, FONT_MED, GOLD, sx+sw-50, iy+10, anchor="topright")

            # Buy button
            bbtn = pygame.Rect(sx+sw-140, iy+52, 110, 34)
            can = self.score >= self.shop.get_price(i)
            bcol = col if can else DARK_GREY
            pygame.draw.rect(self.screen, (0,0,0), bbtn, border_radius=6)
            draw_glowing_rect(self.screen, bcol, bbtn, border=2, glow=4 if can else 0)
            draw_text(self.screen, "[ BUY ]" if can else "[ -- ]",
                      FONT_SMALL, bcol, bbtn.centerx, bbtn.y+8, anchor="midtop")

        # Close hint
        draw_text(self.screen, "Press ESC or click outside to close", FONT_TINY, GREY, SCREEN_W//2, sy+sh-22, anchor="midtop")

    # ── Handle shop click ─────────────────────────────────────────────────────
    def handle_shop_click(self, pos):
        sw, sh = 680, 460
        sx = SCREEN_W//2 - sw//2
        sy = SCREEN_H//2 - sh//2

        # Click outside → close
        if not pygame.Rect(sx, sy, sw, sh).collidepoint(pos):
            self.shop.open = False
            return

        for i in range(3):
            iy = sy + 90 + i * 110
            bbtn = pygame.Rect(sx+sw-140, iy+52, 110, 34)
            if bbtn.collidepoint(pos):
                ok, spent = self.shop.try_buy(i, self.score)
                if ok:
                    self.score -= spent
                    if i == 0:
                        self.click_power += 1
                        self.float_texts.append(FloatText(SCREEN_W//2, SCREEN_H//2, "CLICK +1!", GOLD))
                    elif i == 1:
                        self.auto_clickers += 1
                        self.last_auto = time.time()
                        self.float_texts.append(FloatText(SCREEN_W//2, SCREEN_H//2, "AUTO-CLICKER!", CYAN))
                    elif i == 2:
                        # Screamer!
                        self.shop.open = False
                        self._trigger_screamer()
                else:
                    self.float_texts.append(FloatText(SCREEN_W//2, 400, "NOT ENOUGH BUGS!", RED_ERR))

    def _trigger_screamer(self):
        self.screamer_active = True
        self.screamer_tick = 0
        if self.screamer_snd:
            self.screamer_snd.play()

    # ── Draw screamer ─────────────────────────────────────────────────────────
    def draw_screamer(self):
        # Flash white
        flash_alpha = max(0, 255 - self.screamer_tick * 4)
        if flash_alpha > 0:
            fl = pygame.Surface((SCREEN_W, SCREEN_H))
            fl.fill((255, 255, 255))
            fl.set_alpha(flash_alpha)
            self.screen.blit(fl, (0, 0))

        if self.screamer_img:
            # Scale to fill screen with shake
            shake_x = random.randint(-8, 8) if self.screamer_tick < 40 else 0
            shake_y = random.randint(-8, 8) if self.screamer_tick < 40 else 0
            img_scaled = pygame.transform.smoothscale(self.screamer_img, (SCREEN_W, SCREEN_H))
            self.screen.blit(img_scaled, (shake_x, shake_y))
        else:
            # Fallback text screamer
            self.screen.fill((180, 0, 0))
            shake_x = random.randint(-10, 10) if self.screamer_tick < 40 else 0
            for line, col, sz in [
                ("YOU BOUGHT A PLANE!", FONT_TITLE, GREEN_MAIN),
                ("✈  FLYING INTO SUNSET  ✈", FONT_BIG, GOLD),
                ("CONGRATULATIONS, YOU WIN?", FONT_MED, WHITE),
            ]:
                pass
            draw_text(self.screen, "✈  PLANE ACQUIRED  ✈", FONT_TITLE, GOLD,
                      SCREEN_W//2 + shake_x, SCREEN_H//3 + shake_y, anchor="midtop")
            draw_text(self.screen, "GOODBYE, HACKER!", FONT_BIG, WHITE,
                      SCREEN_W//2 + shake_x, SCREEN_H//2 + shake_y, anchor="midtop")
            draw_text(self.screen, "You have truly made it.", FONT_MED, GREEN_MAIN,
                      SCREEN_W//2, SCREEN_H//2 + 60, anchor="midtop")

        # Fade out
        if self.screamer_tick > self.screamer_duration - 60:
            fade_alpha = int(255 * (self.screamer_tick - (self.screamer_duration - 60)) / 60)
            fade = pygame.Surface((SCREEN_W, SCREEN_H))
            fade.fill((0, 0, 0))
            fade.set_alpha(min(255, fade_alpha))
            self.screen.blit(fade, (0, 0))

    # ── Full draw ─────────────────────────────────────────────────────────────
    def draw(self):
        if self.screamer_active:
            self.draw_bg()
            self.draw_screamer()
            return

        self.draw_bg()
        self.draw_hud()
        self.draw_bug()
        self.draw_effects()
        self.draw_leaderboard()
        self.draw_shop_button()

        # Info hint
        draw_text(self.screen, "НАЖМИ НА БАГ И ПОЛУЧИ НАГРАДУ", FONT_SMALL, GREY,
                  SCREEN_W//2 - 30, SCREEN_H - 35, anchor="midtop")

        if self.shop.open:
            self.draw_shop()

    # ── Handle event ──────────────────────────────────────────────────────────
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.screamer_active:
                return
            if self.shop.open:
                self.handle_shop_click(pos)
                return
            # Shop button
            if pygame.Rect(30, SCREEN_H - 70, 160, 50).collidepoint(pos):
                self.shop.open = True
                return
            self.on_bug_click(pos)

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.shop.open:
                    self.shop.open = False


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():

    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Bug Bounty Clicker")
    pygame.display.set_icon(load_img("icon.png"))
    clock = pygame.time.Clock()

    login = LoginScreen(screen)
    game = None
    state = "login"   # "login" | "game"

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if state == "login":
                login.handle_event(event)
                if event.type == pygame.MOUSEBUTTONDOWN:
                    login.get_click(event.pos)
            elif state == "game":
                game.handle_event(event)

        if state == "login":
            login.update()
            login.draw()
            if login.done:
                game = Game(screen, login.nickname.strip())
                state = "game"

        elif state == "game":
            game.update()
            game.draw()

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()