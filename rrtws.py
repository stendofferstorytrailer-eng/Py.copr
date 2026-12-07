"""Лесной прыгун — платформер в духе Марио на pygame.

Перепрыгивай реки, прыгай на жуков сверху, собирай монеты и дойди до флага.

Управление:
    ← → или A D      бег
    Пробел / ↑ / W   прыжок (держи дольше — прыгнешь выше)
    E                пауза и меню (Продолжить / Рестарт / Выход)
    R                начать заново
    M                музыка вкл/выкл
    Esc              выход

Звуки (шаги, прыжок, всплеск в воде) и фоновая музыка синтезируются кодом,
файлы не нужны.

Запуск:
    pip install pygame
    python forest_jump.py
"""
import array
import math
import random
import sys

import pygame

# ---------- настройки ----------
W, H = 960, 540
FPS = 60
GROUND_Y = 430
LEVEL_LEN = 6200
FLAG_X = 5980

PW, PH = 28, 44          # размер игрока
RUN = 5.0                # максимальная скорость бега
ACCEL = 0.6
FRICTION = 0.8
GRAV = 0.55
JUMP_V = -12.8
MAX_FALL = 14
COYOTE = 7               # кадров «прощения» после схода с края
BUFFER = 7               # кадров запоминания нажатия прыжка

# реки: (x, ширина)
RIVERS = [(800, 120), (1350, 150), (1950, 180), (2550, 260),
          (3250, 170), (3850, 320), (4550, 190), (5150, 360)]
# брёвна над широкими реками: (x, высота над землёй)
LOGS = [(2635, 75), (3930, 70), (4060, 100), (5230, 70), (5350, 100)]
LOG_W, LOG_H = 90, 18
# жуки: (x, левая граница патруля, правая граница патруля)
BUGS = [(400, 250, 700), (1100, 960, 1300), (1700, 1560, 1900),
        (2350, 2200, 2500), (3000, 2850, 3200), (3600, 3480, 3800),
        (4350, 4230, 4500), (4950, 4800, 5100), (5750, 5600, 5850)]

# ---------- цвета ----------
SKY_TOP, SKY_BOT = (148, 203, 222), (238, 240, 198)
HILL = (118, 166, 152)
TREE_FAR, TREE_NEAR = (86, 144, 120), (38, 98, 72)
TRUNK = (84, 60, 42)
GRASS, GRASS_DARK = (96, 170, 62), (66, 128, 48)
DIRT, DIRT_DARK = (118, 82, 52), (92, 62, 40)
WATER, WATER_DEEP, WATER_LIGHT = (62, 140, 196), (30, 92, 152), (150, 206, 236)
BANK_FAR = (44, 86, 64)
LOG_C, LOG_RING = (146, 98, 54), (190, 140, 84)
SKIN, HAT, SHIRT, PANTS, SHOE = (246, 206, 164), (226, 98, 38), (244, 240, 228), (48, 78, 160), (60, 40, 32)
BUG_C, BUG_DARK = (160, 62, 70), (110, 36, 48)
COIN_C, COIN_DARK = (250, 208, 60), (214, 150, 24)
INK = (26, 40, 36)


def build_world():
    """Куски земли между реками и брёвна."""
    ground, x = [], 0
    for rx, rw in RIVERS:
        ground.append(pygame.Rect(x, GROUND_Y, rx - x, H - GROUND_Y + 300))
        x = rx + rw
    ground.append(pygame.Rect(x, GROUND_Y, LEVEL_LEN - x, H - GROUND_Y + 300))
    logs = [pygame.Rect(lx, GROUND_Y - lh, LOG_W, LOG_H) for lx, lh in LOGS]
    return ground, logs


def build_coins(ground, logs):
    coins = []
    for rx, rw in RIVERS:
        if any(rx <= l.centerx <= rx + rw for l in logs):
            continue
        n = 5 if rw >= 150 else 3
        for i in range(n):
            k = (i + 1) / (n + 1)
            coins.append([rx + rw * k, GROUND_Y - 60 - 80 * math.sin(math.pi * k), False])
    for l in logs:
        coins.append([l.centerx, l.top - 40, False])
    for g in ground:
        if g.left == 0:
            continue
        mid = g.left + g.width / 2
        for k in (-1, 0, 1):
            coins.append([mid + k * 40, GROUND_Y - 40, False])
    return coins


SOUND_RATE = 22050


def synth_sounds():
    """Делает звуки из математики: шаг, прыжок, всплеск. Без аудиофайлов.

    Если звуковое устройство недоступно, возвращает пустой словарь,
    и игра просто идёт без звука.
    """
    init = pygame.mixer.get_init()
    if not init:
        return {}
    freq, fmt, channels = init
    if fmt != -16:
        return {}
    rng = random.Random(3)

    def normalize(samples):
        peak = max(1e-9, max(abs(s) for s in samples))
        return [s / peak for s in samples]

    def noise(dur, cutoff, decay):
        """Шум, из которого убраны верха (cutoff меньше — глуше), затухающий по времени."""
        out, y = [], 0.0
        for i in range(int(freq * dur)):
            y += cutoff * (rng.uniform(-1, 1) - y)
            out.append(y * math.exp(-(i / freq) * decay))
        return normalize(out)

    def sweep(dur, f0, f1):
        """Тон, у которого высота плавно идёт от f0 к f1."""
        n = int(freq * dur)
        out, phase = [], 0.0
        for i in range(n):
            k = i / n
            phase += 2 * math.pi * (f0 + (f1 - f0) * k) / freq
            out.append(math.sin(phase) * (1 - k) ** 0.7)
        return out

    def build(samples, volume):
        data = array.array("h")
        for s in samples:
            v = int(max(-1.0, min(1.0, s)) * volume * 32767)
            for _ in range(channels):
                data.append(v)
        return pygame.mixer.Sound(buffer=data.tobytes())

    splash = noise(0.6, 0.35, 5.0)
    for i, s in enumerate(sweep(0.3, 220, 90)):   # «бульк» поверх шума
        splash[i] += s * 0.8
    return {
        "step": build(noise(0.07, 0.18, 40.0), 0.30),
        "jump": build(sweep(0.18, 320, 760), 0.30),
        "splash": build(normalize(splash), 0.50),
    }


MUSIC_VOLUME = 0.35      # громкость музыки (0..1), чтобы она не заглушала звуки игры


def render_music(rate):
    """Спокойная лесная мелодия, которую считает код: пэд, бас и «музыкальная шкатулка».

    Возвращает список сэмплов (-1..1) длиной ровно в целое число тактов.
    Хвосты нот переходят через конец в начало, поэтому цикл звучит без щелчка.
    """
    bpm = 84
    beat = 60.0 / bpm
    bar = 4 * beat
    # аккорды: C  Am  F  G  |  C  Em  F  G   (по такту на аккорд)
    prog = [(0, (0, 4, 7)), (9, (0, 3, 7)), (5, (0, 4, 7)), (7, (0, 4, 7)),
            (0, (0, 4, 7)), (4, (0, 3, 7)), (5, (0, 4, 7)), (7, (0, 4, 7))]
    # мелодия по тактам: (доля, ступень от тоники в полутонах, длина в долях)
    pent = [0, 2, 4, 7, 9]  # мажорная пентатоника: любая нота звучит мягко
    melody = [
        [(0, 12, 1.5), (1.5, 16, 0.5), (2, 19, 1.0), (3, 16, 1.0)],
        [(0, 21, 1.5), (1.5, 19, 0.5), (2, 16, 1.0), (3, 12, 1.0)],
        [(0, 17, 1.0), (1, 21, 1.0), (2, 24, 1.5), (3.5, 21, 0.5)],
        [(0, 19, 2.0), (2, 14, 1.0), (3, 16, 1.0)],
        [(0, 16, 1.0), (1, 19, 1.0), (2, 24, 1.5), (3.5, 19, 0.5)],
        [(0, 23, 1.5), (1.5, 19, 0.5), (2, 16, 1.0), (3, 19, 1.0)],
        [(0, 21, 1.0), (1, 17, 1.0), (2, 21, 1.0), (3, 24, 1.0)],
        [(0, 19, 1.5), (1.5, 16, 0.5), (2, 14, 1.0), (3, 12, 1.0)],
    ]
    base = 48 - 12   # C3 (MIDI 48) минус октава: опорная нота для баса
    total = int(rate * bar * len(prog))
    buf = [0.0] * total

    def hz(midi):
        return 440.0 * 2 ** ((midi - 69) / 12)

    def add(start, dur, midi, amp, kind):
        f = hz(midi)
        n = int(rate * dur)
        i0 = int(rate * start)
        for i in range(n):
            t = i / rate
            if kind == "pad":      # медленное нарастание и затухание
                env = min(1.0, t / 0.5) * min(1.0, (dur - t) / 0.6)
                v = math.sin(2 * math.pi * f * t) + 0.25 * math.sin(4 * math.pi * f * 1.003 * t)
            elif kind == "bass":
                env = min(1.0, t / 0.03) * math.exp(-t * 2.2)
                v = math.sin(2 * math.pi * f * t)
            else:                  # шкатулка: звонкая атака и долгий затухающий хвост
                env = min(1.0, t / 0.005) * math.exp(-t * 3.2)
                v = (math.sin(2 * math.pi * f * t)
                     + 0.35 * math.sin(4 * math.pi * f * t) * math.exp(-t * 4)
                     + 0.12 * math.sin(6 * math.pi * f * t) * math.exp(-t * 8))
            buf[(i0 + i) % total] += v * env * amp

    for b, (root, chord) in enumerate(prog):
        t0 = b * bar
        for k in chord:                                  # пэд: аккорд на весь такт
            add(t0, bar * 1.05, 60 + root + k, 0.07, "pad")
        add(t0, 2 * beat, base + 12 + root, 0.30, "bass")           # бас на 1 и 3 доли
        add(t0 + 2 * beat, 2 * beat, base + 12 + root + chord[2] - (12 if chord[2] > 6 else 0), 0.20, "bass")
        for off, step, length in melody[b]:              # мелодия
            add(t0 + off * beat, max(length, 1.5) * beat * 1.6, 60 + step, 0.16, "bell")
        for j in range(8):                               # тихие арпеджио-«искры» между нотами
            if j % 2 == 1:
                k = chord[(j // 2) % 3]
                add(t0 + j * beat / 2, beat, 72 + root + k, 0.035, "bell")

    # лёгкая мягкость: сглаживаем верха, затем нормируем
    out, y = [], 0.0
    for v in buf:
        y += 0.55 * (v - y)
        out.append(y)
    peak = max(1e-9, max(abs(v) for v in out))
    return [v / peak * 0.9 for v in out]


def synth_music():
    """Фоновая музыка как pygame.mixer.Sound. Без звукового устройства вернёт None."""
    init = pygame.mixer.get_init()
    if not init:
        return None
    freq, fmt, channels = init
    if fmt != -16:
        return None
    data = array.array("h")
    for s in render_music(freq):
        v = int(max(-1.0, min(1.0, s)) * 32767)
        for _ in range(channels):
            data.append(v)
    return pygame.mixer.Sound(buffer=data.tobytes())


class Player:
    def __init__(self, x):
        self.reset(x)

    def reset(self, x):
        self.x, self.y = float(x), float(GROUND_Y - PH)
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.ground_seg = None
        self.coyote = 0
        self.buffer = 0
        self.jumped = False     # Game по этому флагу включает звук прыжка
        self.facing = 1

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), PW, PH)

    def update(self, keys, jump_held, ground, logs):
        move = int(bool(keys[pygame.K_RIGHT] or keys[pygame.K_d])) - \
               int(bool(keys[pygame.K_LEFT] or keys[pygame.K_a]))

        # прыжок: «койот» и буфер нажатия делают управление мягче
        self.coyote = COYOTE if self.on_ground else max(0, self.coyote - 1)
        self.buffer = max(0, self.buffer - 1)
        if self.buffer and self.coyote:
            self.vy = JUMP_V
            self.jumped = True
            self.buffer = self.coyote = 0
            self.on_ground = False

        # бег
        if move:
            self.vx = max(-RUN, min(RUN, self.vx + move * ACCEL))
            self.facing = move
        else:
            self.vx *= FRICTION if self.on_ground else 0.95
            if abs(self.vx) < 0.1:
                self.vx = 0.0

        # по горизонтали сталкиваемся только с берегом
        self.x = max(0.0, min(LEVEL_LEN - PW, self.x + self.vx))
        r = self.rect
        for g in ground:
            if r.colliderect(g):
                self.x = g.left - PW if self.vx > 0 else g.right
                self.vx = 0.0
                r = self.rect

        # гравитация; если кнопку отпустили, прыжок обрывается раньше
        grav = GRAV * 2.2 if (self.vy < 0 and not jump_held) else GRAV
        self.vy = min(self.vy + grav, MAX_FALL)
        prev_bottom = self.y + PH
        self.y += self.vy
        r = self.rect
        for g in ground:
            if r.colliderect(g):
                self.y = g.top - PH if self.vy > 0 else g.bottom
                self.vy = 0.0
                r = self.rect
        if self.vy >= 0:  # брёвна — платформы, на них запрыгивают сверху
            for l in logs:
                if r.colliderect(l) and prev_bottom <= l.top + 2:
                    self.y = l.top - PH
                    self.vy = 0.0
                    r = self.rect

        # стоим ли мы на чём-то
        self.on_ground, self.ground_seg = False, None
        if self.vy >= 0:
            foot = pygame.Rect(int(self.x), int(self.y) + PH, PW, 3)
            for g in ground:
                if foot.colliderect(g):
                    self.on_ground, self.ground_seg = True, g
                    break
            if not self.on_ground:
                for l in logs:
                    if foot.colliderect(l) and self.y + PH <= l.top + 3:
                        self.on_ground = True
                        break


class Bug:
    w, h = 34, 26

    def __init__(self, x, lo, hi):
        self.x, self.lo, self.hi = float(x), lo, hi
        self.y = GROUND_Y - self.h
        self.dir = -1
        self.dead = 0

    @property
    def rect(self):
        return pygame.Rect(int(self.x), self.y, self.w, self.h)

    def update(self):
        if self.dead:
            self.dead += 1
            return
        self.x += self.dir * 1.3
        if self.x < self.lo or self.x + self.w > self.hi:
            self.dir *= -1


class Game:
    def __init__(self):
        pygame.mixer.pre_init(SOUND_RATE, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Лесной прыгун")
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        self.fonts = {}
        try:
            self.sounds = synth_sounds()
        except pygame.error:
            self.sounds = {}
        self.music_on = True
        self.music_ch = None
        try:
            pygame.mixer.set_reserved(1)           # канал 0 — только для музыки
            music = synth_music()
            if music:
                self.music_ch = pygame.mixer.Channel(0)
                self.music_ch.set_volume(MUSIC_VOLUME)
                self.music_ch.play(music, loops=-1)
        except pygame.error:
            self.music_ch = None
        self.ground, self.logs = build_world()
        self.sky = self.make_sky()
        self.far_trees = self.make_trees(0.35, 150, 220, 70, 120)
        self.near_trees = self.make_trees(0.65, 200, 320, 110, 190)
        self.water_front = {}
        for rx, rw in RIVERS:
            s = pygame.Surface((rw, H), pygame.SRCALPHA)
            s.fill((40, 120, 190, 150))
            self.water_front[rx] = s
        self.new_game()

    # ----- подготовка -----
    def make_sky(self):
        s = pygame.Surface((W, H))
        for y in range(H):
            k = y / H
            c = tuple(int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * k) for i in range(3))
            pygame.draw.line(s, c, (0, y), (W, y))
        return s

    def make_trees(self, factor, hmin, hmax, step_min, step_max):
        trees, x, seed = [], 0, 7
        span = LEVEL_LEN * factor + W + 200
        while x < span:
            seed = (seed * 1103515245 + 12345) % 2147483648
            h = hmin + seed % (hmax - hmin)
            seed = (seed * 1103515245 + 12345) % 2147483648
            x += step_min + seed % (step_max - step_min)
            trees.append((x, h))
        return trees

    def new_game(self):
        self.player = Player(80)
        self.coins = build_coins(self.ground, self.logs)
        self.bugs = [Bug(*b) for b in BUGS]
        self.lives = 3
        self.score = 0
        self.got = 0
        self.check_x = 80
        self.state = "play"
        self.t = 0
        self.play_frames = 0
        self.respawn_wait = 0
        self.particles = []
        self.cam = 0.0
        self.step_timer = 0
        self.menu_sel = 0

    def play(self, name):
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def sync_music(self):
        """Музыка: M — вкл/выкл, на паузе замирает, на экране конца игры тише."""
        ch = self.music_ch
        if ch is None:
            return
        if self.state == "paused" or not self.music_on:
            ch.pause()
            return
        ch.unpause()
        ch.set_volume(MUSIC_VOLUME * (0.5 if self.state in ("win", "lose") else 1.0))

    def quit(self):
        pygame.quit()
        sys.exit()

    # ----- логика -----
    def burst(self, x, y, colors, n=14, up=6.0):
        for i in range(n):
            a = -math.pi / 2 + (i / n - 0.5) * 2.4
            sp = up * (0.5 + (i * 37 % 10) / 10)
            self.particles.append([x, y, math.cos(a) * sp, math.sin(a) * sp, 40, colors[i % len(colors)]])

    def die(self, water):
        if self.respawn_wait:
            return
        self.lives -= 1
        p = self.player
        if water:
            self.play("splash")
            self.burst(p.x + PW / 2, GROUND_Y + 14, [WATER_LIGHT, WATER, (255, 255, 255)], 18, 8)
        else:
            self.burst(p.x + PW / 2, p.y + PH / 2, [HAT, COIN_C, (255, 255, 255)], 16, 6)
        self.respawn_wait = 70

    def update(self):
        if self.state == "paused":      # на паузе замирает всё: игрок, жуки, вода
            return
        self.t += 1
        for q in self.particles:
            q[0] += q[2]
            q[1] += q[3]
            q[3] += 0.35
            q[4] -= 1
        self.particles = [q for q in self.particles if q[4] > 0]
        for b in self.bugs:
            b.update()
        self.bugs = [b for b in self.bugs if b.dead < 30]
        if self.state != "play":
            return

        if self.respawn_wait:
            self.respawn_wait -= 1
            if self.respawn_wait == 0:
                if self.lives <= 0:
                    self.state = "lose"
                else:
                    self.player.reset(self.check_x)
            return

        keys = pygame.key.get_pressed()
        held = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]
        self.play_frames += 1
        p = self.player
        p.update(keys, held, self.ground, self.logs)

        # звуки: прыжок и шаги (шаг раз в 13 кадров, пока бежим по земле)
        if p.jumped:
            self.play("jump")
            p.jumped = False
        if p.on_ground and abs(p.vx) > 1.0:
            self.step_timer -= 1
            if self.step_timer <= 0:
                self.play("step")
                self.step_timer = 13
        else:
            self.step_timer = 0

        # контрольная точка — начало последнего берега, где стояли
        if p.ground_seg is not None:
            cp = 80 if p.ground_seg.left == 0 else p.ground_seg.left + 60
            self.check_x = max(self.check_x, cp)

        if p.y + PH > GROUND_Y + 36:
            self.die(water=True)
            return

        pr = p.rect
        for b in self.bugs:
            if b.dead or not pr.colliderect(b.rect):
                continue
            prev_bottom = p.y + PH - p.vy
            if p.vy > 0 and prev_bottom <= b.y + 12:
                b.dead = 1
                p.vy = -9.0
                self.score += 100
                self.burst(b.x + b.w / 2, b.y, [BUG_C, COIN_C], 8, 4)
            else:
                self.die(water=False)
                return

        for c in self.coins:
            if not c[2] and abs(pr.centerx - c[0]) < 20 and abs(pr.centery - c[1]) < 28:
                c[2] = True
                self.got += 1
                self.score += 10

        if pr.right >= FLAG_X:
            self.state = "win"
            self.score += max(0, 3000 - self.play_frames // 6) + self.lives * 200

    # ----- рисование -----
    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(None, size)
        return self.fonts[size]

    def text(self, s, size, color, pos, center=False):
        f = self.font(size)
        shadow = f.render(s, True, INK)
        img = f.render(s, True, color)
        r = img.get_rect()
        if center:
            r.center = pos
        else:
            r.topleft = pos
        self.screen.blit(shadow, (r.x + 2, r.y + 2))
        self.screen.blit(img, r)
        return r

    def draw_pine(self, x, base, h, color):
        s = self.screen
        pygame.draw.rect(s, TRUNK, (int(x - 4), int(base - h * 0.16), 8, int(h * 0.16)))
        for i in range(3):
            top = base - h * 0.9 + i * h * 0.24
            bw = h * 0.45 * (0.55 + 0.22 * i)
            pygame.draw.polygon(s, color, [(x, top), (x - bw / 2, top + h * 0.42), (x + bw / 2, top + h * 0.42)])

    def draw_background(self):
        s, cam = self.screen, self.cam
        s.blit(self.sky, (0, 0))
        # дальние холмы
        pts = [(0, H)]
        for x in range(0, W + 24, 24):
            wx = x + cam * 0.15
            pts.append((x, 300 + math.sin(wx * 0.004) * 42 + math.sin(wx * 0.011) * 18))
        pts.append((W, H))
        pygame.draw.polygon(s, HILL, pts)
        for trees, factor, color in ((self.far_trees, 0.35, TREE_FAR), (self.near_trees, 0.65, TREE_NEAR)):
            for tx, th in trees:
                sx = tx - cam * factor
                if -80 < sx < W + 80:
                    self.draw_pine(sx, GROUND_Y + 4, th, color)

    def draw_ground(self):
        s, cam = self.screen, self.cam
        for g in self.ground:
            sx = g.left - cam
            if sx + g.width < 0 or sx > W:
                continue
            pygame.draw.rect(s, DIRT, (sx, GROUND_Y, g.width, H - GROUND_Y))
            pygame.draw.rect(s, GRASS, (sx, GROUND_Y, g.width, 12))
            pygame.draw.rect(s, GRASS_DARK, (sx, GROUND_Y + 12, g.width, 5))
            lo = int(max(g.left, cam)) // 40 * 40
            hi = int(min(g.right, cam + W))
            for wx in range(lo, hi, 40):
                if wx < g.left or wx > g.right - 8:
                    continue
                x = wx - cam
                pygame.draw.polygon(s, GRASS_DARK, [(x, GROUND_Y), (x + 5, GROUND_Y - 7), (x + 10, GROUND_Y)])
                px = x + (wx * 13) % 30
                py = GROUND_Y + 28 + (wx * 7) % 70
                pygame.draw.ellipse(s, DIRT_DARK, (px, py, 14, 8))

    def draw_rivers_back(self):
        s, cam, t = self.screen, self.cam, self.t
        for rx, rw in RIVERS:
            sx = rx - cam
            if sx + rw < 0 or sx > W:
                continue
            top = GROUND_Y + 14
            pygame.draw.rect(s, BANK_FAR, (sx, GROUND_Y, rw, 14))
            pygame.draw.rect(s, WATER, (sx, top, rw, 70))
            pygame.draw.rect(s, WATER_DEEP, (sx, top + 70, rw, H))
            pts = [(sx + wx, top + math.sin(t * 0.06 + (rx + wx) * 0.05) * 2.5) for wx in range(0, rw + 1, 10)]
            pygame.draw.lines(s, WATER_LIGHT, False, pts, 3)
            for i in range(0, rw, 44):
                dx = (i + t * 0.7) % rw
                y = top + 22 + (i // 44 % 3) * 14
                pygame.draw.line(s, WATER_LIGHT, (sx + dx, y), (sx + min(rw, dx + 14), y), 2)

    def draw_rivers_front(self):
        for rx, rw in RIVERS:
            sx = rx - self.cam
            if sx + rw < 0 or sx > W:
                continue
            self.screen.blit(self.water_front[rx], (sx, GROUND_Y + 14), (0, 0, rw, H - GROUND_Y - 14))

    def draw_logs(self):
        for l in self.logs:
            x = l.x - self.cam
            if x + l.w < 0 or x > W:
                continue
            pygame.draw.rect(self.screen, LOG_C, (x, l.y, l.w, l.h), border_radius=9)
            pygame.draw.rect(self.screen, LOG_RING, (x + 2, l.y + 3, l.w - 4, 4), border_radius=2)
            pygame.draw.ellipse(self.screen, LOG_RING, (x - 2, l.y + 1, 14, l.h - 2))
            pygame.draw.ellipse(self.screen, TRUNK, (x + 2, l.y + 5, 6, l.h - 10), 1)

    def draw_flag(self):
        x = FLAG_X - self.cam
        if x < -60 or x > W + 60:
            return
        s = self.screen
        pygame.draw.rect(s, (230, 230, 220), (x - 3, GROUND_Y - 190, 6, 190))
        pygame.draw.circle(s, COIN_C, (int(x), GROUND_Y - 192), 7)
        wave = math.sin(self.t * 0.1) * 5
        pygame.draw.polygon(s, HAT, [(x + 3, GROUND_Y - 184), (x + 62, GROUND_Y - 166 + wave), (x + 3, GROUND_Y - 148)])

    def draw_coins(self):
        for cx, cy, taken in self.coins:
            if taken:
                continue
            x = cx - self.cam
            if x < -20 or x > W + 20:
                continue
            y = cy + math.sin(self.t * 0.08 + cx * 0.02) * 3
            w = max(3, abs(math.cos(self.t * 0.07 + cx * 0.01)) * 9)
            pygame.draw.ellipse(self.screen, COIN_DARK, (x - w - 1, y - 11, w * 2 + 2, 22))
            pygame.draw.ellipse(self.screen, COIN_C, (x - w, y - 10, w * 2, 20))

    def draw_bugs(self):
        s = self.screen
        for b in self.bugs:
            x, y = b.x - self.cam, b.y
            if x < -50 or x > W + 50:
                continue
            if b.dead:
                pygame.draw.ellipse(s, BUG_DARK, (x, y + b.h - 9, b.w, 9))
                continue
            step = 3 if (self.t // 8) % 2 else -3
            pygame.draw.rect(s, SHOE, (x + 5 + step, y + b.h - 6, 8, 6))
            pygame.draw.rect(s, SHOE, (x + b.w - 13 - step, y + b.h - 6, 8, 6))
            pygame.draw.ellipse(s, BUG_C, (x, y, b.w, b.h + 4))
            pygame.draw.ellipse(s, BUG_DARK, (x + 8, y + 2, 8, 9))
            pygame.draw.ellipse(s, BUG_DARK, (x + 20, y + 4, 7, 8))
            ex = x + (b.w - 14 if b.dir > 0 else 4)
            pygame.draw.circle(s, (255, 255, 255), (int(ex + 5), int(y + 14)), 5)
            pygame.draw.circle(s, INK, (int(ex + 5 + b.dir * 2), int(y + 14)), 2)

    def draw_player(self):
        p, s = self.player, self.screen
        x, y = int(p.x - self.cam), int(p.y)
        if p.on_ground and abs(p.vx) > 0.5:
            swing = int(math.sin(self.t * 0.4) * 6)
        else:
            swing = 0 if p.on_ground else 5
        pygame.draw.rect(s, SHOE, (x + 3 + swing, y + 37, 11, 7), border_radius=3)
        pygame.draw.rect(s, SHOE, (x + 14 - swing, y + 37, 11, 7), border_radius=3)
        pygame.draw.rect(s, PANTS, (x + 4 + swing // 2, y + 28, 9, 11))
        pygame.draw.rect(s, PANTS, (x + 15 - swing // 2, y + 28, 9, 11))
        pygame.draw.rect(s, SHIRT, (x + 3, y + 16, 22, 15), border_radius=4)
        pygame.draw.rect(s, PANTS, (x + 3, y + 25, 22, 8), border_radius=3)
        pygame.draw.circle(s, SKIN, (x + 14, y + 11), 10)
        pygame.draw.rect(s, HAT, (x + 3, y, 22, 8), border_radius=4)
        brim_x = x + 14 if p.facing > 0 else x - 2
        pygame.draw.rect(s, HAT, (brim_x, y + 6, 16, 4), border_radius=2)
        pygame.draw.circle(s, INK, (x + 14 + 4 * p.facing, y + 12), 2)

    def draw_heart(self, x, y, size):
        s = self.screen
        r = size // 2
        pygame.draw.circle(s, HAT, (x + r, y + r), r)
        pygame.draw.circle(s, HAT, (x + 3 * r, y + r), r)
        pygame.draw.polygon(s, HAT, [(x, y + r + 1), (x + 4 * r, y + r + 1), (x + 2 * r, y + 4 * r)])

    def draw_hud(self):
        s = self.screen
        for i in range(self.lives):
            self.draw_heart(18 + i * 34, 16, 12)
        pygame.draw.ellipse(s, COIN_DARK, (18, 52, 20, 24))
        pygame.draw.ellipse(s, COIN_C, (21, 54, 14, 20))
        self.text(f"{self.got} / {len(self.coins)}", 32, (255, 255, 255), (48, 55))
        secs = self.play_frames // FPS
        self.text(f"{secs // 60}:{secs % 60:02d}", 32, (255, 255, 255), (W - 80, 18))
        self.text(f"Очки {self.score}", 32, (255, 255, 255), (W - 190, 52))
        bx, bw = W // 2 - 110, 220
        pygame.draw.rect(s, INK, (bx, 20, bw, 8), border_radius=4)
        prog = max(0.0, min(1.0, self.player.x / FLAG_X))
        pygame.draw.rect(s, GRASS, (bx, 20, int(bw * prog), 8), border_radius=4)
        pygame.draw.circle(s, HAT, (bx + int(bw * prog), 24), 7)
        if self.t < 360:
            self.text("← → бег    Пробел — прыжок (держи — выше)    E — пауза", 30, (255, 255, 255), (W // 2, H - 40), True)
        else:
            self.text("E — пауза   M — музыка", 26, (255, 255, 255), (W - 240, 86))

    def draw_overlay(self, title, line):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((12, 32, 28, 175))
        self.screen.blit(veil, (0, 0))
        self.text(title, 76, COIN_C, (W // 2, H // 2 - 150), True)
        self.text(line, 34, (255, 255, 255), (W // 2, H // 2 - 95), True)
        self.draw_menu()

    # ----- меню -----
    def menu_items(self):
        """Кнопки меню: (подпись, действие). На паузе есть «Продолжить»."""
        items = [("Рестарт", self.new_game), ("Выход", self.quit)]
        if self.state == "paused":
            items.insert(0, ("Продолжить", self.resume))
        return items

    def resume(self):
        self.state = "play"

    def menu_rects(self):
        n = len(self.menu_items())
        bw, bh, gap = 300, 54, 16
        top = H // 2 - 50
        return [pygame.Rect(W // 2 - bw // 2, top + i * (bh + gap), bw, bh) for i in range(n)]

    def draw_menu(self):
        for i, ((label, _), r) in enumerate(zip(self.menu_items(), self.menu_rects())):
            chosen = i == self.menu_sel
            pygame.draw.rect(self.screen, COIN_C if chosen else (30, 74, 62), r, border_radius=12)
            pygame.draw.rect(self.screen, (255, 255, 255) if chosen else GRASS, r, 3, border_radius=12)
            img = self.font(38).render(label, True, INK if chosen else (255, 255, 255))
            self.screen.blit(img, img.get_rect(center=r.center))

    def menu_event(self, e):
        """Управление меню: стрелки/W/S и Enter, либо мышь."""
        items = self.menu_items()
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_DOWN, pygame.K_s):
                self.menu_sel = (self.menu_sel + 1) % len(items)
            elif e.key in (pygame.K_UP, pygame.K_w):
                self.menu_sel = (self.menu_sel - 1) % len(items)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                items[self.menu_sel][1]()
        elif e.type == pygame.MOUSEMOTION:
            for i, r in enumerate(self.menu_rects()):
                if r.collidepoint(e.pos):
                    self.menu_sel = i
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.menu_rects()):
                if r.collidepoint(e.pos):
                    self.menu_sel = i
                    items[i][1]()
                    break

    @staticmethod
    def is_key(e, key, scan_name):
        """Клавиша по символу или по физическому положению: работает и на русской раскладке."""
        return e.key == key or getattr(e, "scancode", None) == getattr(pygame, scan_name, -1)

    def draw(self):
        target = self.player.x + PW / 2 - W * 0.4
        target = max(0, min(LEVEL_LEN - W, target))
        self.cam += (target - self.cam) * 0.12
        self.draw_background()
        self.draw_rivers_back()
        self.draw_ground()
        self.draw_logs()
        self.draw_flag()
        self.draw_coins()
        self.draw_bugs()
        if not self.respawn_wait:
            self.draw_player()
        self.draw_rivers_front()
        for x, y, _, _, life, color in self.particles:
            pygame.draw.circle(self.screen, color, (int(x - self.cam), int(y)), max(2, life // 10))
        self.draw_hud()
        if self.state == "win":
            secs = self.play_frames // FPS
            self.draw_overlay("Ты у флага!", f"Монет: {self.got} из {len(self.coins)}   Время: {secs // 60}:{secs % 60:02d}   Очки: {self.score}")
        elif self.state == "lose":
            self.draw_overlay("Река победила", f"Монет: {self.got}   Очки: {self.score}")
        elif self.state == "paused":
            self.draw_overlay("Пауза", "E — продолжить")

    # ----- главный цикл -----
    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.quit()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        self.quit()
                    if self.is_key(e, pygame.K_r, "KSCAN_R"):
                        self.new_game()
                        continue
                    if self.is_key(e, pygame.K_m, "KSCAN_M"):
                        self.music_on = not self.music_on
                        continue
                    if self.is_key(e, pygame.K_e, "KSCAN_E"):
                        if self.state == "play":          # E: пауза / продолжить
                            self.state = "paused"
                            self.menu_sel = 0
                        elif self.state == "paused":
                            self.state = "play"
                        continue
                    if self.state == "play" and e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                        self.player.buffer = BUFFER
                if self.state != "play":                   # пауза, победа, поражение: работает меню
                    self.menu_event(e)
            self.update()
            self.sync_music()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()