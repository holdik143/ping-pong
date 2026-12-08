import json
import random
import socket
import threading
import time

WIDTH, HEIGHT = 800, 600
PADDLE_WIDTH, PADDLE_HEIGHT = 20, 100
BALL_RADIUS = 10
BALL_SPEED = 5
PADDLE_SPEED = 8
COUNTDOWN_START = 3
WIN_SCORE = 10


class GameServer:
    def __init__(self, host="localhost", port=8080):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((host, port))
        self.server.listen(2)
        print("🎮 Server started")

        self.clients = {0: None, 1: None}
        self.connected = {0: False, 1: False}
        self.lock = threading.Lock()
        self.sound_event = None
        self.reset_game_state()

    def reset_game_state(self):
        self.paddles = {
            0: (HEIGHT - PADDLE_HEIGHT) // 2,
            1: (HEIGHT - PADDLE_HEIGHT) // 2,
        }
        self.scores = [0, 0]
        self.reset_ball()
        self.countdown = COUNTDOWN_START
        self.game_over = False
        self.winner = None
        self.sound_event = None

    def reset_ball(self):
        self.ball = {
            "x": WIDTH // 2,
            "y": HEIGHT // 2,
            "vx": BALL_SPEED * random.choice([-1, 1]),
            "vy": BALL_SPEED * random.choice([-1, 1]),
        }

    def handle_client(self, pid):
        conn = self.clients[pid]
        buffer = ""
        try:
            while True:
                data = conn.recv(128)
                if not data:
                    break
                buffer += data.decode(errors="ignore")
                while "\n" in buffer:
                    cmd, buffer = buffer.split("\n", 1)
                    cmd = cmd.strip()
                    with self.lock:
                        if self.game_over or self.countdown > 0:
                            continue
                        if cmd == "UP":
                            self.paddles[pid] = max(60, self.paddles[pid] - PADDLE_SPEED)
                        elif cmd == "DOWN":
                            self.paddles[pid] = min(
                                HEIGHT - PADDLE_HEIGHT, self.paddles[pid] + PADDLE_SPEED
                            )
        except OSError:
            pass
        finally:
            with self.lock:
                was_connected = self.connected[pid]
                self.connected[pid] = False
                if was_connected and not self.game_over:
                    self.game_over = True
                    self.winner = 1 - pid
                    print(f"Гравець {pid} відключився. Переміг гравець {1 - pid}.")
                    self.broadcast_state()

    def broadcast_state(self):
        payload = {
            "paddles": self.paddles,
            "ball": self.ball,
            "scores": self.scores,
            "countdown": max(self.countdown, 0),
            "winner": self.winner if self.game_over else None,
            "sound_event": self.sound_event,
        }
        raw = (json.dumps(payload) + "\n").encode()
        for pid, conn in list(self.clients.items()):
            if conn:
                try:
                    conn.sendall(raw)
                except OSError:
                    self.connected[pid] = False

    def ball_logic(self):
        while True:
            time.sleep(1)
            with self.lock:
                if self.game_over or not all(self.connected.values()):
                    return
                if self.countdown > 0:
                    self.countdown -= 1
                    self.broadcast_state()
                    if self.countdown == 0:
                        break

        while True:
            with self.lock:
                if self.game_over or not all(self.connected.values()):
                    return

                self.ball["x"] += self.ball["vx"]
                self.ball["y"] += self.ball["vy"]

                if self.ball["y"] - BALL_RADIUS <= 60 and self.ball["vy"] < 0:
                    self.ball["y"] = 60 + BALL_RADIUS
                    self.ball["vy"] *= -1
                    self.sound_event = "wall_hit"
                elif self.ball["y"] + BALL_RADIUS >= HEIGHT and self.ball["vy"] > 0:
                    self.ball["y"] = HEIGHT - BALL_RADIUS
                    self.ball["vy"] *= -1
                    self.sound_event = "wall_hit"

                left_paddle_x = 20 + PADDLE_WIDTH
                if (
                    self.ball["vx"] < 0
                    and self.ball["x"] - BALL_RADIUS <= left_paddle_x
                    and self.ball["x"] + BALL_RADIUS >= 20
                    and self.paddles[0] <= self.ball["y"] <= self.paddles[0] + PADDLE_HEIGHT
                ):
                    self.ball["x"] = left_paddle_x + BALL_RADIUS
                    self.ball["vx"] *= -1
                    self.sound_event = "platform_hit"

                right_paddle_x = WIDTH - 40
                if (
                    self.ball["vx"] > 0
                    and self.ball["x"] + BALL_RADIUS >= right_paddle_x
                    and self.ball["x"] - BALL_RADIUS <= right_paddle_x + PADDLE_WIDTH
                    and self.paddles[1] <= self.ball["y"] <= self.paddles[1] + PADDLE_HEIGHT
                ):
                    self.ball["x"] = right_paddle_x - BALL_RADIUS
                    self.ball["vx"] *= -1
                    self.sound_event = "platform_hit"

                if self.ball["x"] + BALL_RADIUS < 0:
                    self.scores[1] += 1
                    self.reset_ball()
                elif self.ball["x"] - BALL_RADIUS > WIDTH:
                    self.scores[0] += 1
                    self.reset_ball()

                if self.scores[0] >= WIN_SCORE:
                    self.game_over = True
                    self.winner = 0
                elif self.scores[1] >= WIN_SCORE:
                    self.game_over = True
                    self.winner = 1

                self.broadcast_state()
                self.sound_event = None

            time.sleep(0.016)

    def accept_players(self):
        for pid in [0, 1]:
            print(f"Очікуємо гравця {pid}...")
            conn, _ = self.server.accept()
            with self.lock:
                self.clients[pid] = conn
                self.connected[pid] = True
            conn.sendall(f"{pid}\n".encode())
            print(f"Гравець {pid} приєднався")
            threading.Thread(target=self.handle_client, args=(pid,), daemon=True).start()

    def close_clients(self):
        for pid in [0, 1]:   
            conn = self.clients[pid]
            if conn:
                try:
                    conn.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                try:
                    conn.close()
                except OSError:
                    pass
            self.clients[pid] = None
            self.connected[pid] = False

    def run(self):
        while True:
            self.accept_players()
            with self.lock:
                self.reset_game_state()
                self.broadcast_state()

            threading.Thread(target=self.ball_logic, daemon=True).start()

            while True:
                with self.lock:
                    if self.game_over or not all(self.connected.values()):
                        break
                time.sleep(0.1)

            print(f"Гравець {self.winner} переміг! Підготовка до нового раунду...")
            time.sleep(3)
            self.close_clients()


if __name__ == "__main__":
    GameServer().run()
