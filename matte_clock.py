import tkinter as tk
import calendar
from datetime import datetime
import urllib.request
import json
import threading
import time
import ctypes
import os
import winsound

# Enable High-DPI crisp rendering on 27" monitors in Windows 11
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# --- BASE MATTE EYE-CARE PALETTE ---
BG_MATTE = "#18191C"        # Deep matte charcoal surface (zero glare)
BORDER_SUBTLE = "#24262B"   # 1px flat edge definition
SEG_OFF = "#202226"         # Barely visible unlit segment ghosting
TODAY_BG = "#2A2E37"        # Matte highlight for today's date in Calendar

# Base colors before brightness scaling (RGB tuples)
BASE_SEG_ON = (212, 216, 223)     # #D4D8DF cooling soft matte white
BASE_TEXT_MUTED = (144, 150, 162) # #9096A2 secondary info (Date, Temp, Humidity)
BASE_BTN_STEALTH = (62, 66, 74)   # Subtle corner buttons
BASE_BTN_HOVER = (135, 142, 156)  # Hover highlight

# Brightness presets (percentage of matte intensity)
BRIGHTNESS_LEVELS = [
    ("100% — Normal Matte", 1.00),
    ("75% — Soft Matte", 0.75),
    ("50% — Low Dimmed", 0.52),
    ("30% — Very Dull", 0.34),
    ("18% — Ultra Dull (Night)", 0.20)
]

# Size presets (maintains clean 4:3 aspect ratio based on 400x300)
SIZE_PRESETS = [
    ("Mini (260 x 195)", 260, 195),
    ("Small (320 x 240)", 320, 240),
    ("Standard (400 x 300)", 400, 300),
    ("Medium-Large (480 x 360)", 480, 360),
    ("Large (560 x 420)", 560, 420),
    ("Extra Large (680 x 510)", 680, 510)
]

CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".matte_clock_config.json")

# --- 7-SEGMENT GEOMETRY MAP ---
DIGIT_SEGMENTS = {
    '0': ('A', 'B', 'C', 'D', 'E', 'F'),
    '1': ('B', 'C'),
    '2': ('A', 'B', 'G', 'E', 'D'),
    '3': ('A', 'B', 'G', 'C', 'D'),
    '4': ('F', 'G', 'B', 'C'),
    '5': ('A', 'F', 'G', 'C', 'D'),
    '6': ('A', 'F', 'G', 'E', 'C', 'D'),
    '7': ('A', 'B', 'C'),
    '8': ('A', 'B', 'C', 'D', 'E', 'F', 'G'),
    '9': ('A', 'B', 'C', 'D', 'F', 'G'),
    ' ': ()
}


def blend_hex(rgb, factor, bg_rgb=(24, 25, 28)):
    """Blends a foreground RGB tuple toward the matte background by factor (0.15 - 1.0)."""
    r = int(bg_rgb[0] + (rgb[0] - bg_rgb[0]) * factor)
    g = int(bg_rgb[1] + (rgb[1] - bg_rgb[1]) * factor)
    b = int(bg_rgb[2] + (rgb[2] - bg_rgb[2]) * factor)
    return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, b)):02x}"


class MatteDesktopClock:
    def __init__(self, root):
        self.root = root
        self.root.title("Matte Desktop Clock")

        # Load saved settings
        cfg = self.load_config()
        self.win_w = cfg.get("width", 400)
        self.win_h = cfg.get("height", 300)
        start_x = cfg.get("x", 100)
        start_y = cfg.get("y", 100)
        self.always_on_top = cfg.get("topmost", False)
        self.brightness = cfg.get("brightness", 1.00)
        self.alarm_time = cfg.get("alarm_time", "07:00")
        self.alarm_enabled = cfg.get("alarm_enabled", False)

        # Alarm runtime state
        self.alarm_ringing = False
        self.alarm_last_triggered_min = ""
        self.alarm_flash_state = False

        # Compute dynamic colors based on brightness
        self.update_palette()

        self.root.geometry(f"{self.win_w}x{self.win_h}+{start_x}+{start_y}")
        self.root.configure(bg=BORDER_SUBTLE)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", self.always_on_top)

        # Weather state for Delhi
        self.temp_str = "--°C"
        self.hum_str = "--%"

        # Calendar navigation state
        now = datetime.now()
        self.cal_year = now.year
        self.cal_month = now.month
        self.current_view = "clock"  # "clock", "calendar", or "alarm"

        # Inner matte container (1px flat border)
        self.main_frame = tk.Frame(self.root, bg=BG_MATTE)
        self.main_frame.pack(fill="both", expand=True, padx=1, pady=1)
        self.main_frame.pack_propagate(False)

        # Views
        self.clock_frame = tk.Frame(self.main_frame, bg=BG_MATTE)
        self.cal_frame = tk.Frame(self.main_frame, bg=BG_MATTE)
        self.alarm_frame = tk.Frame(self.main_frame, bg=BG_MATTE)

        self.setup_clock_view()
        self.setup_calendar_view()
        self.setup_alarm_view()
        self.clock_frame.pack(fill="both", expand=True)

        # Bottom-right tiny stealth buttons: [ALM]  [DIM]  [CAL]
        self.btn_bar = tk.Frame(self.main_frame, bg=BG_MATTE)
        self.btn_bar.place(relx=1.0, rely=1.0, x=-6, y=-4, anchor="se")

        self.alm_btn = tk.Label(
            self.btn_bar, text="ALM", font=("Segoe UI", 7, "bold"),
            fg=self.col_btn, bg=BG_MATTE, cursor="hand2", padx=4, pady=2
        )
        self.alm_btn.pack(side="left")
        self.alm_btn.bind("<Button-1>", self.toggle_alarm_view)
        self.alm_btn.bind("<Enter>", lambda e: self.alm_btn.config(fg=self.col_hover))
        self.alm_btn.bind("<Leave>", lambda e: self.alm_btn.config(fg=self.col_btn))

        self.dim_btn = tk.Label(
            self.btn_bar, text="DIM", font=("Segoe UI", 7, "bold"),
            fg=self.col_btn, bg=BG_MATTE, cursor="hand2", padx=4, pady=2
        )
        self.dim_btn.pack(side="left")
        self.dim_btn.bind("<Button-1>", self.cycle_brightness)
        self.dim_btn.bind("<Enter>", lambda e: self.dim_btn.config(fg=self.col_hover))
        self.dim_btn.bind("<Leave>", lambda e: self.dim_btn.config(fg=self.col_btn))

        self.toggle_btn = tk.Label(
            self.btn_bar, text="CAL", font=("Segoe UI", 7, "bold"),
            fg=self.col_btn, bg=BG_MATTE, cursor="hand2", padx=4, pady=2
        )
        self.toggle_btn.pack(side="left")
        self.toggle_btn.bind("<Button-1>", self.toggle_cal_view)
        self.toggle_btn.bind("<Enter>", lambda e: self.toggle_btn.config(fg=self.col_hover))
        self.toggle_btn.bind("<Leave>", lambda e: self.toggle_btn.config(fg=self.col_btn))

        # Tiny stealth resize grip in bottom-left corner
        self.resize_grip = tk.Label(
            self.main_frame, text="⋰", font=("Segoe UI", 8),
            fg=self.col_btn, bg=BG_MATTE, cursor="size_nw_se", padx=4, pady=1
        )
        self.resize_grip.place(relx=0.0, rely=1.0, x=4, y=-3, anchor="sw")
        self.resize_grip.bind("<ButtonPress-1>", self.start_resize)
        self.resize_grip.bind("<B1-Motion>", self.do_resize)
        self.resize_grip.bind("<ButtonRelease-1>", lambda e: self.save_config())

        # Smooth Window Dragging, Mouse Wheel Controls & Context Menu
        self.bind_drag(self.main_frame)
        self.root.bind("<MouseWheel>", self.on_mousewheel)
        self.setup_context_menu()

        # Start loops
        self.refresh_clock_now()
        self.schedule_tick()
        threading.Thread(target=self.weather_loop, daemon=True).start()

    # ==================== PALETTE & BRIGHTNESS ====================
    def update_palette(self):
        f = max(0.15, min(1.0, self.brightness))
        self.col_seg_on = blend_hex(BASE_SEG_ON, f)
        self.col_muted = blend_hex(BASE_TEXT_MUTED, f)
        self.col_btn = blend_hex(BASE_BTN_STEALTH, max(0.35, f))
        self.col_hover = blend_hex(BASE_BTN_HOVER, max(0.45, f))

    def set_brightness(self, val):
        self.brightness = round(max(0.15, min(1.0, val)), 2)
        self.update_palette()
        self.alm_btn.config(fg=self.col_btn)
        self.dim_btn.config(fg=self.col_btn)
        self.toggle_btn.config(fg=self.col_btn)
        self.resize_grip.config(fg=self.col_btn)
        if self.current_view == "calendar":
            self.render_calendar()
        elif self.current_view == "alarm":
            self.refresh_alarm_ui()
        else:
            self.refresh_clock_now()
        self.save_config()

    def cycle_brightness(self, event=None):
        """Cycles through the 5 brightness presets on clicking DIM."""
        presets = [p[1] for p in BRIGHTNESS_LEVELS]
        # Find next lower brightness or wrap back to 1.0
        for p in presets:
            if p < self.brightness - 0.05:
                self.set_brightness(p)
                return
        self.set_brightness(1.00)

    def on_mousewheel(self, event):
        """Ctrl+Scroll changes brightness; Shift+Scroll changes window size."""
        delta = 1 if event.delta > 0 else -1
        if event.state & 0x0004:  # Ctrl held -> Brightness
            self.set_brightness(self.brightness + (delta * 0.08))
        elif event.state & 0x0001:  # Shift held -> Size
            new_w = max(240, min(800, self.win_w + (delta * 28)))
            new_h = int(new_w * 0.75)
            self.set_size(new_w, new_h)

    # ==================== CONFIG & DRAGGING / RESIZING ====================
    def load_config(self):
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def save_config(self):
        try:
            data = {
                "x": self.root.winfo_x(),
                "y": self.root.winfo_y(),
                "width": self.win_w,
                "height": self.win_h,
                "topmost": self.always_on_top,
                "brightness": self.brightness,
                "alarm_time": self.alarm_time,
                "alarm_enabled": self.alarm_enabled
            }
            with open(CONFIG_FILE, "w") as f:
                json.dump(data, f)
        except Exception:
            pass

    def bind_drag(self, widget):
        widget.bind("<ButtonPress-1>", self.start_move)
        widget.bind("<B1-Motion>", self.do_move)
        widget.bind("<ButtonRelease-1>", lambda e: self.save_config())
        widget.bind("<Button-3>", self.show_context_menu)

    def start_move(self, event):
        if self.alarm_ringing:
            self.stop_alarm_ringing()
        self._offset_x = event.x_root - self.root.winfo_x()
        self._offset_y = event.y_root - self.root.winfo_y()

    def do_move(self, event):
        x = event.x_root - self._offset_x
        y = event.y_root - self._offset_y
        self.root.geometry(f"{self.win_w}x{self.win_h}+{x}+{y}")

    def start_resize(self, event):
        self._resize_start_x = event.x_root
        self._resize_start_w = self.win_w
        self._resize_right_edge = self.root.winfo_x() + self.win_w

    def do_resize(self, event):
        # Dragging bottom-left corner adjusts width and maintains 4:3 aspect ratio
        dx = self._resize_start_x - event.x_root
        new_w = max(240, min(800, self._resize_start_w + dx))
        new_h = int(new_w * 0.75)
        new_x = self._resize_right_edge - new_w
        self.win_w, self.win_h = new_w, new_h
        self.root.geometry(f"{self.win_w}x{self.win_h}+{new_x}+{self.root.winfo_y()}")
        if self.current_view == "clock":
            self.refresh_clock_now()

    def set_size(self, w, h):
        self.win_w, self.win_h = w, h
        self.root.geometry(f"{self.win_w}x{self.win_h}+{self.root.winfo_x()}+{self.root.winfo_y()}")
        if self.current_view == "clock":
            self.refresh_clock_now()
        elif self.current_view == "calendar":
            self.render_calendar()
        elif self.current_view == "alarm":
            self.refresh_alarm_ui()
        self.save_config()

    # ==================== RIGHT-CLICK CONTEXT MENU ====================
    def setup_context_menu(self):
        self.menu = tk.Menu(
            self.root, tearoff=0, bg="#25272C", fg="#D4D8DF",
            activebackground="#383B42", activeforeground="#FFFFFF", bd=0
        )

        # Brightness Submenu
        self.bright_menu = tk.Menu(
            self.menu, tearoff=0, bg="#25272C", fg="#D4D8DF",
            activebackground="#383B42", activeforeground="#FFFFFF", bd=0
        )
        for label, val in BRIGHTNESS_LEVELS:
            self.bright_menu.add_command(
                label=label, command=lambda v=val: self.set_brightness(v)
            )
        self.menu.add_cascade(label="Brightness (Matte Dimmer)", menu=self.bright_menu)

        # Size Submenu
        self.size_menu = tk.Menu(
            self.menu, tearoff=0, bg="#25272C", fg="#D4D8DF",
            activebackground="#383B42", activeforeground="#FFFFFF", bd=0
        )
        for label, w, h in SIZE_PRESETS:
            self.size_menu.add_command(
                label=label, command=lambda mw=w, mh=h: self.set_size(mw, mh)
            )
        self.menu.add_cascade(label="Clock Size", menu=self.size_menu)

        self.menu.add_command(label="Set / Toggle Alarm", command=self.toggle_alarm_view)
        self.menu.add_command(label="Toggle Calendar / Clock", command=self.toggle_cal_view)
        self.menu.add_separator()
        self.menu.add_command(label="Toggle Always on Top", command=self.toggle_topmost)
        self.menu.add_command(label="Refresh Delhi Weather", command=self.manual_weather_refresh)
        self.menu.add_separator()
        self.menu.add_command(label="Close Clock", command=self.close_app)

    def show_context_menu(self, event):
        self.menu.tk_popup(event.x_root, event.y_root)

    def toggle_topmost(self):
        self.always_on_top = not self.always_on_top
        self.root.attributes("-topmost", self.always_on_top)
        self.save_config()

    def close_app(self):
        self.alarm_ringing = False
        self.save_config()
        self.root.destroy()

    # ==================== CLOCK VIEW (PROPORTIONAL SCALING) ====================
    def setup_clock_view(self):
        self.canvas = tk.Canvas(
            self.clock_frame, bg=BG_MATTE, highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)
        self.bind_drag(self.canvas)

    def draw_7seg_digit(self, x, y, w, h, t, char, active_color):
        """Draws a single bevelled 7-segment LED digit scaled to current size."""
        active = DIGIT_SEGMENTS.get(char, ())
        g = max(1.5, w * 0.035)
        hw = h / 2.0

        segs = {
            'A': [x+g, y, x+w-g, y, x+w-t-g, y+t, x+t+g, y+t],
            'B': [x+w, y+g, x+w, y+hw-g, x+w-t/2, y+hw-g, x+w-t, y+hw-t/2-g, x+w-t, y+t+g],
            'C': [x+w, y+hw+g, x+w, y+h-g, x+w-t, y+h-t-g, x+w-t, y+hw+t/2+g, x+w-t/2, y+hw+g],
            'D': [x+t+g, y+h-t, x+w-t-g, y+h-t, x+w-g, y+h, x+g, y+h],
            'E': [x, y+hw+g, x+t/2, y+hw+g, x+t, y+hw+t/2+g, x+t, y+h-t-g, x, y+h-g],
            'F': [x, y+g, x+t, y+t+g, x+t, y+hw-t/2-g, x+t/2, y+hw-g, x, y+hw-g],
            'G': [x+t/2+g, y+hw, x+t+g, y+hw-t/2, x+w-t-g, y+hw-t/2,
                  x+w-t/2-g, y+hw, x+w-t-g, y+hw+t/2, x+t+g, y+hw+t/2]
        }

        for s_name, coords in segs.items():
            color = active_color if s_name in active else SEG_OFF
            self.canvas.create_polygon(coords, fill=color, outline="")

    def refresh_clock_now(self):
        if self.current_view != "clock":
            return

        now = datetime.now()
        self.canvas.delete("all")

        # Scale factor relative to 400x300 reference design
        sx = self.win_w / 400.0
        sy = self.win_h / 300.0
        s = min(sx, sy)

        hour_12 = now.strftime("%I")
        minute = now.strftime("%M")
        ampm = now.strftime("%p")
        day_abbr = now.strftime("%a").upper()
        full_date = now.strftime("%d %b %Y")

        # If alarm is ringing, gently pulse digit brightness
        seg_color = self.col_seg_on
        if self.alarm_ringing:
            self.alarm_flash_state = not self.alarm_flash_state
            seg_color = "#FFB74D" if self.alarm_flash_state else self.col_seg_on

        # 1. Day indicator ("MON") in top-left above first digit
        self.canvas.create_text(
            52 * sx, 50 * sy, text=day_abbr,
            font=("Segoe UI", max(8, int(12 * s)), "bold"),
            fill=seg_color, anchor="w"
        )

        # 2. Small subtle Alarm active indicator in top-right (if enabled)
        if self.alarm_enabled:
            alm_txt = f"🔔 {self.alarm_time}" if not self.alarm_ringing else "🔔 ALARM — CLICK TO STOP"
            self.canvas.create_text(
                342 * sx, 50 * sy, text=alm_txt,
                font=("Segoe UI", max(7, int(9 * s)), "bold" if self.alarm_ringing else "normal"),
                fill="#FFB74D" if self.alarm_ringing else self.col_muted, anchor="e"
            )

        # 3. AM/PM indicator on lower-left beside first digit
        self.canvas.create_text(
            22 * sx, 165 * sy, text=ampm,
            font=("Segoe UI", max(7, int(11 * s)), "bold"),
            fill=seg_color, anchor="w"
        )

        # 4. 7-Segment Digits (4 digits + STEADY NON-BLINKING center colon)
        dw = 58 * sx
        dh = 116 * sy
        dt = max(5, 12 * s)
        y_top = 72 * sy
        x_positions = [54 * sx, 124 * sx, 214 * sx, 284 * sx]
        digits = [hour_12[0], hour_12[1], minute[0], minute[1]]

        for idx, d_char in enumerate(digits):
            self.draw_7seg_digit(x_positions[idx], y_top, dw, dh, dt, d_char, seg_color)

        # Steady center colon dots (never blinks)
        dot_r = max(3, 6 * s)
        cx = 199 * sx
        cy1 = 114 * sy
        cy2 = 152 * sy
        self.canvas.create_oval(cx - dot_r, cy1 - dot_r, cx + dot_r, cy1 + dot_r, fill=seg_color, outline="")
        self.canvas.create_oval(cx - dot_r, cy2 - dot_r, cx + dot_r, cy2 + dot_r, fill=seg_color, outline="")

        # 5. Bottom Matte Bar: Date | Delhi Temp & Humidity
        info_line = f"{full_date}    •    Delhi  {self.temp_str}   💧 {self.hum_str}"
        self.canvas.create_text(
            200 * sx, 242 * sy, text=info_line,
            font=("Segoe UI", max(8, int(11 * s))),
            fill=self.col_muted, anchor="center"
        )

    def schedule_tick(self):
        now = datetime.now()
        cur_hm = now.strftime("%H:%M")

        # Check alarm trigger (24-hour HH:MM match)
        if self.alarm_enabled and not self.alarm_ringing:
            if cur_hm == self.alarm_time and self.alarm_last_triggered_min != cur_hm:
                self.alarm_last_triggered_min = cur_hm
                self.start_alarm_ringing()

        self.refresh_clock_now()
        self.root.after(1000, self.schedule_tick)

    # ==================== ALARM SYSTEM ====================
    def setup_alarm_view(self):
        self.alm_container = tk.Frame(self.alarm_frame, bg=BG_MATTE)
        self.alm_container.place(relx=0.5, rely=0.46, anchor="center")
        self.bind_drag(self.alarm_frame)
        self.bind_drag(self.alm_container)

        self.alm_title = tk.Label(
            self.alm_container, text="DAILY ALARM (24-HR)",
            font=("Segoe UI", 11, "bold"), fg=self.col_muted, bg=BG_MATTE
        )
        self.alm_title.pack(pady=(0, 12))
        self.bind_drag(self.alm_title)

        # Hour : Minute adjuster row
        time_row = tk.Frame(self.alm_container, bg=BG_MATTE)
        time_row.pack(pady=4)

        # Hour controls
        h_col = tk.Frame(time_row, bg=BG_MATTE)
        h_col.pack(side="left", padx=10)
        tk.Label(
            h_col, text="▲", font=("Segoe UI", 11), fg=self.col_muted,
            bg=BG_MATTE, cursor="hand2"
        ).pack()
        h_col.winfo_children()[-1].bind("<Button-1>", lambda e: self.adjust_alarm(1, 0))

        self.alm_hr_lbl = tk.Label(
            h_col, text="07", font=("Segoe UI", 26, "bold"),
            fg=self.col_seg_on, bg=BG_MATTE
        )
        self.alm_hr_lbl.pack()

        tk.Label(
            h_col, text="▼", font=("Segoe UI", 11), fg=self.col_muted,
            bg=BG_MATTE, cursor="hand2"
        ).pack()
        h_col.winfo_children()[-1].bind("<Button-1>", lambda e: self.adjust_alarm(-1, 0))

        tk.Label(
            time_row, text=":", font=("Segoe UI", 24, "bold"),
            fg=self.col_seg_on, bg=BG_MATTE
        ).pack(side="left")

        # Minute controls
        m_col = tk.Frame(time_row, bg=BG_MATTE)
        m_col.pack(side="left", padx=10)
        tk.Label(
            m_col, text="▲", font=("Segoe UI", 11), fg=self.col_muted,
            bg=BG_MATTE, cursor="hand2"
        ).pack()
        m_col.winfo_children()[-1].bind("<Button-1>", lambda e: self.adjust_alarm(0, 5))

        self.alm_min_lbl = tk.Label(
            m_col, text="00", font=("Segoe UI", 26, "bold"),
            fg=self.col_seg_on, bg=BG_MATTE
        )
        self.alm_min_lbl.pack()

        tk.Label(
            m_col, text="▼", font=("Segoe UI", 11), fg=self.col_muted,
            bg=BG_MATTE, cursor="hand2"
        ).pack()
        m_col.winfo_children()[-1].bind("<Button-1>", lambda e: self.adjust_alarm(0, -1))

        # Enable / Disable button
        self.alm_status_btn = tk.Label(
            self.alm_container, text="ALARM: OFF",
            font=("Segoe UI", 10, "bold"),
            fg=self.col_seg_on, bg=TODAY_BG,
            cursor="hand2", padx=16, pady=6
        )
        self.alm_status_btn.pack(pady=(16, 4))
        self.alm_status_btn.bind("<Button-1>", self.toggle_alarm_enabled)

    def refresh_alarm_ui(self):
        parts = self.alarm_time.split(":")
        hr = parts[0] if len(parts) == 2 else "07"
        mn = parts[1] if len(parts) == 2 else "00"
        self.alm_hr_lbl.config(text=hr, fg=self.col_seg_on)
        self.alm_min_lbl.config(text=mn, fg=self.col_seg_on)
        self.alm_title.config(fg=self.col_muted)
        if self.alarm_enabled:
            self.alm_status_btn.config(text="🔔 ALARM: ON (Click to Turn Off)", fg="#A3BE8C")
        else:
            self.alm_status_btn.config(text="ALARM: OFF (Click to Turn On)", fg=self.col_muted)

    def adjust_alarm(self, d_hr, d_min):
        parts = self.alarm_time.split(":")
        hr = (int(parts[0]) + d_hr) % 24
        mn = (int(parts[1]) + d_min) % 60
        self.alarm_time = f"{hr:02d}:{mn:02d}"
        self.alarm_enabled = True
        self.refresh_alarm_ui()
        self.save_config()

    def toggle_alarm_enabled(self, event=None):
        self.alarm_enabled = not self.alarm_enabled
        self.stop_alarm_ringing()
        self.refresh_alarm_ui()
        self.save_config()

    def start_alarm_ringing(self):
        self.alarm_ringing = True
        if self.current_view != "clock":
            self.show_clock_view()
        threading.Thread(target=self.alarm_beep_loop, daemon=True).start()

    def stop_alarm_ringing(self):
        self.alarm_ringing = False
        self.refresh_clock_now()

    def alarm_beep_loop(self):
        """Plays a gentle chime for up to 60 seconds or until user clicks the clock."""
        start_t = time.time()
        while self.alarm_ringing and (time.time() - start_t < 60):
            try:
                winsound.Beep(784, 220)
                time.sleep(0.15)
                winsound.Beep(987, 280)
            except Exception:
                pass
            time.sleep(1.2)
        self.alarm_ringing = False

    # ==================== CALENDAR VIEW ====================
    def setup_calendar_view(self):
        header = tk.Frame(self.cal_frame, bg=BG_MATTE)
        header.pack(fill="x", padx=24, pady=(18, 8))
        self.bind_drag(header)

        prev_btn = tk.Label(
            header, text="‹", font=("Segoe UI", 16),
            fg=self.col_muted, bg=BG_MATTE, cursor="hand2", padx=8
        )
        prev_btn.pack(side="left")
        prev_btn.bind("<Button-1>", lambda e: self.change_month(-1))

        self.cal_title = tk.Label(
            header, text="", font=("Segoe UI", 12, "bold"),
            fg=self.col_seg_on, bg=BG_MATTE
        )
        self.cal_title.pack(side="left", expand=True)
        self.bind_drag(self.cal_title)

        next_btn = tk.Label(
            header, text="›", font=("Segoe UI", 16),
            fg=self.col_muted, bg=BG_MATTE, cursor="hand2", padx=8
        )
        next_btn.pack(side="right")
        next_btn.bind("<Button-1>", lambda e: self.change_month(1))

        self.grid_frame = tk.Frame(self.cal_frame, bg=BG_MATTE)
        self.grid_frame.pack(fill="both", expand=True, padx=24, pady=(0, 26))
        self.bind_drag(self.grid_frame)

    def render_calendar(self):
        for widget in self.grid_frame.winfo_children():
            widget.destroy()

        s = min(self.win_w / 400.0, self.win_h / 300.0)
        font_hdr = max(8, int(9 * s))
        font_day = max(8, int(10 * s))

        month_name = calendar.month_name[self.cal_month]
        self.cal_title.config(
            text=f"{month_name} {self.cal_year}",
            fg=self.col_seg_on,
            font=("Segoe UI", max(10, int(13 * s)), "bold")
        )

        days = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
        for col, d_name in enumerate(days):
            lbl = tk.Label(
                self.grid_frame, text=d_name,
                font=("Segoe UI", font_hdr, "bold"),
                fg=self.col_muted, bg=BG_MATTE, width=4, pady=2
            )
            lbl.grid(row=0, column=col, sticky="nsew")
            self.bind_drag(lbl)

        cal_matrix = calendar.monthcalendar(self.cal_year, self.cal_month)
        now = datetime.now()

        for r_idx, week in enumerate(cal_matrix, start=1):
            for c_idx, day in enumerate(week):
                if day == 0:
                    lbl = tk.Label(self.grid_frame, text="", bg=BG_MATTE, width=4, pady=2)
                else:
                    is_today = (
                        day == now.day and
                        self.cal_month == now.month and
                        self.cal_year == now.year
                    )
                    lbl = tk.Label(
                        self.grid_frame,
                        text=str(day),
                        font=("Segoe UI", font_day, "bold" if is_today else "normal"),
                        fg=self.col_seg_on if is_today else self.col_muted,
                        bg=TODAY_BG if is_today else BG_MATTE,
                        width=4, pady=2
                    )
                lbl.grid(row=r_idx, column=c_idx, padx=1, pady=1, sticky="nsew")
                self.bind_drag(lbl)

        for i in range(7):
            self.grid_frame.columnconfigure(i, weight=1)

    def change_month(self, delta):
        self.cal_month += delta
        if self.cal_month > 12:
            self.cal_month = 1
            self.cal_year += 1
        elif self.cal_month < 1:
            self.cal_month = 12
            self.cal_year -= 1
        self.render_calendar()

    # ==================== VIEW SWITCHING ====================
    def show_clock_view(self):
        self.cal_frame.pack_forget()
        self.alarm_frame.pack_forget()
        self.clock_frame.pack(fill="both", expand=True)
        self.toggle_btn.config(text="CAL")
        self.alm_btn.config(text="ALM")
        self.btn_bar.lift()
        self.resize_grip.lift()
        self.current_view = "clock"
        self.refresh_clock_now()

    def toggle_cal_view(self, event=None):
        if self.current_view != "calendar":
            self.clock_frame.pack_forget()
            self.alarm_frame.pack_forget()
            now = datetime.now()
            self.cal_year, self.cal_month = now.year, now.month
            self.render_calendar()
            self.cal_frame.pack(fill="both", expand=True)
            self.toggle_btn.config(text="CLK")
            self.alm_btn.config(text="ALM")
            self.btn_bar.lift()
            self.resize_grip.lift()
            self.current_view = "calendar"
        else:
            self.show_clock_view()

    def toggle_alarm_view(self, event=None):
        if self.current_view != "alarm":
            self.clock_frame.pack_forget()
            self.cal_frame.pack_forget()
            self.refresh_alarm_ui()
            self.alarm_frame.pack(fill="both", expand=True)
            self.alm_btn.config(text="CLK")
            self.toggle_btn.config(text="CAL")
            self.btn_bar.lift()
            self.resize_grip.lift()
            self.current_view = "alarm"
        else:
            self.show_clock_view()

    # ==================== DELHI WEATHER FETCHER ====================
    def fetch_delhi_weather(self):
        """Fetches live temperature and humidity for Delhi via Open-Meteo."""
        url = (
            "https://api.open-meteo.com/v1/forecast?"
            "latitude=28.65&longitude=77.19&current=temperature_2m,relative_humidity_2m"
            "&timezone=Asia%2FKolkata"
        )
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=8) as response:
                data = json.loads(response.read().decode())
                current = data.get("current", {})
                temp = current.get("temperature_2m")
                hum = current.get("relative_humidity_2m")
                if temp is not None:
                    self.temp_str = f"{round(temp)}°C"
                if hum is not None:
                    self.hum_str = f"{round(hum)}%"
                if self.current_view == "clock":
                    self.root.after(0, self.refresh_clock_now)
        except Exception:
            pass

    def manual_weather_refresh(self):
        threading.Thread(target=self.fetch_delhi_weather, daemon=True).start()

    def weather_loop(self):
        while True:
            self.fetch_delhi_weather()
            time.sleep(900)  # Refresh every 15 minutes


if __name__ == "__main__":
    root = tk.Tk()
    app = MatteDesktopClock(root)
    root.mainloop()
