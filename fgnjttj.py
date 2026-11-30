import pygame
import sys

pygame.init()

TILE_SIZE = 40
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

TIME_LIMIT = 75        # секунд на прохождение
MAX_LIVES = 3
PLAYER_SPEED = 4
SWAMP_SPEED = 2
DASH_SPEED = 10
DASH_FRAMES = 8
DASH_COOLDOWN = 90     # кадров (1.5 секунды)
ENEMY_SPEED = 2

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Кристальный курьер: собери всё и убеги")
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 22, bold=True)
big_font = pygame.font.SysFont("consolas", 48, bold=True)

COLOR_BG = (18, 22, 28)
COLOR_WALL = (65, 75, 90)
COLOR_WALL_BORDER = (45, 52, 65)
COLOR_PLAYER_NORMAL = (50, 180, 255)
COLOR_PLAYER_SWAMP = (105, 105, 55)
COLOR_PLAYER_DASH = (255, 220, 100)
COLOR_GOAL = (46, 204, 113)
COLOR_GOAL_LOCKED = (90, 100, 110)
COLOR_HAZARD = (231, 76, 60)
COLOR_SWAMP = (35, 50, 40)
COLOR_CRYSTAL = (120, 220, 255)
COLOR_ENEMY = (200, 60, 200)
COLOR_TEXT = (240, 246, 250)

# W - стена, P - старт, C - кристалл, X - выход, H - шипы,
# S - болото (замедляет), E - патрульный враг
LEVEL_MAP = [
    "WWWWWWWWWWWWWWWWWWWW",
    "WP    W         C  W",
    "W WWW W WWWWWW WWW W",
    "W W C W   SSS    W W",
    "W W WWW W WWWWWW W W",
    "W    E      HH     W",
    "W WWWWWW  WWWWWW W W",
    "W        C         W",
    "W SSSSSS  WWW  WWW W",
    "W  C     W    E    W",
    "W WWWWWW W WWWWWWW W",
    "W      H           W",
    "W WWWW  WWW  WWW   W",
    "W    C       HH  X W",
    "WWWWWWWWWWWWWWWWWWWW",
]

# ---------- состояние игры ----------
walls, hazards, swamps, crystals, enemies = [], [], [], [], []
exit_rect = None
start_pos = (0, 0)
player = pygame.Rect(0, 0, 28, 28)
total_crystals = 0
collected = 0
lives = MAX_LIVES
time_left = TIME_LIMIT
invuln = 0
dash_time = 0
dash_cd = 0
state = "play"   # play / win / lose


def load_level():
    global walls, hazards, swamps, crystals, enemies, exit_rect, start_pos
    walls, hazards, swamps, crystals, enemies = [], [], [], [], []
    for row, line in enumerate(LEVEL_MAP):
        for col, ch in enumerate(line):
            rect = pygame.Rect(col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            if ch == "W":
                walls.append(rect)
            elif ch == "H":
                hazards.append(rect)
            elif ch == "S":
                swamps.append(rect)
            elif ch == "C":
                crystals.append(rect.inflate(-16, -16))
            elif ch == "X":
                exit_rect = rect
            elif ch == "P":
                start_pos = rect.center
            elif ch == "E":
                enemies.append({"rect": rect.inflate(-12, -12), "dir": 1})


def reset():
    global total_crystals, collected, lives, time_left
    global invuln, dash_time, dash_cd, state
    load_level()
    player.center = start_pos
    total_crystals = len(crystals)
    collected = 0
    lives = MAX_LIVES
    time_left = TIME_LIMIT
    invuln = 0
    dash_time = 0
    dash_cd = 0
    state = "play"


def move_rect(rect, dx, dy):
    """Движение по осям отдельно, чтобы можно было скользить вдоль стен."""
    rect.x += dx
    for w in walls:
        if rect.colliderect(w):
            if dx > 0:
                rect.right = w.left
            elif dx < 0:
                rect.left = w.right
    rect.y += dy
    for w in walls:
        if rect.colliderect(w):
            if dy > 0:
                rect.bottom = w.top
            elif dy < 0:
                rect.top = w.bottom


def hurt():
    global lives, invuln, state
    lives -= 1
    invuln = 90
    player.center = start_pos
    if lives <= 0:
        state = "lose"


def update():
    global collected, time_left, invuln, dash_time, dash_cd, state

    keys = pygame.key.get_pressed()
    dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
    dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])

    in_swamp = any(s.collidepoint(player.center) for s in swamps)

    # рывок: быстро + неуязвимость
    if keys[pygame.K_SPACE] and dash_cd == 0 and (dx or dy):
        dash_time = DASH_FRAMES
        dash_cd = DASH_COOLDOWN

    if dash_time > 0:
        speed = DASH_SPEED
    elif in_swamp:
        speed = SWAMP_SPEED
    else:
        speed = PLAYER_SPEED

    move_rect(player, dx * speed, dy * speed)

    dash_time = max(0, dash_time - 1)
    dash_cd = max(0, dash_cd - 1)
    invuln = max(0, invuln - 1)
    safe = invuln > 0 or dash_time > 0

    # враги патрулируют туда-сюда
    for e in enemies:
        r = e["rect"]
        r.x += e["dir"] * ENEMY_SPEED
        if any(r.colliderect(w) for w in walls):
            r.x -= e["dir"] * ENEMY_SPEED
            e["dir"] *= -1
        if not safe and player.colliderect(r):
            hurt()
            safe = True

    # шипы
    if not safe:
        hit_box = player.inflate(-10, -10)
        if any(hit_box.colliderect(h) for h in hazards):
            hurt()

    # кристаллы
    for c in crystals[:]:
        if player.colliderect(c):
            crystals.remove(c)
            collected += 1

    # выход
    if collected == total_crystals and player.colliderect(exit_rect):
        state = "win"

    # таймер
    time_left -= 1 / FPS
    if time_left <= 0:
        time_left = 0
        state = "lose"


def draw_text(text, f, color, center=None, topleft=None):
    img = f.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    if topleft:
        rect.topleft = topleft
    screen.blit(img, rect)


def draw():
    screen.fill(COLOR_BG)

    for s in swamps:
        pygame.draw.rect(screen, COLOR_SWAMP, s)
    for w in walls:
        pygame.draw.rect(screen, COLOR_WALL, w)
        pygame.draw.rect(screen, COLOR_WALL_BORDER, w, 2)

    for h in hazards:
        for i in range(2):
            x = h.x + i * 20
            pygame.draw.polygon(screen, COLOR_HAZARD,
                                [(x + 2, h.bottom - 4), (x + 10, h.top + 8), (x + 18, h.bottom - 4)])

    exit_open = collected == total_crystals
    pygame.draw.rect(screen, COLOR_GOAL if exit_open else COLOR_GOAL_LOCKED,
                     exit_rect.inflate(-6, -6), border_radius=6)

    for c in crystals:
        cx, cy = c.center
        pygame.draw.polygon(screen, COLOR_CRYSTAL,
                            [(cx, cy - 11), (cx + 9, cy), (cx, cy + 11), (cx - 9, cy)])

    for e in enemies:
        pygame.draw.ellipse(screen, COLOR_ENEMY, e["rect"])

    in_swamp = any(s.collidepoint(player.center) for s in swamps)
    if dash_time > 0:
        color = COLOR_PLAYER_DASH
    elif in_swamp:
        color = COLOR_PLAYER_SWAMP
    else:
        color = COLOR_PLAYER_NORMAL
    if not (invuln > 0 and (invuln // 6) % 2 == 0):   # мигание после урона
        pygame.draw.rect(screen, color, player, border_radius=5)

    # HUD в верхней стене
    dash_txt = "готов" if dash_cd == 0 else f"{dash_cd // FPS + 1}с"
    draw_text(f"Кристаллы {collected}/{total_crystals}   Жизни {'♥' * lives}   "
              f"Время {int(time_left) + 1}   Рывок {dash_txt}",
              font, COLOR_TEXT, topleft=(10, 8))

    if state != "play":
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))
        msg = "ПОБЕДА!" if state == "win" else "ПОРАЖЕНИЕ"
        draw_text(msg, big_font, COLOR_GOAL if state == "win" else COLOR_HAZARD,
                  center=(SCREEN_WIDTH // 2, 270))
        draw_text("R - играть снова, Esc - выход", font, COLOR_TEXT,
                  center=(SCREEN_WIDTH // 2, 330))


reset()

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if event.key == pygame.K_r:
                reset()

    if state == "play":
        update()
    draw()
    pygame.display.flip()
    clock.tick(FPS)
