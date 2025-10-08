# locationSimulator.py
import pygame
import sys
import time

def start_simulator(shared):
    pygame.init()

    WIDTH, HEIGHT = 600, 700
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Simple Grid Movement")

    BLACK, WHITE = (0, 0, 0), (255, 255, 255)
    clock = pygame.time.Clock()
    obj_size = 12
    obj_x, obj_y = WIDTH // 2, HEIGHT - 100
    move_px = 10
    lane_width = 10
    gap_between_lanes = 30
    intersection_gap = 40
    center_x = WIDTH // 2
    center_y = HEIGHT // 2

    def draw_grid():
        pygame.draw.rect(screen, WHITE,
                         (center_x - gap_between_lanes - lane_width - 150,
                          center_y - intersection_gap // 2 - lane_width,
                          150, lane_width))
        pygame.draw.rect(screen, WHITE,
                         (center_x + gap_between_lanes,
                          center_y - intersection_gap // 2 - lane_width,
                          150, lane_width))
        pygame.draw.rect(screen, WHITE,
                         (center_x - gap_between_lanes - lane_width - 150,
                          center_y + intersection_gap // 2,
                          150, lane_width))
        pygame.draw.rect(screen, WHITE,
                         (center_x + gap_between_lanes,
                          center_y + intersection_gap // 2,
                          150, lane_width))

        pygame.draw.rect(screen, WHITE,
                         (center_x - gap_between_lanes - lane_width,
                          center_y - intersection_gap // 2 - 150,
                          lane_width, 150))
        pygame.draw.rect(screen, WHITE,
                         (center_x + gap_between_lanes,
                          center_y - intersection_gap // 2 - 150,
                          lane_width, 150))
        pygame.draw.rect(screen, WHITE,
                         (center_x - gap_between_lanes - lane_width,
                          center_y + intersection_gap // 2,
                          lane_width, 150))
        pygame.draw.rect(screen, WHITE,
                         (center_x + gap_between_lanes,
                          center_y + intersection_gap // 2,
                          lane_width, 150))

    def draw_diamond(x, y):
        points = [
            (x, y - obj_size),
            (x + obj_size, y),
            (x, y + obj_size),
            (x - obj_size, y)
        ]
        pygame.draw.polygon(screen, WHITE, points, 2)

    # Initialize the last key state
    shared["last_key"] = None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        keys = pygame.key.get_pressed()
        key_pressed = None

        if keys[pygame.K_LEFT]:
            obj_x -= move_px
            key_pressed = "LEFT"
        elif keys[pygame.K_RIGHT]:
            obj_x += move_px
            key_pressed = "RIGHT"
        elif keys[pygame.K_UP]:
            obj_y -= move_px
            key_pressed = "UP"
        elif keys[pygame.K_DOWN]:
            obj_y += move_px
            key_pressed = "DOWN"

        # Update shared state if a new key was pressed
        if key_pressed:
            shared["last_key"] = key_pressed

        screen.fill(BLACK)
        draw_grid()
        draw_diamond(obj_x, obj_y)
        pygame.display.flip()
        clock.tick(30)
