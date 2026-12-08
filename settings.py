import sys
import pygame


class Settings:
    def __init__(self, music_enabled=True, volume=0.5):
        self.music_enabled = music_enabled
        self.volume = volume


def settings_loop(screen, width, height, settings):
    pygame.display.set_caption("Налаштування")
    font_title = pygame.font.Font(None, 54)
    font_item = pygame.font.Font(None, 36)
    clock = pygame.time.Clock()

    while True:
        screen.fill((25, 25, 35))
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    return
                if e.key == pygame.K_m:
                    settings.music_enabled = not settings.music_enabled
                    if pygame.mixer.get_init():
                        if settings.music_enabled:
                            pygame.mixer.music.set_volume(settings.volume)
                            pygame.mixer.music.unpause()
                        else:
                            pygame.mixer.music.pause()
                elif e.key == pygame.K_LEFT:
                    settings.volume = max(0.0, round(settings.volume - 0.1, 2))
                    if pygame.mixer.get_init():
                        pygame.mixer.music.set_volume(settings.volume)
                elif e.key == pygame.K_RIGHT:
                    settings.volume = min(1.0, round(settings.volume + 0.1, 2))
                    if pygame.mixer.get_init():
                        pygame.mixer.music.set_volume(settings.volume)

        title = font_title.render("НАЛАШТУВАННЯ", True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(width // 2, 140)))

        music_txt = font_item.render(
            f"[M] Музика: {'УВІМК' if settings.music_enabled else 'ВИМК'}",
            True,
            (255, 215, 0),
        )
        screen.blit(music_txt, music_txt.get_rect(center=(width // 2, 250)))

        vol_txt = font_item.render(
            f"[<- / ->] Гучність: {int(settings.volume * 100)}%",
            True,
            (255, 255, 255),
        )
        screen.blit(vol_txt, vol_txt.get_rect(center=(width // 2, 310)))

        hint_txt = font_item.render("ESC або ENTER — назад у меню", True, (180, 180, 180))
        screen.blit(hint_txt, hint_txt.get_rect(center=(width // 2, 430)))

        pygame.display.flip()
        clock.tick(60)
