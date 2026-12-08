import json
import os
import socket
import sys
import threading
from pygame import (
    K_RETURN,
    K_s,
    K_w,
    KEYDOWN,
    QUIT,
    display,
    event,
    font,
    image,
    init,
    key,
    mixer,
    time,
    transform,
)

from menu import start_menu

WIDTH, HEIGHT = 800, 600
init()
screen = display.set_mode((WIDTH, HEIGHT))
clock = time.Clock()
display.set_caption("Пінг-Понг")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_img(filename, size, flip_x=False):
    path = os.path.join(BASE_DIR, "Images", filename)
    surf = image.load(path).convert()
    surf = transform.scale(surf, size)
    if flip_x:
        surf = transform.flip(surf, True, False)
    return surf


def load_sound(filename):
    try:
        if not mixer.get_init():
            mixer.init()
    except Exception:
        return None
    path = os.path.join(BASE_DIR, "sounds", filename)
    try:
        return mixer.Sound(path)
    except Exception:
        return None


font_win = font.Font(None, 72)
font_main = font.Font(None, 36)

BG_IMG = load_img("Board.jpg", (WIDTH, HEIGHT))
PLAYER1_IMG = load_img("Player1.jpg", (20, 100))
PLAYER2_IMG = load_img("Player2.jpg", (20, 100))
BALL_IMG = load_img("Ball.jpg", (20, 20))
SCORE_BAR_LEFT = load_img("ScoreBar.jpg", (350, 60))
SCORE_BAR_RIGHT = load_img("ScoreBar.jpg", (350, 60), flip_x=True)
ball_motion_img = load_img("BallMotion.jpg", (50, 35))

WALL_HIT_SOUND = load_sound("wall_hit.wav")
PLATFORM_HIT_SOUND = load_sound("platform_hit.wav")

buffer = ""
game_state = {}
running = True
you_winner = None
lock = threading.Lock()


def connect_to_server():
    while running:
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect(("localhost", 8080))
            id_buf = ""
            while "\n" not in id_buf:
                chunk = client.recv(32).decode(errors="ignore")
                if not chunk:
                    raise ConnectionError("Сервер закрив з'єднання")
                id_buf += chunk
            my_id_str, _ = id_buf.split("\n", 1)
            return int(my_id_str.strip()), client
        except OSError:
            time.delay(300)
    return 0, None


def receive(client):
    global buffer, game_state, running
    while running:
        try:
            data = client.recv(1024)
            if not data:
                with lock:
                    game_state["winner"] = -1
                break
            with lock:
                buffer += data.decode(errors="ignore")
                while "\n" in buffer:
                    packet, buffer = buffer.split("\n", 1)
                    if packet.strip():
                        game_state = json.loads(packet)
        except OSError:
            with lock:
                game_state["winner"] = -1
            break


def send_command(client, cmd):
    if not client:
        return
    try:
        client.sendall((cmd + "\n").encode())
    except OSError:
        pass


def main():
    global running, you_winner, buffer, game_state

    start_menu(WIDTH, HEIGHT, screen)
    display.set_caption("Пінг-Понг")

    my_id, client = connect_to_server()
    if not running or client is None:
        return

    threading.Thread(target=receive, args=(client,), daemon=True).start()

    while running:
        for e in event.get():
            if e.type == QUIT:
                running = False
            elif e.type == KEYDOWN and e.key == K_RETURN:
                with lock:
                    is_over = game_state.get("winner") is not None
                if is_over:
                    try:
                        client.close()
                    except OSError:
                        pass
                    with lock:
                        buffer = ""
                        game_state = {}
                        you_winner = None
                    my_id, client = connect_to_server()
                    if client and running:
                        threading.Thread(target=receive, args=(client,), daemon=True).start()

        with lock:
            state = dict(game_state)
            paddles = dict(state["paddles"]) if "paddles" in state else None
            ball = dict(state["ball"]) if "ball" in state else None
            scores = list(state["scores"]) if "scores" in state else None

        countdown = state.get("countdown", 0)
        winner = state.get("winner")

        if not state:
            screen.blit(BG_IMG, (0, 0))
            waiting_text = font_main.render("Очікування гравців...", True, (255, 255, 255))
            screen.blit(waiting_text, waiting_text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        elif countdown and countdown > 0:
            screen.fill((0, 0, 0))
            countdown_text = font_win.render(str(countdown), True, (255, 255, 255))
            screen.blit(countdown_text, countdown_text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        elif winner is not None:
            screen.fill((20, 20, 20))
            if you_winner is None:
                you_winner = winner == my_id

            msg = "Ти переміг!" if you_winner else "Пощастить наступним разом!"
            win_text = font_win.render(msg, True, (255, 215, 0))
            screen.blit(win_text, win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))

            restart_text = font_main.render("ENTER - рестарт", True, (255, 215, 0))
            screen.blit(restart_text, restart_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 70)))

        elif paddles and ball and scores:
            screen.blit(BG_IMG, (0, 0))
            screen.blit(SCORE_BAR_LEFT, (0, 0))
            screen.blit(SCORE_BAR_RIGHT, (WIDTH - 350, 0))

            p0_y = paddles.get("0", paddles.get(0, 250))
            p1_y = paddles.get("1", paddles.get(1, 250))
            screen.blit(PLAYER1_IMG, (20, int(p0_y)))
            screen.blit(PLAYER2_IMG, (WIDTH - 40, int(p1_y)))

            bx = int(ball["x"]) - 10
            by = int(ball["y"]) - 10
            screen.blit(BALL_IMG, (bx, by))

            score_text = font_main.render(f"{scores[0]} : {scores[1]}", True, (255, 255, 255))
            screen.blit(score_text, score_text.get_rect(center=(WIDTH // 2, 30)))

            if state.get("sound_event"):
                if state["sound_event"] == "wall_hit":
                    if WALL_HIT_SOUND:
                        WALL_HIT_SOUND.play()
                if state["sound_event"] == "platform_hit":
                    if PLATFORM_HIT_SOUND:
                        PLATFORM_HIT_SOUND.play()

            keys = key.get_pressed()
            if keys[K_w]:
                send_command(client, "UP")
            elif keys[K_s]:
                send_command(client, "DOWN")

        display.update()
        clock.tick(60)

    try:
        if client:
            client.close()
    except OSError:
        pass
    quit()
    sys.exit()


if __name__ == "__main__":
    main()
