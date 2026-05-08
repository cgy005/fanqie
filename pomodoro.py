import tkinter as tk
from tkinter import ttk
import time
import threading
import winsound
from datetime import datetime, timedelta

POMO_TIME = 25 * 60
SHORT_BREAK = 5 * 60
LONG_BREAK = 15 * 60
CYCLES_BEFORE_LONG = 4

THEME = {
    "bg": "#2b2b2b",
    "fg": "#ffffff",
    "accent": "#e34c4c",
    "accent2": "#4caf50",
    "accent3": "#2196f3",
    "gray": "#3c3c3c",
    "light_gray": "#666666",
}


class PomodoroTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("360x520")
        self.root.resizable(False, False)
        self.root.configure(bg=THEME["bg"])

        self.root.bind("<space>", lambda e: self.toggle())
        self.root.bind("<r>", lambda e: self.reset())
        self.root.bind("<Escape>", lambda e: self.root.quit())

        self.state = "pomo"
        self.time_left = POMO_TIME
        self.running = False
        self.paused = False
        self.completed = 0
        self.timer_id = None
        self.start_time = None

        self._build_ui()

    def _build_ui(self):
        # session counter
        self.label_counter = tk.Label(
            self.root,
            text="🍅 0 / 4",
            font=("Segoe UI", 12),
            bg=THEME["bg"],
            fg=THEME["light_gray"],
        )
        self.label_counter.pack(pady=(24, 0))

        # state label
        self.label_state = tk.Label(
            self.root,
            text="专注时间",
            font=("Segoe UI", 14, "bold"),
            bg=THEME["bg"],
            fg=THEME["accent"],
        )
        self.label_state.pack(pady=(4, 0))

        # canvas for circular timer
        self.canvas_size = 260
        self.canvas = tk.Canvas(
            self.root,
            width=self.canvas_size,
            height=self.canvas_size,
            bg=THEME["bg"],
            highlightthickness=0,
        )
        self.canvas.pack(pady=(16, 0))

        cx = cy = self.canvas_size // 2
        r = 110
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=THEME["gray"], width=8)
        self.arc = self.canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=90, extent=0,
            outline="", fill="",
            width=8, style="arc",
        )

        self.label_time = self.canvas.create_text(
            cx, cy - 12,
            text="25:00",
            font=("Segoe UI", 44, "bold"),
            fill=THEME["fg"],
        )
        self.label_sub = self.canvas.create_text(
            cx, cy + 32,
            text="专注工作中",
            font=("Segoe UI", 13),
            fill=THEME["light_gray"],
        )

        # buttons frame
        btn_frame = tk.Frame(self.root, bg=THEME["bg"])
        btn_frame.pack(pady=(4, 0))

        self.btn_start = self._make_btn(btn_frame, "开始", THEME["accent"], self.toggle, 0, 0)
        self.btn_pause = self._make_btn(btn_frame, "暂停", THEME["accent2"], self.pause, 0, 1, state="disabled")
        self.btn_reset = self._make_btn(btn_frame, "重置", THEME["accent3"], self.reset, 0, 2)

        # mode switch
        mode_frame = tk.Frame(self.root, bg=THEME["bg"])
        mode_frame.pack(pady=(16, 0))

        self._make_btn(mode_frame, "专注", THEME["accent"], lambda: self.switch_mode("pomo"), 0, 0, w=10)
        self._make_btn(mode_frame, "短休", THEME["accent2"], lambda: self.switch_mode("short"), 0, 1, w=10)
        self._make_btn(mode_frame, "长休", THEME["accent3"], lambda: self.switch_mode("long"), 0, 2, w=10)

        # shortcut hints
        tk.Label(
            self.root,
            text="空格=开始/暂停  R=重置  Esc=退出",
            font=("Segoe UI", 9),
            bg=THEME["bg"],
            fg=THEME["light_gray"],
        ).pack(pady=(12, 0))

        # progress bar
        self.progress = ttk.Progressbar(
            self.root,
            length=280,
            mode="determinate",
            style="TProgressbar",
        )
        self.progress.pack(pady=(8, 0))

        # ttk style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TProgressbar",
            background=THEME["accent"],
            troughcolor=THEME["gray"],
            bordercolor=THEME["gray"],
            lightcolor=THEME["accent"],
            darkcolor=THEME["accent"],
        )

    def _make_btn(self, parent, text, color, cmd, r, c, w=8, state="normal"):
        btn = tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 11, "bold"),
            bg=color,
            fg="white",
            activebackground=color,
            activeforeground="white",
            relief="flat",
            padx=12,
            width=w,
            cursor="hand2",
            command=cmd,
            state=state,
        )
        btn.grid(row=r, column=c, padx=4, pady=4)
        return btn

    def _format_time(self, s):
        m, s = divmod(int(s), 60)
        return f"{m:02d}:{s:02d}"

    def toggle(self):
        if not self.running:
            self.start()
        else:
            self.pause()

    def start(self):
        if self.paused:
            self.paused = False
        else:
            self.start_time = time.time()
        self.running = True
        self.btn_start.config(state="disabled")
        self.btn_pause.config(state="normal")
        self._tick()

    def pause(self):
        if self.running and not self.paused:
            self.paused = True
            if self.timer_id:
                self.root.after_cancel(self.timer_id)
                self.timer_id = None
            self.btn_start.config(state="normal")
            self.btn_pause.config(state="disabled")

    def reset(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.running = False
        self.paused = False
        self.btn_start.config(state="normal")
        self.btn_pause.config(state="disabled")
        self.time_left = self._get_mode_time()
        self._update_display()

    def _get_mode_time(self):
        return {"pomo": POMO_TIME, "short": SHORT_BREAK, "long": LONG_BREAK}[self.state]

    def _tick(self):
        if self.paused or not self.running:
            return

        elapsed = time.time() - self.start_time
        total = self._get_mode_time()
        self.time_left = max(0, total - elapsed)

        self._update_display()

        if self.time_left <= 0:
            self._complete()
            return

        self.timer_id = self.root.after(200, self._tick)

    def _update_display(self):
        total = self._get_mode_time()
        elapsed = total - self.time_left
        pct = (elapsed / total) * 100 if total > 0 else 0

        self.canvas.itemconfig(self.label_time, text=self._format_time(self.time_left))

        # update arc
        extent = -(self.time_left / total) * 360 if total > 0 else 0
        self.canvas.itemconfig(self.arc, extent=extent)

        color = THEME["accent"] if self.state == "pomo" else (
            THEME["accent2"] if self.state == "short" else THEME["accent3"]
        )
        self.canvas.itemconfig(self.arc, outline=color)

        self.progress["value"] = pct

    def _complete(self):
        self.running = False
        self.btn_start.config(state="normal")
        self.btn_pause.config(state="disabled")

        if self.state == "pomo":
            self.completed += 1
            self.label_counter.config(text=f"🍅 {self.completed} / 4")
            # ding sound
            for _ in range(3):
                winsound.Beep(880, 300)
                time.sleep(0.15)
            self.label_state.config(text="时间到！休息一下吧")
            self.canvas.itemconfig(self.label_sub, text="已完成一个番茄 🎉")
            # auto switch to break
            if self.completed % CYCLES_BEFORE_LONG == 0:
                self.switch_mode("long")
            else:
                self.switch_mode("short")
        else:
            for _ in range(2):
                winsound.Beep(660, 200)
                time.sleep(0.1)
            winsound.Beep(880, 400)
            self.label_state.config(text="休息结束！继续专注")
            self.canvas.itemconfig(self.label_sub, text="开始下一个番茄 💪")
            self.switch_mode("pomo")

    def switch_mode(self, mode):
        if self.running:
            self.reset()
        self.state = mode

        names = {"pomo": "专注时间", "short": "短休息", "long": "长休息"}
        colors = {"pomo": THEME["accent"], "short": THEME["accent2"], "long": THEME["accent3"]}
        subs = {"pomo": "保持专注，一次只做一件事", "short": "起来走走，放松眼睛", "long": "好好休息，15分钟后继续"}

        self.label_state.config(text=names[mode], fg=colors[mode])
        self.canvas.itemconfig(self.label_sub, text=subs[mode])
        self.time_left = self._get_mode_time()
        self._update_display()


if __name__ == "__main__":
    root = tk.Tk()
    app = PomodoroTimer(root)
    root.mainloop()
