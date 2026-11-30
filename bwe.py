import math
import sys

import pygame

W, H = 960, 540
FPS = 60
GROUND_Y = 430
LEVEL_LEN = 6200
FLAG_X = 5980

PW, PH = 28, 44         
RUN = 5.0                
ACCEL = 0.6
FRICTION = 0.8
GRAV = 0.55
JUMP_V = -12.8
MAX_FALL = 14
COYOTE = 7             
BUFFER = 7               

RIVERS = [(800, 120), (1350, 150), (1950, 180), (2550, 260),
          (3250, 170), (3850, 320), (4550, 190), (5150, 360)]
LOGS = [(2635, 75), (3930, 70), (4060, 100), (5230, 70), (5350, 100)]
LOG_W, LOG_H = 90, 18
BUGS = [(400, 250, 700), (1100, 960, 1300), (1700, 1560, 1900),
        (2350, 2200, 2500), (3000, 2850, 3200), (3600, 3480, 3800),
        (4350, 4230, 4500), (4950, 4800, 5100), (5750, 5600, 5850)]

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

        self.x = max(0.0, min(LEVEL_LEN - PW, self.x + self.vx))
        r = self.rect
        for g in ground:
            if r.colliderect(g):
                self.x = g.left - PW if self.vx > 0 else g.right
                self.vx = 0.0
                r = self.rect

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
        pygame.init()
        pygame.display.set_caption("Лесной прыгун")
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        self.fonts = {}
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
            self.burst(p.x + PW / 2, GROUND_Y + 14, [WATER_LIGHT, WATER, (255, 255, 255)], 18, 8)
        else:
            self.burst(p.x + PW / 2, p.y + PH / 2, [HAT, COIN_C, (255, 255, 255)], 16, 6)
        self.respawn_wait = 70

    def update(self):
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
            self.text("← → бег    Пробел — прыжок (держи — выше)", 30, (255, 255, 255), (W // 2, H - 40), True)

    def draw_overlay(self, title, line):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((12, 32, 28, 175))
        self.screen.blit(veil, (0, 0))
        self.text(title, 76, COIN_C, (W // 2, H // 2 - 50), True)
        self.text(line, 34, (255, 255, 255), (W // 2, H // 2 + 10), True)
        self.text("R — сыграть ещё раз", 32, (255, 255, 255), (W // 2, H // 2 + 60), True)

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

    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                    if e.key == pygame.K_r:
                        self.new_game()
                    if e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                        self.player.buffer = BUFFER
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()