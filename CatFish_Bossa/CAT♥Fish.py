import random
import subprocess
import time
import tkinter as tk
from pathlib import Path

WIDTH, HEIGHT = 900, 640
GROUND = 580
CAT_SPEED = 480  
AUDIO = Path(__file__).resolve().parent / "assets" / "music"


class GameAudio:
    def __init__(self, root):
        self.root = root
        self.music = None
        self.music_name = None
        self.effects = []
        self.poll_timer = self.root.after(20, self.check)

    def play(self, filename):
        path = AUDIO / filename
        if not path.is_file():
            return None
        try:
            return subprocess.Popen(
                ["/usr/bin/afplay", str(path)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, )
        except OSError:
            return None

    def stopmusic(self):
        self.music_name = None
        if self.music is not None:
            self.stop(self.music)
            self.music = None

    def playmusicagain(self, filename):
        self.stopmusic()
        self.music = self.play(filename)
        if self.music is not None:
            self.music_name = filename

    def playsfx(self, filename, on_finished=None):
        process = self.play(filename)
        if process is not None:
            self.effects.append((process, on_finished))
        elif on_finished is not None:
            self.root.after_idle(on_finished)

    def check(self):
        if self.music is not None and self.music.poll() is not None:
            if self.music.returncode == 0:
                self.music = self.play(self.music_name)
            else:
                self.stopmusic()
        for effect in self.effects[:]:
            process, on_finished = effect
            if process.poll() is not None:
                self.effects.remove(effect)
                if on_finished is not None:
                    self.root.after_idle(on_finished)
        self.poll_timer = self.root.after(20, self.check)

    @staticmethod
    def stop(process):
        if process.poll() is None:
            process.terminate()
        process.wait()

    def stopall(self):
        self.stopmusic()
        for process, _ in self.effects:
            self.stop(process)
        self.effects.clear()

    def closemusic(self):
        self.root.after_cancel(self.poll_timer)
        self.stopall()


class CatFishGame:
    def __init__(self, root):
        self.root = root
        root.title("CAT♥Fish")
        self.audio = GameAudio(root)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                highlightthickness=0, bg="#fff8ee")
        self.canvas.pack()
        self.keys = set()
        self.best = 0
        self.state = "ready"
        self.points = 0
        self.cat_x = WIDTH / 2
        self.fishes = []
        self.yummy_popups = []
        self.spawn_clock = 0
        self.last_time = time.perf_counter()
        self.end_frame = None
        self.load()
        self.background()
        self.cat = self.canvas.create_image(self.cat_x, GROUND,
                                            image=self.cat_image, anchor="s")
        self.score()
        root.bind("<KeyPress>", self.keydown)
        root.bind("<KeyRelease>", self.keyup)
        root.bind("<FocusOut>", lambda event: self.keys.clear())
        self.welcaome()
        self.tick()

    def load(self):
        assets = Path(__file__).parent / "assets"
        self.cat_image = tk.PhotoImage(file=str(assets / "cat.png"))
        self.fish_image = tk.PhotoImage(file=str(assets / "fish.png"))
        self.background_image = tk.PhotoImage(file=str(assets / "background.png"))
        self.pumpkin_photo = tk.PhotoImage(file=str(assets / "pumpkin-photo.png"))
        self.arigatou_image = tk.PhotoImage(file=str(assets / "end" / "arigatou.png"))
        self.yummy_image = tk.PhotoImage(file=str(assets / "handwritten" / "yummy.png"))

    def score(self):
        self.canvas.delete("scoreboard")
        self.canvas.create_text(58, 102, anchor="w", text=f"FISH  {self.points}",
                                fill="#27575b", font=("Helvetica", 22, "bold"), tags="scoreboard")
        self.canvas.create_text(WIDTH-58, 102, anchor="e", text=f"BEST  {self.best}",
                                fill="#718887", font=("Helvetica", 13, "bold"), tags="scoreboard")

    def welcaome(self):
        self.audio.playmusicagain("welcome_music.wav")
        page = tk.Frame(self.root, bg="#fff8ee", width=WIDTH, height=HEIGHT)
        self.welcome_frame = page
        page.place(x=0, y=0, relwidth=1, relheight=1)

        def label(text, x, y, width, height, size=12, bold=False, color="#604127"):
            widget = tk.Label(page, text=text, bg="#fff8ee", fg=color,
                              font=("Helvetica", size, "bold" if bold else "normal"),
                              anchor="w", justify="left", wraplength=width-4)
            widget.place(x=x, y=y, width=width, height=height)

        label("CAT LOVES FISH", 44, 29, 400, 35, 19, True)
        label("Meet the cat behind the game.", 44, 66, 400, 26, color="#8b705a")
        picture = tk.Frame(page, bg="#d8c4ac")
        picture.place(x=38, y=156, width=460, height=348)
        tk.Label(picture, image=self.pumpkin_photo, bg="white", borderwidth=0).place(
            x=6, y=6, width=448, height=336)
        label("パンプキン / Pumpkin", 158, 516, 300, 38, 16)
        label("Welcome!", 540, 152, 320, 62, 34, True)
        intro = ("This is Yiyi’s cat, パンプキン!\n\n"
                 "She loves eating fish!\n\n"
                 "Let’s help パンプキン catch\n"
                 "as many fish as possible!!!")
        label(intro, 540, 229, 320, 177, 16)
        outline = tk.Frame(page, bg="#604127")
        outline.place(x=538, y=435, width=302, height=65)
        self.start_button = tk.Button(
            outline, text="Start", command=self.startmusic,
            font=("Helvetica", 20, "bold"), fg="#49311d", bg="#efbd67",
            activebackground="#ffcf7d", activeforeground="#49311d",
            relief="flat", borderwidth=0, highlightthickness=0, cursor="hand2")
        self.start_button.place(x=3, y=3, width=296, height=59)
        label("LEFT / RIGHT or A / D to move", 550, 515, 310, 30, 11, color="#8b705a")
        label("Catch a fish: +1 point     |     Miss a fish: game over",
              270, 584, 610, 32, color="#8b705a")
        page.lift()
        self.root.update_idletasks()
        self.root.after_idle(self.welcomegame)

    def welcomegame(self):
        if self.state == "ready" and self.welcome_frame is not None:
            self.welcome_frame.lift()
            self.start_button.focus_set()

    def background(self):
        c = self.canvas
        c.create_image(0, 0, image=self.background_image, anchor="nw")
        c.create_rectangle(22, 20, WIDTH-22, 125, fill="#fff8ee", outline="#725339", width=2)
        c.create_text(44, 46, anchor="w", text="CAT LOVES FISH",
                      fill="#604127", font=("Helvetica", 23, "bold"))
        c.create_text(WIDTH-44, 46, anchor="e", text="Catch every fish!",
                      fill="#604127", font=("Helvetica", 12))
        c.create_rectangle(80, 598, WIDTH-80, 632, fill="#fff8ee", outline="#725339")
        c.create_text(WIDTH/2, 615, text="LEFT / RIGHT or A / D: MOVE    SPACE: RESTART    Q: QUIT",
                      fill="#604127", font=("Helvetica", 11, "bold"))

    def keydown(self, event):
        key = event.keysym.lower()
        self.keys.add(key)
        if key == "q":
            self.quitsound()
            return "break"
        elif key in ("space", "return"):
            if self.state == "ready":
                self.startmusic()
            elif self.state == "over":
                self.again()

    def keyup(self, event):
        self.keys.discard(event.keysym.lower())

    def startmusic(self):
        if self.state != "ready":
            return
        self.hinano()
        self.audio.playsfx("start.wav")

    def again(self):
        if self.state != "over":
            return
        self.hinano()
        self.audio.playsfx("restart.wav")

    def quitsound(self):
        if self.state == "closing":
            return
        self.state = "closing"
        self.keys.clear()
        self.audio.stopall()
        self.audio.playsfx("quit.wav", self.close)

    def close(self):
        self.state = "closing"
        self.audio.closemusic()
        self.root.destroy()

    def hinano(self):
        if self.welcome_frame is not None:
            self.welcome_frame.destroy()
            self.welcome_frame = None
        if self.end_frame is not None:
            self.end_frame.destroy()
            self.end_frame = None
        self.canvas.focus_set()
        self.state = "playing"
        self.audio.playmusicagain("bossa_cat_fish.wav")
        self.points = 0
        self.cat_x = WIDTH / 2
        self.spawn_clock = 0.45
        self.keys.clear()
        self.canvas.delete("fish", "effect")
        self.fishes.clear()
        self.yummy_popups.clear()
        self.score()
        self.canvas.coords(self.cat, self.cat_x, GROUND)
        self.last_time = time.perf_counter()

    def spwanfish(self):
        x = random.uniform(85, WIDTH - 85)
        y = 145
        item = self.canvas.create_image(x, y, image=self.fish_image, tags="fish")
        self.fishes.append({"x": x, "y": y, "id": item,
                            "speed": min(350, 160 + self.points * 7)})

    def yummy(self, fish):
        self.audio.playsfx("catch.wav")
        self.canvas.delete(fish["id"])
        self.fishes.remove(fish)
        self.points += 1
        self.best = max(self.best, self.points)
        self.score()
        item = self.canvas.create_image(self.cat_x, GROUND - 245,
                                        image=self.yummy_image, tags="effect")
        self.yummy_popups.append({"id": item, "life": 0.65})

    def doji(self):
        if self.state != "transition":
            return
        self.state = "over"
        self.audio.playmusicagain("end_music.wav")
        self.keys.clear()
        self.canvas.delete("effect")
        self.yummy_popups.clear()
        page = tk.Frame(self.root, bg="#fff8ee", width=WIDTH, height=HEIGHT)
        self.end_frame = page
        page.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Label(page, text="CAT LOVES FISH", bg="#fff8ee", fg="#604127",
                 font=("Helvetica", 19, "bold"), anchor="w").place(
                     x=44, y=29, width=400, height=35)
        tk.Label(page, image=self.arigatou_image, bg="#fff8ee", borderwidth=0).place(
            x=100, y=114, width=700, height=140)
        tk.Label(page, text="Thanks for helping パンプキン!", bg="#fff8ee", fg="#604127",
                 font=("Helvetica", 18)).place(x=130, y=270, width=640, height=42)
        for x, title, value in [(200, "YOUR SCORE", self.points), (465, "BEST SCORE", self.best)]:
            tile = tk.Frame(page, bg="#ffffff", highlightbackground="#d8c4ac",
                            highlightthickness=2)
            tile.place(x=x, y=337, width=235, height=130)
            tk.Label(tile, text=title, bg="#ffffff", fg="#8b705a",
                     font=("Helvetica", 13, "bold")).place(x=8, y=14, width=215, height=28)
            tk.Label(tile, text=str(value), bg="#ffffff", fg="#27575b",
                     font=("Helvetica", 34, "bold")).place(x=8, y=50, width=215, height=62)
        tk.Label(page, text="Press SPACE to play again", bg="#fff8ee", fg="#604127",
                 font=("Helvetica", 19, "bold")).place(x=150, y=510, width=600, height=44)
        tk.Label(page, text="Q: QUIT", bg="#fff8ee", fg="#8b705a",
                 font=("Helvetica", 12)).place(x=200, y=573, width=500, height=28)
        page.lift()
        page.focus_set()
        self.root.update_idletasks()

    def update(self, dt):
        moving_left = "left" in self.keys or "a" in self.keys
        moving_right = "right" in self.keys or "d" in self.keys
        direction = int(moving_right) - int(moving_left)
        self.cat_x = max(80, min(WIDTH - 80, self.cat_x + direction * CAT_SPEED * dt))
        self.canvas.coords(self.cat, self.cat_x, GROUND)
        self.spawn_clock -= dt
        if self.spawn_clock <= 0:
            self.spwanfish()
            self.spawn_clock = max(1.0, 2.3 - self.points * 0.035)
        catch_y = GROUND - 104
        for fish in self.fishes[:]:
            old_y = fish["y"]
            fish["y"] += fish["speed"] * dt
            self.canvas.coords(fish["id"], fish["x"], fish["y"])
            if (old_y <= catch_y and fish["y"] >= GROUND - 185
                    and abs(fish["x"] - self.cat_x) <= 58):
                self.yummy(fish)
            elif fish["y"] >= GROUND - 10:
                self.state = "transition"
                self.keys.clear()
                self.audio.stopmusic()
                self.audio.playsfx("miss.wav", self.doji)
                break

    def tick(self):
        now = time.perf_counter()
        dt = min(now - self.last_time, 0.05)
        self.last_time = now
        if self.state == "playing":
            self.update(dt)
        for effect in self.yummy_popups[:]:
            effect["life"] -= dt
            self.canvas.move(effect["id"], 0, -45 * dt)
            if effect["life"] <= 0:
                self.canvas.delete(effect["id"])
                self.yummy_popups.remove(effect)
        self.root.after(16, self.tick)


if __name__ == "__main__":
    window = tk.Tk()
    CatFishGame(window)
    window.mainloop()
