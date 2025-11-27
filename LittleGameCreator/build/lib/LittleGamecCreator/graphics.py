import pygame

def create_window(width=640, height=480, title="Moje hra"):
    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption(title)
    return screen