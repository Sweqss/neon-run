"""Neon Run: a tiny, self-contained top-down arcade racer."""

import math
import random
import time
import tkinter as tk


WIDTH = 960
HEIGHT = 640
ROAD_LEFT = 214
ROAD_RIGHT = 746
ROAD_CENTER = (ROAD_LEFT + ROAD_RIGHT) / 2
PLAYER_Y = 505
LANES = (ROAD_LEFT + 88, ROAD_CENTER, ROAD_RIGHT - 88)
HAZARD_INTERVAL = 30.0
HAZARD_DURATION = 9.0
HAZARDS = ("TORNADO", "TSUNAMI", "CROSSWIND")

COLORS = {
    "grass": "#167f58",
    "road": "#30384a",
    "road_edge": "#f8f2d5",
    "white": "#f8f7ed",
    "muted": "#a9bdd0",
    "cyan": "#48e4ed",
    "pink": "#ff5e88",
    "yellow": "#ffd45c",
    "orange": "#ff9d59",
    "dark": "#101a2b",
}


class NeonRun:
    def __init__(self, root):
        self.root = root
        self.root.title("NEON RUN — Weather Rush")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(
            root, width=WIDTH, height=HEIGHT, bg=COLORS["grass"], highlightthickness=0
        )
        self.canvas.pack()

        self.keys = set()
        self.state = "menu"
        self.paused = False
        self.active_hazard = None
        self.traffic = []
        self.coins = []
        self.scenery = []
        self.elapsed = 0.0
        self.score = 0
        self.speed = 250.0
        self.coins_collected = 0
        self.player_x = ROAD_CENTER
        self.road_offset = 0.0
        self.last_frame = time.monotonic()
        self.random = random.Random()
        self.canvas.bind("<Button-1>", self.on_click)
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.root.bind("<FocusOut>", self.on_focus_out)
        self.frame()

    def start_game(self):
        self.state = "running"
        self.paused = False
        self.elapsed = 0.0
        self.score = 0
        self.speed = 250.0
        self.coins_collected = 0
        self.player_x = ROAD_CENTER
        self.steer_velocity = 0.0
        self.road_offset = 0.0
        self.spawn_clock = 0.0
        self.coin_spawn_clock = 0.0
        self.next_hazard = HAZARD_INTERVAL
        self.active_hazard = None
        self.hazard_remaining = 0.0
        self.traffic = []
        self.coins = []
        self.scenery = []
        for side in (-1, 1):
            for _ in range(8):
                self.scenery.append(
                    {
                        "x": ROAD_LEFT - self.random.uniform(44, 150)
                        if side < 0
                        else ROAD_RIGHT + self.random.uniform(44, 150),
                        "y": self.random.uniform(-HEIGHT, HEIGHT),
                        "size": self.random.uniform(0.75, 1.2),
                    }
                )
        self.keys.clear()

    def on_key_press(self, event):
        key = event.keysym.lower()
        self.keys.add(key)
        if key in ("return", "space") and self.state in ("menu", "gameover"):
            self.start_game()
        elif key == "p" and self.state == "running":
            self.paused = not self.paused

    def on_key_release(self, event):
        self.keys.discard(event.keysym.lower())

    def on_focus_out(self, _event):
        self.keys.clear()

    def on_click(self, event):
        if self.state in ("menu", "gameover") and 350 <= event.x <= 610 and 440 <= event.y <= 505:
            self.start_game()
        elif self.paused and 350 <= event.x <= 610 and 440 <= event.y <= 505:
            self.paused = False

    def frame(self):
        now = time.monotonic()
        dt = min(now - self.last_frame, 0.05)
        self.last_frame = now

        if self.state == "running" and not self.paused:
            self.update(dt)

        self.draw()
        self.root.after(16, self.frame)

    def update(self, dt):
        self.elapsed += dt
        self.score = int(self.elapsed * 12)
        self.road_offset = (self.road_offset + self.speed * dt) % 96
        for tree in self.scenery:
            tree["y"] += self.speed * dt
            if tree["y"] > HEIGHT + 45:
                tree["y"] = -self.random.uniform(45, 180)

        if self.active_hazard is None and self.elapsed >= self.next_hazard:
            self.active_hazard = self.random.choice(HAZARDS)
            self.hazard_remaining = HAZARD_DURATION
            self.next_hazard += HAZARD_INTERVAL
        elif self.active_hazard is not None:
            self.hazard_remaining -= dt
            if self.hazard_remaining <= 0:
                self.active_hazard = None

        direction = int("right" in self.keys or "d" in self.keys) - int(
            "left" in self.keys or "a" in self.keys
        )
        control = 0.43 if self.active_hazard else 1.0
        self.steer_velocity += (
            direction * 360 * control - self.steer_velocity
        ) * min(1.0, dt * 5.5)
        gust = 0.0
        if self.active_hazard == "CROSSWIND":
            gust = math.sin(self.elapsed * 8.5) * 112
        elif self.active_hazard == "TORNADO":
            gust = math.sin(self.elapsed * 5.0) * 48
        self.player_x += (self.steer_velocity + gust) * dt
        self.player_x = max(ROAD_LEFT + 39, min(ROAD_RIGHT - 39, self.player_x))

        acceleration = int("up" in self.keys or "w" in self.keys)
        braking = int("down" in self.keys or "s" in self.keys)
        base_speed = min(250 + self.elapsed * 3, 430)
        target_speed = base_speed + acceleration * 95 - braking * 115
        self.speed += (target_speed - self.speed) * min(1.0, dt * 1.8)
        self.speed = max(125, self.speed)

        self.spawn_clock += dt
        if self.spawn_clock >= 1.25:
            self.spawn_clock -= 1.25
            lane = self.random.randrange(len(LANES))
            self.traffic.append(
                {
                    "x": LANES[lane] + self.random.uniform(-8, 8),
                    "y": -100,
                    "color": self.random.choice(
                        ("#ff6685", "#ffb94e", "#8d7cff", "#55d7b4", "#e7edf4")
                    ),
                    "variant": self.random.choice(("coupe", "van")),
                }
            )
        for car in self.traffic:
            car["y"] += self.speed * 0.8 * dt
            if abs(car["x"] - self.player_x) < 43 and abs(car["y"] - PLAYER_Y) < 67:
                self.state = "gameover"
                self.keys.clear()
                break
        self.traffic = [car for car in self.traffic if car["y"] < HEIGHT + 100]

        self.coin_spawn_clock += dt
        if self.coin_spawn_clock >= 1.0:
            self.coin_spawn_clock -= 1.0
            self.coins.append(
                {
                    "x": self.random.choice(LANES),
                    "y": -35,
                    "phase": self.random.uniform(0, math.tau),
                }
            )
        remaining_coins = []
        for coin in self.coins:
            coin["y"] += self.speed * 0.8 * dt
            if abs(coin["x"] - self.player_x) < 39 and abs(coin["y"] - PLAYER_Y) < 54:
                self.coins_collected += 1
            elif coin["y"] < HEIGHT + 35:
                remaining_coins.append(coin)
        self.coins = remaining_coins

    def draw(self):
        c = self.canvas
        c.delete("all")
        self.draw_world()

        if self.state == "menu":
            self.draw_menu()
        elif self.state == "gameover":
            self.draw_game_over()
        elif self.paused:
            self.draw_pause()
        else:
            self.draw_hud()

    def draw_world(self):
        c = self.canvas
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COLORS["grass"], outline="")
        for y in range(-40, HEIGHT, 80):
            offset = int(self.road_offset * 0.35) % 80
            for x in range(18, ROAD_LEFT - 10, 52):
                self.draw_grass_tuft(x, y + offset)
            for x in range(ROAD_RIGHT + 12, WIDTH - 18, 52):
                self.draw_grass_tuft(x, y + offset)

        c.create_rectangle(ROAD_LEFT, 0, ROAD_RIGHT, HEIGHT, fill=COLORS["road"], outline="")
        c.create_rectangle(
            ROAD_LEFT, 0, ROAD_LEFT + 10, HEIGHT, fill="#ec6f78", outline=""
        )
        c.create_rectangle(
            ROAD_RIGHT - 10, 0, ROAD_RIGHT, HEIGHT, fill="#ec6f78", outline=""
        )
        c.create_line(
            ROAD_LEFT + 15,
            0,
            ROAD_LEFT + 15,
            HEIGHT,
            fill=COLORS["road_edge"],
            width=3,
        )
        c.create_line(
            ROAD_RIGHT - 15,
            0,
            ROAD_RIGHT - 15,
            HEIGHT,
            fill=COLORS["road_edge"],
            width=3,
        )

        for lane_x in (ROAD_LEFT + (ROAD_RIGHT - ROAD_LEFT) / 3, ROAD_LEFT + 2 * (ROAD_RIGHT - ROAD_LEFT) / 3):
            for y in range(-100, HEIGHT + 30, 96):
                top = y + self.road_offset
                c.create_rectangle(
                    lane_x - 2, top, lane_x + 2, top + 44, fill="#e2dfd4", outline=""
                )

        for tree in self.scenery if self.state != "menu" else ():
            self.draw_tree(tree["x"], tree["y"], tree["size"])

        if self.active_hazard:
            self.draw_hazard_effect()
        for coin in self.coins if self.state != "menu" else ():
            self.draw_coin(coin["x"], coin["y"], coin["phase"])
        for car in self.traffic if self.state != "menu" else ():
            self.draw_car(car["x"], car["y"], car["color"], car["variant"], False)
        if self.state not in ("menu",) and self.state != "gameover":
            self.draw_car(self.player_x, PLAYER_Y, "#35dce5", "player", True)

        c.create_rectangle(0, 0, WIDTH, 9, fill="#111c2c", outline="")
        c.create_rectangle(0, HEIGHT - 8, WIDTH, HEIGHT, fill="#111c2c", outline="")

    def draw_grass_tuft(self, x, y):
        if y < -12 or y > HEIGHT + 12:
            return
        shade = "#239463" if (int(x * 3 + y) // 19) % 2 else "#117751"
        self.canvas.create_oval(x, y, x + 5, y + 9, fill=shade, outline="")

    def draw_tree(self, x, y, size):
        if y < -60 or y > HEIGHT + 60:
            return
        s = size
        c = self.canvas
        c.create_rectangle(x - 3 * s, y + 11 * s, x + 3 * s, y + 29 * s, fill="#68472f", outline="")
        c.create_oval(x - 17 * s, y - 4 * s, x + 17 * s, y + 20 * s, fill="#0c6148", outline="")
        c.create_oval(x - 12 * s, y - 15 * s, x + 12 * s, y + 9 * s, fill="#2bb777", outline="")
        c.create_oval(x - 6 * s, y - 12 * s, x + 4 * s, y - 3 * s, fill="#54d596", outline="")

    def draw_car(self, x, y, color, variant, player):
        c = self.canvas
        width, height = (57, 91) if variant != "van" else (59, 96)
        left, right = x - width / 2, x + width / 2
        top, bottom = y - height / 2, y + height / 2
        c.create_oval(left - 7, bottom - 3, right + 7, bottom + 12, fill="#151d2b", outline="")
        for wheel_y in (top + 17, bottom - 24):
            self.round_rect(
                left - 5, wheel_y, left + 6, wheel_y + 20, 4, "#111621", ""
            )
            self.round_rect(
                right - 6, wheel_y, right + 5, wheel_y + 20, 4, "#111621", ""
            )
        self.round_rect(
            left,
            top,
            right,
            bottom,
            14,
            color,
            "#ffffff" if player else "#121a26",
            2 if player else 1,
        )
        c.create_polygon(
            left + 7,
            top + 28,
            left + 13,
            top + 12,
            right - 13,
            top + 12,
            right - 7,
            top + 28,
            right - 10,
            top + 48,
            left + 10,
            top + 48,
            fill="#a8e8ed" if player else "#c6d9df",
            outline="#283544",
            width=2,
        )
        c.create_polygon(
            left + 10,
            top + 54,
            right - 10,
            top + 54,
            right - 13,
            bottom - 13,
            left + 13,
            bottom - 13,
            fill="#1e3348" if player else "#334353",
            outline="#283544",
            width=2,
        )
        if player:
            c.create_line(x, top + 55, x, bottom - 16, fill="#74f6f0", width=2)
            c.create_oval(left + 4, bottom - 10, left + 15, bottom - 5, fill="#fff3a0", outline="")
            c.create_oval(right - 15, bottom - 10, right - 4, bottom - 5, fill="#fff3a0", outline="")
            c.create_oval(left + 4, top + 5, left + 15, top + 10, fill="#ff6374", outline="")
            c.create_oval(right - 15, top + 5, right - 4, top + 10, fill="#ff6374", outline="")
        else:
            c.create_oval(left + 4, top + 5, left + 15, top + 10, fill="#ff6374", outline="")
            c.create_oval(right - 15, top + 5, right - 4, top + 10, fill="#ff6374", outline="")
            c.create_oval(left + 4, bottom - 10, left + 15, bottom - 5, fill="#fff0a5", outline="")
            c.create_oval(right - 15, bottom - 10, right - 4, bottom - 5, fill="#fff0a5", outline="")

    def draw_coin(self, x, y, phase=0):
        radius = 13
        shine = math.sin(self.elapsed * 8 + phase) * 2
        self.canvas.create_oval(
            x - radius - shine,
            y - radius,
            x + radius + shine,
            y + radius,
            fill="#f3a927",
            outline="#fff0a2",
            width=2,
        )
        self.canvas.create_oval(
            x - 7,
            y - 9,
            x + 7,
            y + 9,
            fill="#ffd955",
            outline="#fff4b7",
            width=1,
        )
        self.canvas.create_text(
            x,
            y,
            text="$",
            fill="#a96b17",
            font=("Helvetica", 11, "bold"),
        )

    def draw_hazard_effect(self):
        c = self.canvas
        phase = self.elapsed
        if self.active_hazard == "TSUNAMI":
            for row in range(5):
                y = (row * 135 + phase * 150) % (HEIGHT + 110) - 70
                c.create_polygon(
                    ROAD_LEFT + 22,
                    y,
                    ROAD_RIGHT - 22,
                    y + math.sin(phase * 2 + row) * 12,
                    ROAD_RIGHT - 22,
                    y + 24,
                    ROAD_LEFT + 22,
                    y + 24,
                    fill="#22bfd1",
                    stipple="gray50",
                    outline="",
                )
                c.create_line(ROAD_LEFT + 45, y + 8, ROAD_RIGHT - 45, y + 8, fill="#a5faff", width=2)
        elif self.active_hazard == "TORNADO":
            center_x = 100 if int(phase * 0.4) % 2 == 0 else WIDTH - 100
            center_y = 305 + math.sin(phase * 2) * 90
            c.create_oval(center_x - 56, center_y + 48, center_x + 56, center_y + 68, fill="#384454", outline="")
            for ring in range(5):
                y = center_y - 76 + ring * 31
                half = 13 + ring * 8
                c.create_arc(
                    center_x - half,
                    y - 13,
                    center_x + half,
                    y + 15,
                    start=18 + ring * 14,
                    extent=310,
                    style=tk.ARC,
                    outline=("#d7e5ef" if ring % 2 else "#a5b8c8"),
                    width=5,
                )
            c.create_polygon(
                center_x - 12,
                center_y - 77,
                center_x + 12,
                center_y - 77,
                center_x + 42,
                center_y + 46,
                center_x - 42,
                center_y + 46,
                fill="#778696",
                stipple="gray50",
                outline="",
            )
        else:
            for row in range(8):
                y = (row * 96 + phase * 190) % (HEIGHT + 80)
                direction = 1 if row % 2 else -1
                x = 70 if direction == 1 else WIDTH - 70
                c.create_line(
                    x,
                    y,
                    x + direction * 105,
                    y + 5,
                    fill="#dcf7ff",
                    width=3,
                    arrow=tk.LAST,
                )

    def draw_hud(self):
        c = self.canvas
        self.panel(24, 22, 210, 94)
        c.create_text(44, 43, anchor="w", text="DISTANCE", fill=COLORS["muted"], font=("Helvetica", 10, "bold"))
        c.create_text(44, 72, anchor="w", text=f"{self.score:05d} m", fill=COLORS["white"], font=("Helvetica", 21, "bold"))
        self.panel(24, 105, 166, 157)
        self.draw_coin(46, 131)
        c.create_text(70, 131, anchor="w", text=str(self.coins_collected), fill=COLORS["yellow"], font=("Helvetica", 17, "bold"))
        self.panel(WIDTH - 225, 22, WIDTH - 24, 94)
        c.create_text(WIDTH - 204, 43, anchor="w", text="SPEED", fill=COLORS["muted"], font=("Helvetica", 10, "bold"))
        c.create_text(WIDTH - 204, 72, anchor="w", text=f"{int(self.speed)}", fill=COLORS["white"], font=("Helvetica", 21, "bold"))
        c.create_text(WIDTH - 145, 75, anchor="w", text="KM/H", fill=COLORS["cyan"], font=("Helvetica", 10, "bold"))
        c.create_text(WIDTH / 2, 28, text="NEON RUN", fill="#ffffff", font=("Helvetica", 11, "bold"))

        if self.active_hazard:
            name = self.active_hazard
            subtitle = "STEERING DISRUPTED  ·  HOLD ON!"
            self.panel(294, 44, 666, 108, fill="#47253d")
            c.create_text(WIDTH / 2, 63, text=f"⚠  {name}  ⚠", fill=COLORS["yellow"], font=("Helvetica", 15, "bold"))
            c.create_text(WIDTH / 2, 88, text=subtitle, fill="#ffe5ee", font=("Helvetica", 9, "bold"))
            c.create_text(WIDTH / 2, 124, text=f"HAZARD CLEARING IN {max(1, math.ceil(self.hazard_remaining))}s", fill="#d9e7ed", font=("Helvetica", 9, "bold"))
        else:
            until = max(0, math.ceil(self.next_hazard - self.elapsed))
            c.create_text(WIDTH / 2, 54, text=f"NEXT WEATHER EVENT  ·  {until:02d}s", fill="#e7f6ec", font=("Helvetica", 9, "bold"))

        c.create_text(26, HEIGHT - 20, anchor="w", text="A / D  STEER     W / ↑  BOOST     S / ↓  BRAKE     P  PAUSE", fill="#e2f4e9", font=("Helvetica", 9, "bold"))

    def draw_menu(self):
        c = self.canvas
        self.panel(250, 130, 710, 530, fill="#111b2b")
        c.create_text(WIDTH / 2, 194, text="NEON", fill=COLORS["cyan"], font=("Helvetica", 28, "bold"))
        c.create_text(WIDTH / 2, 236, text="RUN", fill=COLORS["white"], font=("Helvetica", 38, "bold"))
        c.create_text(
            WIDTH / 2,
            282,
            text="DODGE TRAFFIC. OUTRIDE THE WEATHER.",
            fill=COLORS["muted"],
            font=("Helvetica", 11, "bold"),
        )
        c.create_text(
            WIDTH / 2,
            327,
            text="Every 30 seconds, a wild weather event hits.",
            fill=COLORS["white"],
            font=("Helvetica", 12),
        )
        c.create_text(
            WIDTH / 2,
            352,
            text="Tornadoes, tsunamis and crosswinds make steering harder!",
            fill="#bdd0dd",
            font=("Helvetica", 10),
        )
        c.create_text(
            WIDTH / 2,
            376,
            text="Grab glowing coins as your speed builds over time.",
            fill=COLORS["yellow"],
            font=("Helvetica", 10, "bold"),
        )
        self.draw_button("START RACING", 383, 438, 577, 493)
        c.create_text(
            WIDTH / 2,
            512,
            text="A / D or ← / →  steer     ·     W / ↑  boost     ·     S / ↓  brake",
            fill="#e1eaf0",
            font=("Helvetica", 9, "bold"),
        )

    def draw_game_over(self):
        c = self.canvas
        self.panel(280, 190, 680, 480, fill="#111b2b")
        c.create_text(WIDTH / 2, 245, text="WIPEOUT!", fill=COLORS["pink"], font=("Helvetica", 32, "bold"))
        c.create_text(WIDTH / 2, 302, text=f"DISTANCE   {self.score:05d} m", fill=COLORS["white"], font=("Helvetica", 16, "bold"))
        c.create_text(WIDTH / 2, 339, text=f"TIME   {int(self.elapsed)}s     ·     COINS   {self.coins_collected}", fill=COLORS["muted"], font=("Helvetica", 12, "bold"))
        self.draw_button("RACE AGAIN", 383, 438, 577, 493)

    def draw_pause(self):
        c = self.canvas
        self.panel(280, 190, 680, 480, fill="#111b2b")
        c.create_text(WIDTH / 2, 275, text="PIT STOP", fill=COLORS["cyan"], font=("Helvetica", 30, "bold"))
        c.create_text(WIDTH / 2, 328, text="Take a breath. The road can wait.", fill=COLORS["muted"], font=("Helvetica", 12))
        self.draw_button("RESUME  ·  P", 383, 438, 577, 493)

    def round_rect(self, left, top, right, bottom, radius, fill, outline, width=1):
        radius = min(radius, (right - left) / 2, (bottom - top) / 2)
        points = []
        for center_x, center_y, start_angle in (
            (right - radius, top + radius, -90),
            (right - radius, bottom - radius, 0),
            (left + radius, bottom - radius, 90),
            (left + radius, top + radius, 180),
        ):
            for step in range(7):
                angle = math.radians(start_angle + step * 90 / 6)
                points.extend(
                    (center_x + radius * math.cos(angle), center_y + radius * math.sin(angle))
                )
        self.canvas.create_polygon(
            points, smooth=True, splinesteps=8, fill=fill, outline=outline, width=width
        )

    def panel(self, left, top, right, bottom, fill="#111b2b"):
        self.round_rect(left, top, right, bottom, 18, fill, "#35465d")

    def draw_button(self, label, left, top, right, bottom):
        c = self.canvas
        self.round_rect(left, top, right, bottom, 15, "#20bdc5", "#9bffff", 2)
        c.create_text(
            (left + right) / 2,
            (top + bottom) / 2,
            text=label,
            fill="#102535",
            font=("Helvetica", 13, "bold"),
        )


def main():
    root = tk.Tk()
    NeonRun(root)
    root.mainloop()


if __name__ == "__main__":
    main()