"""
╔══════════════════════════════════════════════════════════════════╗
║         NEXUS CALCULATOR — Advanced Scientific Calculator        ║
║              Built with Python + Tkinter (No deps!)              ║
╚══════════════════════════════════════════════════════════════════╝

Features:
  • Standard & Scientific modes
  • Expression history with recall
  • Unit converter (Length, Weight, Temperature)
  • Live expression preview
  • Keyboard support
  • Animated button feedback
  • Memory functions (M+, M-, MR, MC)
  • Radian / Degree toggle
"""

import tkinter as tk
from tkinter import ttk, messagebox
import math
import cmath
import re
from collections import deque
from datetime import datetime

# ─────────────────────────────────────────────────────────────────
#  THEME & CONSTANTS
# ─────────────────────────────────────────────────────────────────
COLORS = {
    "bg":           "#0d0d0f",
    "surface":      "#16161a",
    "surface2":     "#1e1e24",
    "surface3":     "#26262e",
    "accent":       "#7c3aed",
    "accent2":      "#a855f7",
    "accent_glow":  "#6d28d9",
    "green":        "#10b981",
    "red":          "#ef4444",
    "orange":       "#f59e0b",
    "blue":         "#3b82f6",
    "cyan":         "#06b6d4",
    "text":         "#f8fafc",
    "text2":        "#94a3b8",
    "text3":        "#475569",
    "btn_num":      "#1e1e28",
    "btn_op":       "#2d1b69",
    "btn_eq":       "#7c3aed",
    "btn_fn":       "#1a2744",
    "btn_clear":    "#3d1010",
    "border":       "#2d2d38",
    "display_bg":   "#0a0a0e",
}

FONTS = {
    "display":      ("Consolas", 32, "bold"),
    "display_sm":   ("Consolas", 18),
    "preview":      ("Consolas", 13),
    "btn_lg":       ("Segoe UI", 16, "bold"),
    "btn_md":       ("Segoe UI", 13, "bold"),
    "btn_sm":       ("Segoe UI", 11),
    "label":        ("Segoe UI", 10),
    "title":        ("Segoe UI", 12, "bold"),
    "history":      ("Consolas", 11),
    "mono":         ("Consolas", 12),
}

UNIT_CONVERSIONS = {
    "Length": {
        "units": ["Meter", "Kilometer", "Mile", "Foot", "Inch", "Centimeter", "Millimeter", "Yard"],
        "to_base": {
            "Meter":      1.0,
            "Kilometer":  1000.0,
            "Mile":       1609.344,
            "Foot":       0.3048,
            "Inch":       0.0254,
            "Centimeter": 0.01,
            "Millimeter": 0.001,
            "Yard":       0.9144,
        }
    },
    "Weight": {
        "units": ["Kilogram", "Gram", "Pound", "Ounce", "Ton", "Milligram"],
        "to_base": {
            "Kilogram":  1.0,
            "Gram":      0.001,
            "Pound":     0.453592,
            "Ounce":     0.0283495,
            "Ton":       1000.0,
            "Milligram": 0.000001,
        }
    },
    "Temperature": {
        "units": ["Celsius", "Fahrenheit", "Kelvin"],
        "to_base": None,  # handled specially
    },
    "Speed": {
        "units": ["m/s", "km/h", "mph", "knot", "ft/s"],
        "to_base": {
            "m/s":   1.0,
            "km/h":  1/3.6,
            "mph":   0.44704,
            "knot":  0.514444,
            "ft/s":  0.3048,
        }
    },
    "Area": {
        "units": ["m²", "km²", "ft²", "inch²", "acre", "hectare"],
        "to_base": {
            "m²":      1.0,
            "km²":     1e6,
            "ft²":     0.092903,
            "inch²":   0.00064516,
            "acre":    4046.86,
            "hectare": 10000.0,
        }
    },
}

# ─────────────────────────────────────────────────────────────────
#  CALCULATOR ENGINE
# ─────────────────────────────────────────────────────────────────
class CalculatorEngine:
    def __init__(self):
        self.memory = 0.0
        self.history = deque(maxlen=50)
        self.ans = 0.0
        self.use_degrees = True

    def _angle_in(self, x):
        return math.radians(x) if self.use_degrees else x

    def _angle_out(self, x):
        return math.degrees(x) if self.use_degrees else x

    def safe_eval(self, expr: str):
        """Safely evaluate a mathematical expression."""
        original = expr.strip()
        if not original:
            return None, "Empty expression"

        # Pre-process expression
        expr = original
        expr = expr.replace("^", "**")
        expr = expr.replace("×", "*")
        expr = expr.replace("÷", "/")
        expr = expr.replace("π", f"({math.pi})")
        expr = expr.replace("e", f"({math.e})")
        expr = expr.replace("ans", f"({self.ans})")

        # Handle implicit multiplication: 2π → 2*π, 2(3) → 2*(3)
        expr = re.sub(r'(\d)([\(\[])', r'\1*\2', expr)
        expr = re.sub(r'([\)\]])(\d)', r'\1*\2', expr)

        # Build a safe namespace
        safe_ns = {
            "__builtins__": {},
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "pow": pow,
            # Math functions — wrap trig to handle degree mode
            "sin":   lambda x: math.sin(self._angle_in(x)),
            "cos":   lambda x: math.cos(self._angle_in(x)),
            "tan":   lambda x: math.tan(self._angle_in(x)),
            "asin":  lambda x: self._angle_out(math.asin(x)),
            "acos":  lambda x: self._angle_out(math.acos(x)),
            "atan":  lambda x: self._angle_out(math.atan(x)),
            "atan2": lambda y, x: self._angle_out(math.atan2(y, x)),
            "sinh":  math.sinh,
            "cosh":  math.cosh,
            "tanh":  math.tanh,
            "log":   math.log10,
            "log2":  math.log2,
            "ln":    math.log,
            "log10": math.log10,
            "sqrt":  math.sqrt,
            "cbrt":  lambda x: x**(1/3) if x >= 0 else -((-x)**(1/3)),
            "exp":   math.exp,
            "ceil":  math.ceil,
            "floor": math.floor,
            "factorial": math.factorial,
            "gcd":   math.gcd,
            "pi":    math.pi,
            "tau":   math.tau,
            "inf":   math.inf,
            "comb":  math.comb,
            "perm":  math.perm,
            "degrees":  math.degrees,
            "radians":  math.radians,
            "hypot":    math.hypot,
            "ans":      self.ans,
        }

        try:
            result = eval(compile(expr, "<calc>", "eval"), safe_ns)
            if isinstance(result, complex):
                if result.imag == 0:
                    result = result.real
                else:
                    return result, None
            if isinstance(result, float):
                if math.isnan(result):
                    return None, "Result is NaN"
                if math.isinf(result):
                    return None, "Result is Infinity"
            self.ans = result
            ts = datetime.now().strftime("%H:%M:%S")
            self.history.appendleft((original, self._fmt(result), ts))
            return result, None
        except ZeroDivisionError:
            return None, "Division by zero"
        except OverflowError:
            return None, "Result too large"
        except Exception as ex:
            return None, f"Error: {ex}"

    def _fmt(self, val):
        if isinstance(val, complex):
            r = self._fmt_real(val.real)
            i = self._fmt_real(abs(val.imag))
            sign = "+" if val.imag >= 0 else "−"
            return f"{r} {sign} {i}i"
        return self._fmt_real(val)

    def _fmt_real(self, val):
        if isinstance(val, int):
            return f"{val:,}"
        if val == int(val) and abs(val) < 1e15:
            return f"{int(val):,}"
        if abs(val) >= 1e12 or (abs(val) < 1e-6 and val != 0):
            return f"{val:.6e}"
        # Smart rounding
        s = f"{val:.12g}"
        return s

    def convert_temperature(self, value, from_unit, to_unit):
        # Convert to Celsius first
        if from_unit == "Celsius":
            c = value
        elif from_unit == "Fahrenheit":
            c = (value - 32) * 5/9
        elif from_unit == "Kelvin":
            c = value - 273.15
        else:
            return None

        if to_unit == "Celsius":
            return c
        elif to_unit == "Fahrenheit":
            return c * 9/5 + 32
        elif to_unit == "Kelvin":
            return c + 273.15
        return None

    def convert_unit(self, value, category, from_unit, to_unit):
        if category == "Temperature":
            return self.convert_temperature(value, from_unit, to_unit)
        cat = UNIT_CONVERSIONS[category]
        base = value * cat["to_base"][from_unit]
        return base / cat["to_base"][to_unit]

# ─────────────────────────────────────────────────────────────────
#  ANIMATED BUTTON
# ─────────────────────────────────────────────────────────────────
class CalcButton(tk.Label):
    def __init__(self, parent, text, command, bg, fg=COLORS["text"],
                 font=FONTS["btn_lg"], width=4, **kw):
        self._normal_bg = bg
        self._hover_bg = self._lighten(bg, 30)
        self._press_bg = self._lighten(bg, 60)
        self._cmd = command

        super().__init__(
            parent, text=text,
            bg=bg, fg=fg, font=font,
            width=width, height=2,
            cursor="hand2",
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            **kw
        )
        self.bind("<Enter>",         self._on_enter)
        self.bind("<Leave>",         self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _lighten(self, hex_color, amount):
        try:
            h = hex_color.lstrip("#")
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            r = min(255, r + amount)
            g = min(255, g + amount)
            b = min(255, b + amount)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color

    def _on_enter(self, _):
        self.config(bg=self._hover_bg)

    def _on_leave(self, _):
        self.config(bg=self._normal_bg)

    def _on_press(self, _):
        self.config(bg=self._press_bg, relief="sunken")

    def _on_release(self, _):
        self.config(bg=self._hover_bg, relief="flat")
        self._cmd()


# ─────────────────────────────────────────────────────────────────
#  MAIN APPLICATION
# ─────────────────────────────────────────────────────────────────
class NexusCalculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.engine = CalculatorEngine()
        self._expr = ""
        self._just_evaluated = False
        self._sci_mode = False

        self.title("Nexus Calculator")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.geometry("520x700+400+100")

        self._build_ui()
        self._bind_keys()

        # Center window
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        ww, wh = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{(sw-ww)//2}+{(sh-wh)//2}")

    # ── UI Builder ────────────────────────────────────────────────
    def _build_ui(self):
        # Header
        hdr = tk.Frame(self, bg=COLORS["surface"], pady=6)
        hdr.pack(fill="x")

        tk.Label(hdr, text="⬡ NEXUS", bg=COLORS["surface"],
                 fg=COLORS["accent2"], font=("Segoe UI", 13, "bold")).pack(side="left", padx=12)

        # Mode toggle buttons in header
        self._deg_btn = tk.Label(
            hdr, text="DEG", bg=COLORS["accent"], fg=COLORS["text"],
            font=FONTS["label"], cursor="hand2", padx=8, pady=3,
            relief="flat", borderwidth=0
        )
        self._deg_btn.pack(side="right", padx=4)
        self._deg_btn.bind("<Button-1>", self._toggle_deg)

        self._sci_btn = tk.Label(
            hdr, text="SCI", bg=COLORS["surface3"], fg=COLORS["text2"],
            font=FONTS["label"], cursor="hand2", padx=8, pady=3
        )
        self._sci_btn.pack(side="right", padx=4)
        self._sci_btn.bind("<Button-1>", self._toggle_sci_mode)

        tk.Label(hdr, text="CALC", bg=COLORS["surface"],
                 fg=COLORS["text3"], font=FONTS["label"]).pack(side="right", padx=4)

        # Notebook for tabs
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Dark.TNotebook",
                        background=COLORS["bg"],
                        borderwidth=0,
                        tabmargins=[2, 4, 2, 0])
        style.configure("Dark.TNotebook.Tab",
                        background=COLORS["surface2"],
                        foreground=COLORS["text2"],
                        font=FONTS["btn_sm"],
                        padding=[14, 6],
                        borderwidth=0)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", COLORS["accent"])],
                  foreground=[("selected", COLORS["text"])])

        self._nb = ttk.Notebook(self, style="Dark.TNotebook")
        self._nb.pack(fill="both", expand=True, padx=0, pady=0)

        # Tab 1: Calculator
        self._calc_tab = tk.Frame(self._nb, bg=COLORS["bg"])
        self._nb.add(self._calc_tab, text="  Calculator  ")

        # Tab 2: History
        self._hist_tab = tk.Frame(self._nb, bg=COLORS["bg"])
        self._nb.add(self._hist_tab, text="  History  ")

        # Tab 3: Unit Converter
        self._conv_tab = tk.Frame(self._nb, bg=COLORS["bg"])
        self._nb.add(self._conv_tab, text="  Converter  ")

        self._build_calc_tab()
        self._build_history_tab()
        self._build_converter_tab()

    def _build_calc_tab(self):
        tab = self._calc_tab

        # ── Display ──────────────────────────────────────────────
        disp_frame = tk.Frame(tab, bg=COLORS["display_bg"], pady=0)
        disp_frame.pack(fill="x", padx=0)

        # Memory indicator
        mem_row = tk.Frame(disp_frame, bg=COLORS["display_bg"])
        mem_row.pack(fill="x", padx=14, pady=(10, 0))

        self._mem_lbl = tk.Label(
            mem_row, text="", bg=COLORS["display_bg"],
            fg=COLORS["accent2"], font=FONTS["label"]
        )
        self._mem_lbl.pack(side="left")

        self._ans_lbl = tk.Label(
            mem_row, text="", bg=COLORS["display_bg"],
            fg=COLORS["text3"], font=FONTS["label"]
        )
        self._ans_lbl.pack(side="right")

        # Preview / expression
        self._preview_var = tk.StringVar(value="")
        self._preview_lbl = tk.Label(
            disp_frame, textvariable=self._preview_var,
            bg=COLORS["display_bg"], fg=COLORS["text3"],
            font=FONTS["preview"], anchor="e", padx=14
        )
        self._preview_lbl.pack(fill="x")

        # Main display
        self._display_var = tk.StringVar(value="0")
        disp = tk.Label(
            disp_frame, textvariable=self._display_var,
            bg=COLORS["display_bg"], fg=COLORS["text"],
            font=FONTS["display"], anchor="e",
            padx=14, pady=8, wraplength=490
        )
        disp.pack(fill="x")

        # Separator
        tk.Frame(disp_frame, bg=COLORS["accent"], height=2).pack(fill="x")

        # ── Button Grid ──────────────────────────────────────────
        self._btn_frame = tk.Frame(tab, bg=COLORS["bg"])
        self._btn_frame.pack(fill="both", expand=True, padx=6, pady=6)

        self._build_buttons()

    def _build_buttons(self):
        # Clear old buttons
        for w in self._btn_frame.winfo_children():
            w.destroy()

        pad = {"padx": 3, "pady": 3}

        if self._sci_mode:
            self._build_sci_buttons(pad)
        else:
            self._build_std_buttons(pad)

    def _build_std_buttons(self, pad):
        f = self._btn_frame
        btn = self._make_btn

        # Row 0 — Memory
        mem_row = tk.Frame(f, bg=COLORS["bg"])
        mem_row.pack(fill="x", **pad)
        for txt, cmd in [
            ("MC", self._mem_clear), ("MR", self._mem_recall),
            ("M+", self._mem_add),  ("M−", self._mem_sub),
        ]:
            btn(mem_row, txt, cmd, COLORS["surface3"],
                fg=COLORS["cyan"], font=FONTS["btn_sm"], width=6).pack(
                    side="left", padx=3, pady=0)

        self._make_wide_btn(mem_row, "ANS", self._use_ans,
                            COLORS["surface3"], fg=COLORS["green"],
                            font=FONTS["btn_sm"]).pack(side="left", padx=3)

        # Grid rows
        layout = [
            # (text, command, bg_key)
            [("C", self._clear, "clear"), ("⌫", self._backspace, "surface3"),
             ("%", lambda: self._append("%"), "fn"), ("÷", lambda: self._append("÷"), "op")],

            [("7", lambda: self._append("7"), "num"), ("8", lambda: self._append("8"), "num"),
             ("9", lambda: self._append("9"), "num"), ("×", lambda: self._append("×"), "op")],

            [("4", lambda: self._append("4"), "num"), ("5", lambda: self._append("5"), "num"),
             ("6", lambda: self._append("6"), "num"), ("−", lambda: self._append("-"), "op")],

            [("1", lambda: self._append("1"), "num"), ("2", lambda: self._append("2"), "num"),
             ("3", lambda: self._append("3"), "num"), ("+", lambda: self._append("+"), "op")],

            [("±", self._negate, "fn"), ("0", lambda: self._append("0"), "num"),
             (".", lambda: self._append("."), "num"), ("=", self._evaluate, "eq")],
        ]

        bg_map = {
            "num":     COLORS["btn_num"],
            "op":      COLORS["btn_op"],
            "fn":      COLORS["btn_fn"],
            "eq":      COLORS["btn_eq"],
            "clear":   COLORS["btn_clear"],
            "surface3": COLORS["surface3"],
        }

        for row_data in layout:
            row = tk.Frame(f, bg=COLORS["bg"])
            row.pack(fill="x", **pad)
            for text, cmd, bg_key in row_data:
                fg = COLORS["text"]
                font = FONTS["btn_lg"]
                if bg_key == "eq":
                    fg = "#ffffff"
                w = btn(row, text, cmd, bg_map[bg_key], fg=fg, font=font)
                w.pack(side="left", expand=True, fill="both", padx=3, pady=0)

    def _build_sci_buttons(self, pad):
        f = self._btn_frame

        sci_fns = [
            # Row A
            [("sin",   lambda: self._insert_fn("sin(")),
             ("cos",   lambda: self._insert_fn("cos(")),
             ("tan",   lambda: self._insert_fn("tan(")),
             ("π",     lambda: self._append("π")),
             ("e",     lambda: self._append("e"))],
            # Row B
            [("asin",  lambda: self._insert_fn("asin(")),
             ("acos",  lambda: self._insert_fn("acos(")),
             ("atan",  lambda: self._insert_fn("atan(")),
             ("x²",    lambda: self._append("**2")),
             ("x³",    lambda: self._append("**3"))],
            # Row C
            [("log",   lambda: self._insert_fn("log(")),
             ("ln",    lambda: self._insert_fn("ln(")),
             ("√",     lambda: self._insert_fn("sqrt(")),
             ("^",     lambda: self._append("^")),
             ("(",     lambda: self._append("("))],
            # Row D
            [("10^x",  lambda: self._insert_fn("10**")),
             ("exp",   lambda: self._insert_fn("exp(")),
             ("cbrt",  lambda: self._insert_fn("cbrt(")),
             ("n!",    lambda: self._append("!")),
             (")",     lambda: self._append(")"))]
        ]

        for row_data in sci_fns:
            row = tk.Frame(f, bg=COLORS["bg"])
            row.pack(fill="x", **pad)
            for text, cmd in row_data:
                b = self._make_btn(row, text, cmd, COLORS["btn_fn"],
                                   fg=COLORS["cyan"], font=FONTS["btn_sm"], width=5)
                b.pack(side="left", expand=True, fill="both", padx=2, pady=1)

        # Standard number pad below sci rows
        std_layout = [
            [("C", self._clear, COLORS["btn_clear"]),
             ("⌫", self._backspace, COLORS["surface3"]),
             ("÷", lambda: self._append("÷"), COLORS["btn_op"]),
             ("×", lambda: self._append("×"), COLORS["btn_op"])],

            [("7", lambda: self._append("7"), COLORS["btn_num"]),
             ("8", lambda: self._append("8"), COLORS["btn_num"]),
             ("9", lambda: self._append("9"), COLORS["btn_num"]),
             ("−", lambda: self._append("-"), COLORS["btn_op"])],

            [("4", lambda: self._append("4"), COLORS["btn_num"]),
             ("5", lambda: self._append("5"), COLORS["btn_num"]),
             ("6", lambda: self._append("6"), COLORS["btn_num"]),
             ("+", lambda: self._append("+"), COLORS["btn_op"])],

            [("1", lambda: self._append("1"), COLORS["btn_num"]),
             ("2", lambda: self._append("2"), COLORS["btn_num"]),
             ("3", lambda: self._append("3"), COLORS["btn_num"]),
             ("=", self._evaluate, COLORS["btn_eq"])],

            [("0", lambda: self._append("0"), COLORS["btn_num"]),
             (".", lambda: self._append("."), COLORS["btn_num"]),
             ("ANS", self._use_ans, COLORS["surface3"]),
             ("±", self._negate, COLORS["btn_fn"])],
        ]

        for row_data in std_layout:
            row = tk.Frame(f, bg=COLORS["bg"])
            row.pack(fill="x", **pad)
            for text, cmd, bg in row_data:
                fg = "#ffffff" if bg == COLORS["btn_eq"] else COLORS["text"]
                b = self._make_btn(row, text, cmd, bg, fg=fg, font=FONTS["btn_md"])
                b.pack(side="left", expand=True, fill="both", padx=2, pady=2)

    def _make_btn(self, parent, text, cmd, bg, fg=COLORS["text"],
                  font=FONTS["btn_lg"], width=4):
        return CalcButton(parent, text=text, command=cmd,
                          bg=bg, fg=fg, font=font, width=width)

    def _make_wide_btn(self, parent, text, cmd, bg, fg=COLORS["text"],
                       font=FONTS["btn_lg"]):
        b = CalcButton(parent, text=text, command=cmd, bg=bg, fg=fg, font=font, width=6)
        return b

    # ── History Tab ──────────────────────────────────────────────
    def _build_history_tab(self):
        tab = self._hist_tab

        hdr = tk.Frame(tab, bg=COLORS["surface"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="Calculation History", bg=COLORS["surface"],
                 fg=COLORS["text"], font=FONTS["title"], pady=10, padx=14).pack(side="left")
        tk.Label(hdr, text="Click any entry to recall", bg=COLORS["surface"],
                 fg=COLORS["text3"], font=FONTS["label"]).pack(side="right", padx=14)

        # Scrollable list
        frame = tk.Frame(tab, bg=COLORS["bg"])
        frame.pack(fill="both", expand=True, padx=6, pady=6)

        scrollbar = tk.Scrollbar(frame, orient="vertical",
                                  bg=COLORS["surface3"], troughcolor=COLORS["bg"])
        scrollbar.pack(side="right", fill="y")

        self._hist_list = tk.Listbox(
            frame,
            bg=COLORS["surface2"],
            fg=COLORS["text"],
            selectbackground=COLORS["accent"],
            selectforeground=COLORS["text"],
            font=FONTS["history"],
            borderwidth=0,
            relief="flat",
            yscrollcommand=scrollbar.set,
            activestyle="none",
            cursor="hand2",
        )
        self._hist_list.pack(fill="both", expand=True)
        scrollbar.config(command=self._hist_list.yview)
        self._hist_list.bind("<Double-Button-1>", self._recall_history)
        self._hist_list.bind("<Return>",           self._recall_history)

        # Clear history button
        clear_row = tk.Frame(tab, bg=COLORS["bg"], pady=6)
        clear_row.pack(fill="x")
        CalcButton(clear_row, "Clear History", self._clear_history,
                   COLORS["btn_clear"], font=FONTS["btn_sm"], width=20
                   ).pack(pady=4)

    # ── Converter Tab ────────────────────────────────────────────
    def _build_converter_tab(self):
        tab = self._conv_tab

        hdr = tk.Frame(tab, bg=COLORS["surface"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="Unit Converter", bg=COLORS["surface"],
                 fg=COLORS["text"], font=FONTS["title"], pady=10, padx=14).pack(side="left")

        # Category
        cat_row = tk.Frame(tab, bg=COLORS["bg"], pady=10)
        cat_row.pack(fill="x", padx=14)
        tk.Label(cat_row, text="Category", bg=COLORS["bg"],
                 fg=COLORS["text2"], font=FONTS["label"]).pack(anchor="w")

        self._conv_cat = tk.StringVar(value="Length")
        cats = list(UNIT_CONVERSIONS.keys())

        style = ttk.Style()
        style.configure("Dark.TCombobox",
                         fieldbackground=COLORS["surface3"],
                         background=COLORS["surface3"],
                         foreground=COLORS["text"],
                         selectbackground=COLORS["accent"],
                         borderwidth=0)

        cat_cb = ttk.Combobox(cat_row, textvariable=self._conv_cat,
                               values=cats, state="readonly",
                               font=FONTS["mono"],
                               style="Dark.TCombobox")
        cat_cb.pack(fill="x", pady=4)
        cat_cb.bind("<<ComboboxSelected>>", self._update_conv_units)

        # From unit + value
        from_row = tk.Frame(tab, bg=COLORS["bg"], pady=4)
        from_row.pack(fill="x", padx=14)
        tk.Label(from_row, text="From", bg=COLORS["bg"],
                 fg=COLORS["text2"], font=FONTS["label"]).pack(anchor="w")

        inp_row = tk.Frame(from_row, bg=COLORS["bg"])
        inp_row.pack(fill="x")

        self._conv_val = tk.StringVar(value="1")
        val_entry = tk.Entry(
            inp_row, textvariable=self._conv_val,
            bg=COLORS["surface3"], fg=COLORS["text"],
            font=FONTS["mono"], borderwidth=0,
            insertbackground=COLORS["accent2"],
            width=16
        )
        val_entry.pack(side="left", ipady=8, padx=(0, 8))
        val_entry.bind("<KeyRelease>", self._do_convert)

        self._from_unit = tk.StringVar(value="Meter")
        self._from_cb = ttk.Combobox(inp_row, textvariable=self._from_unit,
                                      values=UNIT_CONVERSIONS["Length"]["units"],
                                      state="readonly", font=FONTS["mono"],
                                      style="Dark.TCombobox")
        self._from_cb.pack(side="left", expand=True, fill="x")
        self._from_cb.bind("<<ComboboxSelected>>", self._do_convert)

        # Arrow
        arrow = tk.Label(tab, text="⬇", bg=COLORS["bg"],
                         fg=COLORS["accent2"], font=("Segoe UI", 22))
        arrow.pack(pady=2)

        # To unit + result
        to_row = tk.Frame(tab, bg=COLORS["bg"], pady=4)
        to_row.pack(fill="x", padx=14)
        tk.Label(to_row, text="To", bg=COLORS["bg"],
                 fg=COLORS["text2"], font=FONTS["label"]).pack(anchor="w")

        to_inp = tk.Frame(to_row, bg=COLORS["bg"])
        to_inp.pack(fill="x")

        self._conv_result = tk.StringVar(value="")
        res_lbl = tk.Label(
            to_inp, textvariable=self._conv_result,
            bg=COLORS["surface2"], fg=COLORS["green"],
            font=FONTS["mono"], anchor="w",
            width=16, padx=8, pady=8
        )
        res_lbl.pack(side="left", padx=(0, 8))

        self._to_unit = tk.StringVar(value="Kilometer")
        self._to_cb = ttk.Combobox(to_inp, textvariable=self._to_unit,
                                    values=UNIT_CONVERSIONS["Length"]["units"],
                                    state="readonly", font=FONTS["mono"],
                                    style="Dark.TCombobox")
        self._to_cb.pack(side="left", expand=True, fill="x")
        self._to_cb.bind("<<ComboboxSelected>>", self._do_convert)

        # Swap button
        CalcButton(tab, "⇅  Swap Units", self._swap_units,
                   COLORS["btn_op"], font=FONTS["btn_sm"], width=20
                   ).pack(pady=12)

        # Formula display
        self._formula_lbl = tk.Label(
            tab, text="", bg=COLORS["bg"], fg=COLORS["text3"],
            font=FONTS["label"], wraplength=460
        )
        self._formula_lbl.pack(pady=4, padx=14)

        self._do_convert()

    # ── Logic: Input Handling ─────────────────────────────────────
    def _append(self, ch):
        if self._just_evaluated and ch not in "+-*/÷×^":
            self._expr = ""
        self._just_evaluated = False

        # Factorial shorthand
        if ch == "!":
            self._expr += "factorial("
            self._expr_to_display()
            return

        # Handle %-sign as /100
        if ch == "%":
            self._expr += "/100"
        else:
            self._expr += ch

        self._expr_to_display()

    def _insert_fn(self, fn_text):
        if self._just_evaluated:
            self._expr = ""
            self._just_evaluated = False
        self._expr += fn_text
        self._expr_to_display()

    def _expr_to_display(self):
        disp = self._expr if self._expr else "0"
        # Show expression in preview
        self._preview_var.set(disp)
        # Try live eval
        if self._expr:
            result, err = self.engine.safe_eval(self._expr)
            if err is None:
                self._display_var.set(self.engine._fmt(result))
            else:
                self._display_var.set(self._expr)
        else:
            self._display_var.set("0")

    def _clear(self):
        self._expr = ""
        self._just_evaluated = False
        self._display_var.set("0")
        self._preview_var.set("")

    def _backspace(self):
        if self._just_evaluated:
            self._clear()
            return
        self._expr = self._expr[:-1]
        self._expr_to_display()

    def _negate(self):
        if self._expr:
            if self._expr.startswith("-"):
                self._expr = self._expr[1:]
            else:
                self._expr = "-" + self._expr
        self._expr_to_display()

    def _evaluate(self):
        if not self._expr:
            return
        result, err = self.engine.safe_eval(self._expr)
        if err:
            self._display_var.set(f"⚠ {err}")
            self._preview_var.set(self._expr)
            self._expr = ""
        else:
            fmt = self.engine._fmt(result)
            self._preview_var.set(f"{self._expr} =")
            self._display_var.set(fmt)
            self._ans_lbl.config(text=f"ANS = {fmt}")
            self._expr = fmt.replace(",", "")
            self._just_evaluated = True
            self._update_history_list()

    def _use_ans(self):
        if self._just_evaluated:
            self._expr = ""
            self._just_evaluated = False
        self._expr += "ans"
        self._expr_to_display()

    # ── Memory ────────────────────────────────────────────────────
    def _mem_clear(self):
        self.engine.memory = 0.0
        self._mem_lbl.config(text="")

    def _mem_recall(self):
        self._append(str(self.engine.memory))
        self._mem_lbl.config(text=f"M={self.engine._fmt_real(self.engine.memory)}")

    def _mem_add(self):
        try:
            val = float(self._display_var.get().replace(",", ""))
            self.engine.memory += val
            self._mem_lbl.config(text=f"M={self.engine._fmt_real(self.engine.memory)}")
        except ValueError:
            pass

    def _mem_sub(self):
        try:
            val = float(self._display_var.get().replace(",", ""))
            self.engine.memory -= val
            self._mem_lbl.config(text=f"M={self.engine._fmt_real(self.engine.memory)}")
        except ValueError:
            pass

    # ── Mode Toggles ──────────────────────────────────────────────
    def _toggle_sci_mode(self, _=None):
        self._sci_mode = not self._sci_mode
        if self._sci_mode:
            self._sci_btn.config(bg=COLORS["accent"], fg=COLORS["text"])
            self.geometry("520x820+400+60")
        else:
            self._sci_btn.config(bg=COLORS["surface3"], fg=COLORS["text2"])
            self.geometry("520x700+400+100")
        self._build_buttons()
        # Re-center
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        ww, wh = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{(sw-ww)//2}+{(sh-wh)//2}")

    def _toggle_deg(self, _=None):
        self.engine.use_degrees = not self.engine.use_degrees
        if self.engine.use_degrees:
            self._deg_btn.config(text="DEG", bg=COLORS["accent"])
        else:
            self._deg_btn.config(text="RAD", bg=COLORS["orange"])

    # ── History ───────────────────────────────────────────────────
    def _update_history_list(self):
        self._hist_list.delete(0, tk.END)
        for expr, result, ts in self.engine.history:
            self._hist_list.insert(tk.END, f"  [{ts}]  {expr}  =  {result}")

    def _recall_history(self, _=None):
        sel = self._hist_list.curselection()
        if not sel:
            return
        idx = sel[0]
        expr, result, _ = list(self.engine.history)[idx]
        self._expr = result.replace(",", "")
        self._display_var.set(result)
        self._preview_var.set(f"Recalled: {expr}")
        self._just_evaluated = True
        self._nb.select(0)

    def _clear_history(self):
        self.engine.history.clear()
        self._hist_list.delete(0, tk.END)

    # ── Converter ─────────────────────────────────────────────────
    def _update_conv_units(self, _=None):
        cat = self._conv_cat.get()
        units = UNIT_CONVERSIONS[cat]["units"]
        self._from_cb["values"] = units
        self._to_cb["values"] = units
        self._from_unit.set(units[0])
        self._to_unit.set(units[1] if len(units) > 1 else units[0])
        self._do_convert()

    def _do_convert(self, _=None):
        try:
            val = float(self._conv_val.get())
        except ValueError:
            self._conv_result.set("—")
            return

        cat = self._conv_cat.get()
        from_u = self._from_unit.get()
        to_u = self._to_unit.get()

        try:
            result = self.engine.convert_unit(val, cat, from_u, to_u)
            if result is None:
                self._conv_result.set("—")
            else:
                self._conv_result.set(f"{result:.8g}")
                self._formula_lbl.config(
                    text=f"Formula: {val} {from_u} → {result:.6g} {to_u}"
                )
        except Exception as ex:
            self._conv_result.set("Error")

    def _swap_units(self):
        f, t = self._from_unit.get(), self._to_unit.get()
        self._from_unit.set(t)
        self._to_unit.set(f)
        self._do_convert()

    # ── Keyboard Bindings ─────────────────────────────────────────
    def _bind_keys(self):
        binds = {
            "<Key-0>": lambda e: self._append("0"),
            "<Key-1>": lambda e: self._append("1"),
            "<Key-2>": lambda e: self._append("2"),
            "<Key-3>": lambda e: self._append("3"),
            "<Key-4>": lambda e: self._append("4"),
            "<Key-5>": lambda e: self._append("5"),
            "<Key-6>": lambda e: self._append("6"),
            "<Key-7>": lambda e: self._append("7"),
            "<Key-8>": lambda e: self._append("8"),
            "<Key-9>": lambda e: self._append("9"),
            "<Key-plus>":      lambda e: self._append("+"),
            "<Key-minus>":     lambda e: self._append("-"),
            "<Key-asterisk>":  lambda e: self._append("×"),
            "<Key-slash>":     lambda e: self._append("÷"),
            "<Key-percent>":   lambda e: self._append("%"),
            "<Key-period>":    lambda e: self._append("."),
            "<Key-parenleft>": lambda e: self._append("("),
            "<Key-parenright>":lambda e: self._append(")"),
            "<Key-asciicircum>":lambda e: self._append("^"),
            "<Return>":        lambda e: self._evaluate(),
            "<KP_Enter>":      lambda e: self._evaluate(),
            "<BackSpace>":     lambda e: self._backspace(),
            "<Delete>":        lambda e: self._clear(),
            "<Escape>":        lambda e: self._clear(),
        }
        for key, fn in binds.items():
            self.bind(key, fn)


# ─────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = NexusCalculator()
    app.mainloop()
