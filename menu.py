import os
import sys
import pygame
from pygame import (
    K_DOWN,
    K_RETURN,
    K_UP,
    KEYDOWN,
    QUIT,
    Rect,
    display,
    draw,
    event,
    font,
    init,
    mixer,
    time,
)

from settings import Settings, settings_loop

PURPLE = (142, 36, 108)
ORANGE = (225, 108, 68)
BLUE = (85, 118, 201)
WHITE = (255, 255, 255)

BUTTONS = ["ПОЧАТИ", "НАЛАШТУВАННЯ", "ВИХІД"]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Button:
    def __init__(self, text, font_obj, width, height, pos, round_top=False, round_bottom=False):
        self.text = text
        self.font = font_obj
        self.width = width
        self.height = height
        self.pos = pos
        self.round_top = round_top
        self.round_bottom = round_bottom
        self.rect = Rect(pos[0], pos[1], width, height)

    def draw(self, screen, selected=False):
        if self.text == "ПОЧАТИ":
            color = ORANGE if selected else PURPLE
        elif self.text == "НАЛАШТУВАННЯ":
            color = ORANGE if selected else BLUE
        else:
            color = ORANGE if selected else BLUE

        border_radius = 20
        top_left = border_radius if self.round_top else 0
        top_right = border_radius if self.round_top else 0
        bottom_left = border_radius if self.round_bottom else 0
        bottom_right = border_radius if self.round_bottom else 0

        draw.rect(
            screen,
            color,
            self.rect,
            border_top_left_radius=top_left,
            border_top_right_radius=top_right,
            border_bottom_left_radius=bottom_left,
            border_bottom_right_radius=bottom_right,
        )

        text_surf = self.font.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)


def _init_mixer():
    try:
        if not mixer.get_init():
            mixer.init()
    except pygame.error:
        return None
    choice_path = os.path.join(BASE_DIR, "sounds", "Menu Choice.mp3")
    try:
        return mixer.Sound(choice_path)
    except (pygame.error, FileNotFoundError):
        return None


def play_menu_music(settings):
    if not mixer.get_init():
        return
    music_path = os.path.join(BASE_DIR, "sounds", "menu.mp3")
    try:
        if settings.music_enabled:
            mixer.music.set_volume(max(0.0, min(1.0, float(settings.volume))))
            mixer.music.load(music_path)
            mixer.music.play(-1)
        else:
            mixer.music.stop()
    except (pygame.error, FileNotFoundError):
        pass


def stop_music():
    if mixer.get_init():
        try:
            mixer.music.stop()
        except pygame.error:
            pass


def menu_loop(screen_width, screen_height, screen, settings):
    init()
    display.set_caption("Меню")
    clock_obj = time.Clock()
    choice_sound = _init_mixer()
    play_menu_music(settings)

    font_obj = font.Font(None, 40)
    button_width = 400
    button_height = 70
    gap = 10
    total_height = len(BUTTONS) * button_height + (len(BUTTONS) - 1) * gap
    start_y = (screen_height - total_height) // 2

    buttons = []
    for i, text in enumerate(BUTTONS):
        x = (screen_width - button_width) // 2
        y = start_y + i * (button_height + gap)
        round_top = i == 0
        round_bottom = i == len(BUTTONS) - 1
        buttons.append(Button(text, font_obj, button_width, button_height, (x, y), round_top, round_bottom))

    selected_index = 0

    while True:
        screen.fill((30, 30, 30))

        for e in event.get():
            if e.type == QUIT:
                stop_music()
                pygame.quit()
                sys.exit()

            if e.type == KEYDOWN:
                if e.key == K_DOWN:
                    selected_index = (selected_index + 1) % len(buttons)
                    if choice_sound:
                        choice_sound.play()
                elif e.key == K_UP:
                    selected_index = (selected_index - 1) % len(buttons)
                    if choice_sound:
                        choice_sound.play()
                elif e.key == K_RETURN:
                    selected_text = buttons[selected_index].text
                    if selected_text == "ПОЧАТИ":
                        stop_music()
                        return
                    if selected_text == "ВИХІД":
                        stop_music()
                        pygame.quit()
                        sys.exit()
                    if selected_text == "НАЛАШТУВАННЯ":
                        settings_loop(screen, screen_width, screen_height, settings)
                        display.set_caption("Меню")
                        play_menu_music(settings)

        for i, button in enumerate(buttons):
            button.draw(screen, selected=(i == selected_index))

        display.flip()
        clock_obj.tick(60)


def start_menu(width, height, screen):
    settings = Settings()
    menu_loop(width, height, screen, settings)
    return settings
