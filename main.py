import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageOps
import numpy as np
import math
import os

BG = "#1a1a1a"
PANEL_BG = "#252525"
BORDER = "#3a3a3a"
ACCENT = "#e8c97a"
TEXT = "#e0e0e0"
SUBTEXT = "#888888"
CHANNEL_COLORS = {"R": "#c0392b", "G": "#27ae60", "B": "#2980b9"}
PICKER_COLORS = {"black": "#444444", "gray": "#aaaaaa", "white": "#ffffff"}
PICKER_BTN_BG = {"black": "#2a2a2a", "gray": "#3a3a3a", "white": "#4a4a4a"}


def apply_levels(img_l, black, white, gamma):
    arr = np.array(img_l, dtype=np.float32)
    span = max(float(white) - float(black), 1.0)
    arr = np.clip((arr - black) / span, 0.0, 1.0)
    arr = np.power(arr, 1.0 / max(gamma, 0.01))
    return Image.fromarray((arr * 255).clip(0, 255).astype(np.uint8))


# Per-channel levels state (set by eyedroppers, not exposed as sliders)
DEFAULT_CH_LEVELS = {"black": 0, "white": 255, "gamma": 1.0}


class ChannelRow(tk.Frame):
    def __init__(self, parent, channel, on_change, **kwargs):
        super().__init__(parent, bg=PANEL_BG, **kwargs)
        self.channel = channel
        self.on_change = on_change
        self.pil_image = None

        color = CHANNEL_COLORS[channel]
        tk.Label(self, text=channel, font=("Helvetica", 11, "bold"),
                 bg=color, fg="white", width=3, pady=5).pack(side="left")

        self.file_btn = tk.Button(
            self, text="Click to choose file…",
            font=("Helvetica", 10), anchor="w",
            bg="#1e1e1e", fg=SUBTEXT, relief="flat",
            cursor="hand2", padx=10, command=self.browse)
        self.file_btn.pack(side="left", fill="x", expand=True, ipady=5)

        self.clear_btn = tk.Button(
            self, text="✕", font=("Helvetica", 10),
            bg=PANEL_BG, fg=SUBTEXT, relief="flat",
            cursor="hand2", padx=8, command=self.clear, state="disabled")
        self.clear_btn.pack(side="right")

    def browse(self):
        path = filedialog.askopenfilename(
            title=f"Select {self.channel} channel image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.tif *.tiff *.bmp"),
                       ("All files", "*.*")])
        if path:
            self._load(path)

    def _load(self, path):
        try:
            self.pil_image = Image.open(path).convert("L")
            self.file_btn.config(text=os.path.basename(path), fg=TEXT)
            self.clear_btn.config(state="normal")
            self.on_change()
        except Exception as e:
            messagebox.showerror("Error", f"Cannot open image:\n{e}")

    def clear(self):
        self.pil_image = None
        self.file_btn.config(text="Click to choose file…", fg=SUBTEXT)
        self.clear_btn.config(state="disabled")
        self.on_change()


class GlobalSlider(tk.Frame):
    """Single labeled slider."""
    def __init__(self, parent, label, from_, to, default, resolution, on_change, fmt=None, **kwargs):
        super().__init__(parent, bg=PANEL_BG, **kwargs)
        self.on_change = on_change
        self.fmt = fmt or (lambda v: f"{int(float(v))}")
        self.var = tk.DoubleVar(value=default)
        self._default = default

        tk.Label(self, text=label, font=("Helvetica", 9), bg=PANEL_BG,
                 fg=SUBTEXT, width=6, anchor="e").pack(side="left", padx=(8, 4))

        self.slider = tk.Scale(
            self, variable=self.var, from_=from_, to=to, resolution=resolution,
            orient="horizontal", bg=PANEL_BG, fg=TEXT,
            troughcolor="#111", highlightthickness=0, showvalue=False, length=220,
            command=self._slide)
        self.slider.pack(side="left")

        self.val_lbl = tk.Label(self, text=self.fmt(default), font=("Helvetica", 9),
                                bg=PANEL_BG, fg=TEXT, width=6)
        self.val_lbl.pack(side="left", padx=(4, 4))

        tk.Button(self, text="↺", font=("Helvetica", 9), bg=PANEL_BG, fg=SUBTEXT,
                  relief="flat", cursor="hand2", command=self.reset).pack(side="left")

    def _slide(self, val):
        self.val_lbl.config(text=self.fmt(val))
        self.on_change()

    def reset(self):
        self.var.set(self._default)
        self.val_lbl.config(text=self.fmt(self._default))
        self.on_change()

    def get(self):
        return self.var.get()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RGB Negative Combiner")
        self.configure(bg=BG)
        self.resizable(True, True)

        self.result_image = None
        self._inverted = {}
        self._ch_levels = {ch: dict(DEFAULT_CH_LEVELS) for ch in "RGB"}
        self._rotation = 0          # 0 / 90 / 180 / 270
        self._original_size = (1, 1)
        self._picker_mode = None
        self._debounce_id = None

        # Zoom / pan state
        self._zoom = 1.0            # 1.0 = fit to canvas
        self._pan_x = 0.0           # canvas-pixel offset from centered position
        self._pan_y = 0.0
        self._fit_scale = 1.0       # scale (canvas px / img px) at zoom=1
        self._disp_scale = 1.0      # current scale = fit_scale * zoom
        self._disp_ox = 0.0         # top-left of displayed image in canvas coords
        self._disp_oy = 0.0
        self._drag_start = None     # (event.x, event.y, pan_x, pan_y)

        self._build_ui()

    def _build_ui(self):
        # Title
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=20, pady=(14, 8))
        tk.Label(hdr, text="RGB Negative Combiner", font=("Helvetica", 15, "bold"),
                 bg=BG, fg=TEXT).pack(side="left")
        tk.Label(hdr, text="film → positive", font=("Helvetica", 10),
                 bg=BG, fg=SUBTEXT).pack(side="left", padx=10)

        # Channel file selectors
        ch_frame = tk.Frame(self, bg=PANEL_BG, highlightbackground=BORDER, highlightthickness=1)
        ch_frame.pack(fill="x", padx=20, pady=(0, 6))
        self.rows = {}
        for ch in ("R", "G", "B"):
            row = ChannelRow(ch_frame, ch, self._on_change)
            row.pack(fill="x", pady=(0, 1))
            self.rows[ch] = row

        # Controls row
        ctrl = tk.Frame(self, bg=PANEL_BG, highlightbackground=BORDER, highlightthickness=1)
        ctrl.pack(fill="x", padx=20, pady=(0, 6))

        # Left: pickers + invert + global levels
        left = tk.Frame(ctrl, bg=PANEL_BG)
        left.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        # Row 1: pickers
        pk_row = tk.Frame(left, bg=PANEL_BG)
        pk_row.pack(fill="x", pady=(0, 6))

        self.invert_var = tk.BooleanVar(value=True)
        tk.Checkbutton(pk_row, text="Invert", variable=self.invert_var,
                       bg=PANEL_BG, fg=TEXT, selectcolor=BG, activebackground=PANEL_BG,
                       font=("Helvetica", 10), command=self._on_change).pack(side="left", padx=(0, 12))

        tk.Label(pk_row, text="Pick:", font=("Helvetica", 9), bg=PANEL_BG, fg=SUBTEXT).pack(side="left", padx=(0, 6))

        self._picker_btns = {}
        for mode, label in [
            ("black", "⬛ Black"),
            ("gray",  "▪ Gray"),
            ("white", "⬜ White"),
        ]:
            bg = PICKER_BTN_BG[mode]
            btn = tk.Button(pk_row, text=label, font=("Helvetica", 9),
                            bg=bg, fg=TEXT, relief="flat", padx=8, pady=2,
                            cursor="hand2", command=lambda m=mode: self._activate_picker(m))
            btn.pack(side="left", padx=3)
            self._picker_btns[mode] = btn

        tk.Button(pk_row, text="Reset color", font=("Helvetica", 9),
                  bg=PANEL_BG, fg=SUBTEXT, relief="flat", padx=6, pady=2,
                  cursor="hand2", command=self._reset_ch_levels).pack(side="left", padx=(10, 0))

        self.picker_hint = tk.Label(pk_row, text="", font=("Helvetica", 9, "italic"),
                                    bg=PANEL_BG, fg=ACCENT)
        self.picker_hint.pack(side="left", padx=8)

        # Row 2-4: global sliders
        self.sl_black = GlobalSlider(left, "Black", 0, 254, 0, 0.5, self._on_change)
        self.sl_black.pack(fill="x")
        self.sl_white = GlobalSlider(left, "White", 1, 255, 255, 0.5, self._on_change)
        self.sl_white.pack(fill="x")
        self.sl_gamma = GlobalSlider(left, "Gamma", 0.1, 4.0, 1.0, 0.01, self._on_change,
                                     fmt=lambda v: f"{float(v):.2f}")
        self.sl_gamma.pack(fill="x")

        # Divider
        tk.Frame(ctrl, bg=BORDER, width=1).pack(side="left", fill="y", padx=6, pady=6)

        # Right: rotation
        right = tk.Frame(ctrl, bg=PANEL_BG)
        right.pack(side="left", padx=8, pady=8)

        tk.Label(right, text="Rotate", font=("Helvetica", 9, "bold"),
                 bg=PANEL_BG, fg=TEXT).pack(pady=(0, 6))

        rot_btns = tk.Frame(right, bg=PANEL_BG)
        rot_btns.pack()

        tk.Button(rot_btns, text="↺ 90°", font=("Helvetica", 11),
                  bg=PANEL_BG, fg=TEXT, relief="flat", padx=10, pady=6,
                  cursor="hand2", command=lambda: self._rotate(-90)).pack(side="left", padx=2)

        tk.Button(rot_btns, text="↻ 90°", font=("Helvetica", 11),
                  bg=PANEL_BG, fg=TEXT, relief="flat", padx=10, pady=6,
                  cursor="hand2", command=lambda: self._rotate(90)).pack(side="left", padx=2)

        self.rot_lbl = tk.Label(right, text="0°", font=("Helvetica", 9),
                                bg=PANEL_BG, fg=SUBTEXT)
        self.rot_lbl.pack(pady=(4, 0))

        # Action buttons
        btn_row = tk.Frame(self, bg=BG)
        btn_row.pack(fill="x", padx=20, pady=(0, 8))

        self.combine_btn = tk.Button(
            btn_row, text="Generate Positive",
            font=("Helvetica", 11, "bold"),
            bg=ACCENT, fg="#1a1a1a", relief="flat",
            padx=20, pady=7, cursor="hand2",
            state="disabled", command=self.combine)
        self.combine_btn.pack(side="left", padx=(0, 8))

        self.save_btn = tk.Button(
            btn_row, text="Save…",
            font=("Helvetica", 11),
            bg=PANEL_BG, fg=TEXT, relief="flat",
            padx=20, pady=7, cursor="hand2",
            state="disabled", command=self.save)
        self.save_btn.pack(side="left")

        self.status_lbl = tk.Label(btn_row, text="", font=("Helvetica", 9),
                                   bg=BG, fg=SUBTEXT)
        self.status_lbl.pack(side="left", padx=12)

        # Preview canvas
        self.preview_canvas = tk.Canvas(self, bg="#111111",
                                        highlightthickness=0, width=760, height=460)
        self.preview_canvas.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.preview_canvas.create_text(
            380, 230,
            text="Generate first, then use pickers on the preview to correct color.",
            fill=SUBTEXT, font=("Helvetica", 11), tags="placeholder", width=500)
        self.preview_canvas.bind("<ButtonPress-1>", self._on_press)
        self.preview_canvas.bind("<B1-Motion>", self._on_drag)
        self.preview_canvas.bind("<ButtonRelease-1>", self._on_release)
        self.preview_canvas.bind("<Motion>", self._on_canvas_motion)
        self.preview_canvas.bind("<Leave>", lambda e: self._clear_crosshair())
        self.preview_canvas.bind("<MouseWheel>", self._on_wheel)
        self.preview_canvas.bind("<Button-4>", self._on_wheel)
        self.preview_canvas.bind("<Button-5>", self._on_wheel)
        self.preview_canvas.bind("<Double-Button-1>", self._reset_zoom)

    # ── Rotation ──────────────────────────────────────────────

    def _rotate(self, delta):
        self._rotation = (self._rotation + delta) % 360
        self.rot_lbl.config(text=f"{self._rotation}°")
        if self.result_image is not None:
            self._schedule_update()

    # ── Picker ────────────────────────────────────────────────

    def _activate_picker(self, mode):
        if self.result_image is None:
            return
        if self._picker_mode == mode:
            self._deactivate_picker()
            return
        self._picker_mode = mode
        self.preview_canvas.config(cursor="crosshair")
        hints = {
            "black": "Click the darkest shadow",
            "gray":  "Click a neutral gray area",
            "white": "Click the brightest highlight",
        }
        self.picker_hint.config(text=f"→ {hints[mode]}")
        for m, btn in self._picker_btns.items():
            btn.config(relief="sunken" if m == mode else "flat")

    def _deactivate_picker(self):
        self._picker_mode = None
        self.preview_canvas.config(cursor="")
        self.picker_hint.config(text="")
        self._clear_crosshair()
        for btn in self._picker_btns.values():
            btn.config(relief="flat")

    # ── Zoom / Pan ────────────────────────────────────────────

    def _on_wheel(self, event):
        if self.result_image is None:
            return
        # Determine direction
        if event.num == 4:
            delta = 1
        elif event.num == 5:
            delta = -1
        else:
            delta = 1 if event.delta > 0 else -1

        factor = 1.15 if delta > 0 else 1 / 1.15
        new_zoom = max(1.0, min(self._zoom * factor, 30.0))
        if new_zoom == self._zoom:
            return

        # Keep the image point under cursor fixed
        # img coords under cursor before zoom:
        img_cx = (event.x - self._disp_ox) / self._disp_scale
        img_cy = (event.y - self._disp_oy) / self._disp_scale

        self._zoom = new_zoom
        new_disp_scale = self._fit_scale * self._zoom
        iw, ih = self._original_size
        new_dw = iw * new_disp_scale
        new_dh = ih * new_disp_scale
        cw = self.preview_canvas.winfo_width()
        ch = self.preview_canvas.winfo_height()
        # new_disp_ox = event.x - img_cx * new_disp_scale
        # pan_x = new_disp_ox - (cw - new_dw) / 2
        self._pan_x = (event.x - img_cx * new_disp_scale) - (cw - new_dw) / 2
        self._pan_y = (event.y - img_cy * new_disp_scale) - (ch - new_dh) / 2
        self._render_preview()

    def _reset_zoom(self, event=None):
        if self.result_image is None:
            return
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._render_preview()

    def _on_press(self, event):
        if self._picker_mode:
            # Picker: sample color at click position
            if not self._inverted:
                return
            ix, iy = self._canvas_to_image(event.x, event.y)
            if ix < 0:
                return
            inv_x, inv_y = self._rotate_coords_back(ix, iy)
            vals = {}
            for ch in "RGB":
                iw, ih = self._inverted[ch].size
                sx = max(0, min(iw - 1, inv_x))
                sy = max(0, min(ih - 1, inv_y))
                vals[ch] = self._inverted[ch].getpixel((sx, sy))
            self._apply_pick(self._picker_mode, vals)
            self._deactivate_picker()
            self._schedule_update()
        else:
            # Pan drag
            if self._zoom > 1.0:
                self._drag_start = (event.x, event.y, self._pan_x, self._pan_y)
                self.preview_canvas.config(cursor="fleur")

    def _on_drag(self, event):
        if self._drag_start is None or self._picker_mode:
            return
        sx, sy, spx, spy = self._drag_start
        self._pan_x = spx + (event.x - sx)
        self._pan_y = spy + (event.y - sy)
        self._render_preview()

    def _on_release(self, event):
        self._drag_start = None
        if not self._picker_mode:
            self.preview_canvas.config(cursor="")

    def _on_canvas_motion(self, event):
        if self._picker_mode and self.result_image:
            self._draw_crosshair(event.x, event.y)

    def _draw_crosshair(self, x, y):
        self.preview_canvas.delete("crosshair")
        w = self.preview_canvas.winfo_width()
        h = self.preview_canvas.winfo_height()
        color = PICKER_COLORS.get(self._picker_mode, "white")
        self.preview_canvas.create_line(0, y, w, y, fill=color, dash=(4, 4), tags="crosshair")
        self.preview_canvas.create_line(x, 0, x, h, fill=color, dash=(4, 4), tags="crosshair")

    def _clear_crosshair(self):
        self.preview_canvas.delete("crosshair")

    def _canvas_to_image(self, cx, cy):
        if self._disp_scale == 0:
            return -1, -1
        ix = (cx - self._disp_ox) / self._disp_scale
        iy = (cy - self._disp_oy) / self._disp_scale
        ow, oh = self._original_size
        if not (0 <= ix < ow and 0 <= iy < oh):
            return -1, -1
        return int(ix), int(iy)

    def _rotate_coords_back(self, x, y):
        """Map rotated-image coordinates back to original image coordinates."""
        iw, ih = self._inverted["R"].size
        r = self._rotation % 360
        if r == 0:
            return x, y
        elif r == 90:   # rotated CW 90: new(x,y) → orig(y, H-1-x)
            return y, ih - 1 - x
        elif r == 180:
            return iw - 1 - x, ih - 1 - y
        elif r == 270:  # rotated CW 270 (CCW 90): new(x,y) → orig(W-1-y, x)
            return iw - 1 - y, x
        return x, y

    def _apply_pick(self, mode, vals):
        if mode == "black":
            for ch in "RGB":
                v = max(0, min(int(vals[ch]), self._ch_levels[ch]["white"] - 1))
                self._ch_levels[ch]["black"] = v

        elif mode == "white":
            for ch in "RGB":
                v = max(self._ch_levels[ch]["black"] + 1, min(int(vals[ch]), 255))
                self._ch_levels[ch]["white"] = v

        elif mode == "gray":
            blacks = {ch: self._ch_levels[ch]["black"] for ch in "RGB"}
            whites = {ch: self._ch_levels[ch]["white"] for ch in "RGB"}
            normalized = {}
            for ch in "RGB":
                b, w = blacks[ch], whites[ch]
                n = (vals[ch] - b) / max(w - b, 1)
                normalized[ch] = max(n, 1e-6)
            geo_mean = (normalized["R"] * normalized["G"] * normalized["B"]) ** (1 / 3)
            geo_mean = max(geo_mean, 1e-6)
            for ch in "RGB":
                n = normalized[ch]
                try:
                    gamma = math.log(n) / math.log(geo_mean)
                    self._ch_levels[ch]["gamma"] = max(0.1, min(float(gamma), 4.0))
                except (ValueError, ZeroDivisionError):
                    pass

    def _reset_ch_levels(self):
        for ch in "RGB":
            self._ch_levels[ch] = dict(DEFAULT_CH_LEVELS)
        if self.result_image is not None:
            self._schedule_update()

    # ── Core ──────────────────────────────────────────────────

    def _on_change(self):
        ready = all(r.pil_image is not None for r in self.rows.values())
        self.combine_btn.config(state="normal" if ready else "disabled")
        if ready and self.result_image is not None:
            self._schedule_update()

    def _schedule_update(self):
        if self._debounce_id:
            self.after_cancel(self._debounce_id)
        self._debounce_id = self.after(200, self.combine)

    def combine(self):
        try:
            images = {ch: self.rows[ch].pil_image for ch in "RGB"}
            sizes = [img.size for img in images.values()]
            if len(set(sizes)) > 1:
                messagebox.showerror(
                    "Size mismatch",
                    f"All images must be the same size.\nR:{sizes[0]}  G:{sizes[1]}  B:{sizes[2]}")
                return

            # Invert
            self._inverted = {}
            for ch, img in images.items():
                c = img.copy()
                if self.invert_var.get():
                    c = ImageOps.invert(c)
                self._inverted[ch] = c

            # Per-channel color correction (from pickers)
            channels = {}
            for ch in "RGB":
                lv = self._ch_levels[ch]
                channels[ch] = apply_levels(self._inverted[ch], lv["black"], lv["white"], lv["gamma"])

            # Merge
            merged = Image.merge("RGB", (channels["R"], channels["G"], channels["B"]))

            # Global levels
            gb = self.sl_black.get()
            gw = self.sl_white.get()
            gg = self.sl_gamma.get()
            if gb != 0 or gw != 255 or gg != 1.0:
                arr = np.array(merged, dtype=np.float32)
                span = max(float(gw) - float(gb), 1.0)
                arr = np.clip((arr - gb) / span, 0.0, 1.0)
                arr = np.power(arr, 1.0 / max(gg, 0.01))
                merged = Image.fromarray((arr * 255).clip(0, 255).astype(np.uint8))

            # Rotation
            if self._rotation != 0:
                merged = merged.rotate(-self._rotation, expand=True)

            self.result_image = merged
            # Reset zoom only on first generate
            if self._fit_scale == 1.0 and self._zoom == 1.0:
                self._pan_x = 0.0
                self._pan_y = 0.0
            self._original_size = merged.size
            self._render_preview()
            w, h = merged.size
            self.status_lbl.config(text=f"{w} × {h} px")
            self.save_btn.config(state="normal")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _render_preview(self):
        if self.result_image is None:
            return
        self.update_idletasks()
        img = self.result_image
        cw = max(self.preview_canvas.winfo_width(), 400)
        ch = max(self.preview_canvas.winfo_height(), 300)
        iw, ih = img.size

        # Fit scale (zoom=1)
        self._fit_scale = min(cw / iw, ch / ih)
        self._disp_scale = self._fit_scale * self._zoom
        disp_w = iw * self._disp_scale
        disp_h = ih * self._disp_scale

        # Clamp pan so image doesn't drift completely off canvas
        max_px = max(0.0, (disp_w - cw) / 2 + 20)
        max_py = max(0.0, (disp_h - ch) / 2 + 20)
        self._pan_x = max(-max_px, min(self._pan_x, max_px))
        self._pan_y = max(-max_py, min(self._pan_y, max_py))

        self._disp_ox = (cw - disp_w) / 2 + self._pan_x
        self._disp_oy = (ch - disp_h) / 2 + self._pan_y

        # Crop only the visible region for efficiency
        x0_img = max(0.0, -self._disp_ox) / self._disp_scale
        y0_img = max(0.0, -self._disp_oy) / self._disp_scale
        x1_img = min(iw, (cw - self._disp_ox) / self._disp_scale)
        y1_img = min(ih, (ch - self._disp_oy) / self._disp_scale)

        crop = img.crop((int(x0_img), int(y0_img), math.ceil(x1_img), math.ceil(y1_img)))
        out_w = int((x1_img - x0_img) * self._disp_scale)
        out_h = int((y1_img - y0_img) * self._disp_scale)
        if out_w < 1 or out_h < 1:
            return
        resized = crop.resize((out_w, out_h), Image.LANCZOS)

        # Draw offset: where this crop lands on canvas
        draw_x = int(self._disp_ox + x0_img * self._disp_scale)
        draw_y = int(self._disp_oy + y0_img * self._disp_scale)

        self._tk_preview = ImageTk.PhotoImage(resized)
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(draw_x, draw_y, anchor="nw", image=self._tk_preview)

        # Zoom indicator
        if self._zoom > 1.01:
            self.preview_canvas.create_text(
                cw - 8, ch - 8, anchor="se",
                text=f"{self._zoom:.1f}×  (double-click to fit)",
                fill=SUBTEXT, font=("Helvetica", 9), tags="zoom_lbl")

    def save(self):
        if not self.result_image:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".tif",
            filetypes=[("TIFF", "*.tif *.tiff"), ("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg")],
            title="Save positive image")
        if path:
            try:
                self.result_image.save(path)
                self.status_lbl.config(text=f"Saved: {os.path.basename(path)}")
            except Exception as e:
                messagebox.showerror("Save failed", f"Cannot save image:\n{e}")


if __name__ == "__main__":
    App().mainloop()
