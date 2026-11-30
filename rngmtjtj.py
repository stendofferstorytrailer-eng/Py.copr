import pygame
import sys

pygame.init()

# Константы
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

BG_COLOR = (30, 30, 40)
BROWN = (140, 90, 50)
BLACK = (15, 15, 15)
CYAN = (0, 200, 255)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Стол и телевизор")
clock = pygame.time.Clock()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill(BG_COLOR)

    pygame.draw.rect(screen, BROWN, (150, 400, 500, 30))
    pygame.draw.rect(screen, BROWN, (180, 430, 25, 140))
    pygame.draw.rect(screen, BROWN, (595, 430, 25, 140))
    pygame.draw.rect(screen, BLACK, (250, 200, 300, 175))
    pygame.draw.rect(screen, CYAN, (262, 212, 276, 140))
    pygame.draw.rect(screen, BLACK, (385, 375, 30, 25))

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()