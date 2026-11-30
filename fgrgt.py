import pygame
import sys

pygame.init()

TILE_SIZE = 40
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Lesson 4: Tilemap, Hazards & Swamp Zone")
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 22, bold=True)

COLOR_BG = (18, 22, 28)
COLOR_WALL = (65, 75, 90)
COLOR_WALL_BORDER = (45, 52, 65)
COLOR_PLAYER_NORMAL = (50, 180, 255)
COLOR_PLAYER_SWAMP = (105, 105, 55)
COLOR_GOAL = (46, 204, 113)
COLOR_HAZARD = (231, 76, 60)
COLOR_SWAMP = (35, 50, 40)
COLOR_TEXT = (240, 246, 250)

LEVEL_MAP = [
    "WWWWWWWWWWWWWWWWWWWW",
    "W P     W          W",
    "W  WWWWWW   W WWWW W",
    "W       W   W    W W",
    "WWWW W  W   W WWWW W",
    "W    W      W    W W",
    "W WWWWWWWWWWWWWW W W",
    "W W    L  L    W W W",
    "W W WWWWWWWW W W W W",
    "W W        W W W W W",
    "W W W WW W W W W W W",
    "W W W    W       W W",
    "WWWWWWWWWW WWWW  W W",
    "W G              W W",
    "WWWWWWWWWWWWWWWWWWWW",
]

walls = []
hazards = []
player_rect = None
goal_rect = None
PLAYER_SIZE = 28

start_x = 0
start_y = 0

for row_idx, row in enumerate(LEVEL_MAP):
    for col_idx, cell in enumerate(row):
        x = col_idx * TILE_SIZE
        y = row_idx * TILE_SIZE
        if cell == "W":
            walls.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
        elif cell == "L":
            hazards.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
        elif cell == "P":
            offset = (TILE_SIZE - PLAYER_SIZE) // 2
            start_x = x + offset
            start_y = y + offset
            player_rect = pygame.Rect(start_x, start_y, PLAYER_SIZE, PLAYER_SIZE)
        elif cell == "G":
            goal_rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)

swamp_rect = pygame.Rect(450, 150, 250, 180)

is_level_completed = False
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r and is_level_completed:
                player_rect.topleft = (start_x, start_y)
                is_level_completed = False

    if not is_level_completed:
        if player_rect.colliderect(swamp_rect):
            current_speed = 2
            current_player_color = COLOR_PLAYER_SWAMP
        else:
            current_speed = 6
            current_player_color = COLOR_PLAYER_NORMAL

        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= current_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += current_speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= current_speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += current_speed

        player_rect.x += dx
        for wall in walls:
            if player_rect.colliderect(wall):
                if dx > 0:
                    player_rect.right = wall.left
                elif dx < 0:
                    player_rect.left = wall.right

        player_rect.y += dy
        for wall in walls:
            if player_rect.colliderect(wall):
                if dy > 0:
                    player_rect.bottom = wall.top
                elif dy < 0:
                    player_rect.top = wall.bottom

        for hazard in hazards:
            if player_rect.colliderect(hazard):
                player_rect.topleft = (start_x, start_y)

        if goal_rect and player_rect.colliderect(goal_rect):
            is_level_completed = True

    screen.fill(COLOR_BG)

    pygame.draw.rect(screen, COLOR_SWAMP, swamp_rect)
    pygame.draw.rect(screen, (45, 65, 50), swamp_rect, width=2)

    for wall in walls:
        pygame.draw.rect(screen, COLOR_WALL, wall)
        pygame.draw.rect(screen, COLOR_WALL_BORDER, wall, width=1)

    for hazard in hazards:
        pygame.draw.rect(screen, COLOR_HAZARD, hazard)
        pygame.draw.line(screen, COLOR_TEXT, (hazard.left, hazard.bottom), (hazard.left + 20, hazard.top), 2)
        pygame.draw.line(screen, COLOR_TEXT, (hazard.left + 20, hazard.top), (hazard.right, hazard.bottom), 2)

    if goal_rect:
        pygame.draw.rect(screen, COLOR_GOAL, goal_rect, border_radius=4)

    pygame.draw.rect(screen, current_player_color, player_rect, border_radius=6)

    if is_level_completed:
        win_surf = font.render("УРОВЕНЬ ПРОЙДЕН! Нажмите R для рестарта", True, COLOR_TEXT)
        banner_rect = win_surf.get_rect(center=(SCREEN_WIDTH // 2, 30))
        pygame.draw.rect(screen, (20, 30, 40), banner_rect.inflate(20, 10), border_radius=6)
        screen.blit(win_surf, banner_rect)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()