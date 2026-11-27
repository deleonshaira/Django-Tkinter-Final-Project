import tkinter as tk
from tkinter import ttk, messagebox
import requests
from PIL import Image, ImageDraw, ImageTk  # Pillow for image handling

API_URL = "http://127.0.0.1:8000/api/items/"

# ---------- Design tokens (same palette as the Django style.css) ----------
PRIMARY = "#403366"
PRIMARY_DARK = "#32284F"
PRIMARY_LIGHT = "#5A4B86"
SECONDARY = "#EDEAF5"
BG = "#F7F6F3"
CARD = "#FFFFFF"
TEXT = "#252332"
MUTED = "#6B6878"
BORDER = "#E8E5EC"
INPUT_BORDER = "#D3CFDB"
SUCCESS_BG = "#E3F5EC"
SUCCESS_TEXT = "#0F7A4F"
DANGER = "#DC5252"
DANGER_BG = "#FBEAEA"
DANGER_TEXT = "#B93A3A"

FONT = "Segoe UI"
MAX_NAME_LENGTH = 100        # same limit as the Item.name field in Django
MAX_QUANTITY = 2147483647    # largest value a Django IntegerField can hold


class AdminDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Inventory Management - Admin Dashboard")
        self.root.geometry("960x680")
        self.root.minsize(780, 560)
        self.root.configure(bg=BG)
        self.items_by_id = {}  # remembers id -> name so Delete can show the name

        self.setup_styles()

        # 1. Menu System with tearoff=0
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Refresh Data", accelerator="F5",
                              command=self.fetch_items)
        file_menu.add_command(label="About System",
                              command=self.open_about_window)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)
        self.root.bind("<F5>", lambda event: self.fetch_items())

        # The root window uses grid: 5 rows stacked top to bottom.
        # Only row 3 (the inventory list) stretches when the window grows.
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(3, weight=1)

        self.build_header()      # row 0
        self.build_summary()     # row 1
        self.build_form()        # row 2
        self.build_list()        # row 3
        self.build_status_bar()  # row 4

        self.fetch_items()

    # ------------------------------------------------------------------
    # STYLING (ttk.Style)
    # ------------------------------------------------------------------
    def setup_styles(self):
        # ttk.Style lets us give every ttk widget a custom look.
        # The "clam" theme is used because the default Windows theme
        # ignores most color settings.
        style = ttk.Style(self.root)
        style.theme_use("clam")

        def button(name, bg, fg, border, hover, padding, size=10):
            style.configure(name, font=(FONT, size, "bold"), background=bg,
                            foreground=fg, bordercolor=border, lightcolor=border,
                            darkcolor=border, focuscolor=bg, padding=padding,
                            relief="flat")
            style.map(name, background=[("active", hover), ("pressed", hover)],
                      bordercolor=[("active", hover)],
                      lightcolor=[("active", hover)],
                      darkcolor=[("active", hover)])

        button("Primary.TButton", PRIMARY, "#FFFFFF", PRIMARY, PRIMARY_DARK, (20, 9))
        button("Secondary.TButton", CARD, TEXT, INPUT_BORDER, SECONDARY, (18, 9))
        button("Header.TButton", PRIMARY_LIGHT, "#FFFFFF", PRIMARY_LIGHT, "#6D5E9C", (16, 8))
        button("Danger.TButton", DANGER_BG, DANGER_TEXT, DANGER_BG, "#F5D3D3", (12, 5), 9)

        def entry(name, border_color, focus_color):
            style.configure(name, fieldbackground=CARD, foreground=TEXT,
                            bordercolor=border_color, lightcolor=border_color,
                            darkcolor=border_color, insertcolor=TEXT, padding=8)
            style.map(name, bordercolor=[("focus", focus_color)],
                      lightcolor=[("focus", focus_color)],
                      darkcolor=[("focus", focus_color)])

        entry("Field.TEntry", INPUT_BORDER, PRIMARY)    # normal input
        entry("Invalid.TEntry", DANGER, DANGER)         # input with an error

        style.configure("Vertical.TScrollbar", troughcolor=BG, background=INPUT_BORDER,
                        bordercolor=BG, lightcolor=INPUT_BORDER,
                        darkcolor=INPUT_BORDER, arrowcolor=MUTED, relief="flat")
        style.map("Vertical.TScrollbar", background=[("active", MUTED)])

    def make_logo(self):
        # Pillow draws a small logo, then ImageTk turns it into an image Tkinter can show.
        # It is drawn at 2x size and shrunk, which makes the edges smooth.
        img = Image.new("RGBA", (88, 88), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([0, 0, 87, 87], radius=24, fill=(255, 255, 255, 255))
        box = [(44, 16), (68, 30), (68, 58), (44, 72), (20, 58), (20, 30), (44, 16)]
        draw.line(box, fill=PRIMARY, width=6, joint="curve")
        draw.line([(20, 30), (44, 44), (68, 30)], fill=PRIMARY, width=6, joint="curve")
        draw.line([(44, 44), (44, 72)], fill=PRIMARY, width=6)
        return ImageTk.PhotoImage(img.resize((44, 44), Image.LANCZOS))

    # ------------------------------------------------------------------
    # BUILDING THE SCREEN
    # ------------------------------------------------------------------
    def build_header(self):
        header = tk.Frame(self.root, bg=PRIMARY)
        header.grid(row=0, column=0, sticky="ew")

        self.logo_img = self.make_logo()  # keep a reference or Tkinter drops the image
        tk.Label(header, image=self.logo_img, bg=PRIMARY).pack(
            side="left", padx=(24, 12), pady=14)

        title_box = tk.Frame(header, bg=PRIMARY)
        title_box.pack(side="left")
        tk.Label(title_box, text="Inventory Management", font=(FONT, 15, "bold"),
                 fg="#FFFFFF", bg=PRIMARY).pack(anchor="w")
        tk.Label(title_box, text="ADMIN CONTROL PANEL", font=(FONT, 8, "bold"),
                 fg="#CFC8E6", bg=PRIMARY).pack(anchor="w")

        # Refresh is now one click away (it is still in the File menu too)
        ttk.Button(header, text="Refresh Data", style="Header.TButton",
                   command=self.fetch_items).pack(side="right", padx=24)

    def build_summary(self):
        wrap = tk.Frame(self.root, bg=BG)
        wrap.grid(row=1, column=0, sticky="ew", padx=24, pady=(20, 0))
        wrap.grid_columnconfigure((0, 1), weight=1, uniform="cards")

        # StringVars: when we .set() them, the label on screen updates by itself
        self.total_items_var = tk.StringVar(value="-")
        self.total_qty_var = tk.StringVar(value="-")
        self.make_card(wrap, 0, "Total Items", self.total_items_var)
        self.make_card(wrap, 1, "Total Quantity", self.total_qty_var)

    def make_card(self, parent, column, caption, variable):
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=0, column=column, sticky="ew",
                  padx=(0, 10) if column == 0 else (10, 0))
        tk.Label(card, textvariable=variable, font=(FONT, 24, "bold"),
                 bg=CARD, fg=TEXT, anchor="w").pack(fill="x", padx=20, pady=(14, 0))
        tk.Label(card, text=caption, font=(FONT, 10), bg=CARD, fg=MUTED,
                 anchor="w").pack(fill="x", padx=20, pady=(0, 14))

    def build_form(self):
        card = tk.Frame(self.root, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=2, column=0, sticky="ew", padx=24, pady=(16, 0))
        card.grid_columnconfigure(0, weight=3, uniform="fields")
        card.grid_columnconfigure(1, weight=1, uniform="fields")

        tk.Label(card, text="Add New Record", font=(FONT, 12, "bold"), bg=CARD,
                 fg=TEXT).grid(row=0, column=0, columnspan=3, sticky="w", padx=20, pady=(16, 0))
        tk.Label(card, text="Enter the item name and quantity, then send it to the Django API.",
                 font=(FONT, 9), bg=CARD, fg=MUTED).grid(
            row=1, column=0, columnspan=3, sticky="w", padx=20)

        tk.Label(card, text="Item Name:", font=(FONT, 10, "bold"), bg=CARD,
                 fg=TEXT).grid(row=2, column=0, sticky="w", padx=20, pady=(12, 4))
        tk.Label(card, text="Quantity:", font=(FONT, 10, "bold"), bg=CARD,
                 fg=TEXT).grid(row=2, column=1, sticky="w", padx=(0, 10), pady=(12, 4))

        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(card, textvariable=self.name_var,
                                    style="Field.TEntry", font=(FONT, 10))
        self.name_entry.grid(row=3, column=0, sticky="ew", padx=(20, 10))

        self.qty_var = tk.StringVar()
        self.qty_entry = ttk.Entry(card, textvariable=self.qty_var,
                                   style="Field.TEntry", font=(FONT, 10))
        self.qty_entry.grid(row=3, column=1, sticky="ew", padx=(0, 10))

        buttons = tk.Frame(card, bg=CARD)
        buttons.grid(row=3, column=2, padx=(0, 20))
        ttk.Button(buttons, text="Add via API", style="Primary.TButton",
                   command=self.add_item).pack(side="left")
        ttk.Button(buttons, text="Clear", style="Secondary.TButton",
                   command=self.clear_form).pack(side="left", padx=(8, 0))

        # Red messages under each field (empty text = nothing visible)
        self.name_error_lbl = tk.Label(card, text="", fg=DANGER_TEXT, bg=CARD,
                                       font=(FONT, 9), anchor="w")
        self.name_error_lbl.grid(row=4, column=0, sticky="w", padx=20, pady=(3, 14))
        self.validation_lbl = tk.Label(card, text="", fg=DANGER_TEXT, bg=CARD,
                                       font=(FONT, 9), anchor="w")
        self.validation_lbl.grid(row=4, column=1, sticky="w", pady=(3, 14))

        # 3. Real-Time Validation (trace_add): runs every time the text changes
        self.qty_var.trace_add("write", self.validate_quantity)
        self.name_var.trace_add("write", self.clear_name_error)

        # Pressing Enter inside either box does the same as the Add button
        self.name_entry.bind("<Return>", lambda event: self.add_item())
        self.qty_entry.bind("<Return>", lambda event: self.add_item())

    def build_list(self):
        card = tk.Frame(self.root, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=3, column=0, sticky="nsew", padx=24, pady=16)
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(2, weight=1)

        head = tk.Frame(card, bg=CARD)
        head.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(head, text="Inventory Records", font=(FONT, 12, "bold"), bg=CARD,
                 fg=TEXT).pack(side="left", padx=20, pady=14)
        self.count_lbl = tk.Label(head, text="", font=(FONT, 9), bg=CARD, fg=MUTED)
        self.count_lbl.pack(side="right", padx=20)
        tk.Frame(card, bg=BORDER, height=1).grid(row=1, column=0, columnspan=2, sticky="ew")

        # A scrollable area = Canvas + Scrollbar + a Frame placed inside the Canvas
        self.canvas = tk.Canvas(card, bg=CARD, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(card, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.grid(row=2, column=0, sticky="nsew")
        self.scrollbar.grid(row=2, column=1, sticky="ns")

        # 4. Data Display & Dynamic Lambda Delete Buttons
        self.list_frame = tk.Frame(self.canvas, bg=CARD)
        self.list_window = self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        # When the rows change size, tell the canvas how far it can scroll
        self.list_frame.bind("<Configure>", lambda event: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        # When the window is resized, stretch the rows to the canvas width
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(
            self.list_window, width=event.width))
        self.root.bind_all("<MouseWheel>", self.on_mousewheel)

    def build_status_bar(self):
        bar = tk.Frame(self.root, bg=SECONDARY)
        bar.grid(row=4, column=0, sticky="ew")
        self.status_var = tk.StringVar()
        self.status_lbl = tk.Label(bar, textvariable=self.status_var, font=(FONT, 9),
                                   bg=SECONDARY, fg=TEXT, anchor="w")
        self.status_lbl.pack(fill="x", padx=24, pady=6)
        self.set_status("Ready.")

    # ------------------------------------------------------------------
    # SMALL HELPERS
    # ------------------------------------------------------------------
    def set_status(self, text, kind="info"):
        # kind: "info" (gray), "success" (green) or "error" (red)
        colors = {"info": (SECONDARY, TEXT),
                  "success": (SUCCESS_BG, SUCCESS_TEXT),
                  "error": (DANGER_BG, DANGER_TEXT)}
        bg, fg = colors[kind]
        self.status_var.set(text)
        self.status_lbl.config(bg=bg, fg=fg)
        self.status_lbl.master.config(bg=bg)

    def on_mousewheel(self, event):
        # Scroll the list only when the mouse pointer is over it
        widget = self.root.winfo_containing(event.x_root, event.y_root)
        over_list = widget is not None and (
            widget == self.canvas or str(widget).startswith(str(self.canvas) + "."))
        if over_list and self.list_frame.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    @staticmethod
    def name_problem(name):
        if not name:
            return "Item name cannot be empty."
        if len(name) > MAX_NAME_LENGTH:
            return f"Item name must be {MAX_NAME_LENGTH} characters or fewer."
        return ""

    @staticmethod
    def quantity_problem(val):
        if not val:
            return "Quantity is required."
        if val.startswith("-") and val[1:].isascii() and val[1:].isdigit():
            return "Quantity cannot be negative."
        if not (val.isascii() and val.isdigit()):
            return "Quantity must be a whole number (digits only)."
        if int(val) > MAX_QUANTITY:
            return f"Quantity cannot be more than {MAX_QUANTITY:,}."
        return ""

    @staticmethod
    def api_error_text(error):
        # If Django sent back {"error": "..."} show that text; otherwise the plain error.
        # (Note: "is not None" is needed because a failed Response counts as False.)
        response = getattr(error, "response", None)
        if response is not None:
            try:
                data = response.json()
                if isinstance(data, dict) and "error" in data:
                    return str(data["error"])
            except ValueError:
                pass
        return str(error)

    def clear_name_error(self, *args):
        self.name_error_lbl.config(text="")
        self.name_entry.configure(style="Field.TEntry")

    def clear_form(self):
        self.name_var.set("")
        self.qty_var.set("")
        self.name_error_lbl.config(text="")
        self.validation_lbl.config(text="")
        self.name_entry.focus_set()

    # ------------------------------------------------------------------
    # ORIGINAL FUNCTIONS (same names, same API behavior)
    # ------------------------------------------------------------------
    def validate_quantity(self, *args):
        val = self.qty_var.get().strip()
        problem = self.quantity_problem(val)
        if val and problem:
            self.validation_lbl.config(text=problem)
            self.qty_entry.configure(style="Invalid.TEntry")
        else:
            self.validation_lbl.config(text="")
            self.qty_entry.configure(style="Field.TEntry")

    def open_about_window(self):
        # Toplevel child window
        top = tk.Toplevel(self.root)
        top.title("System Info")
        top.geometry("360x200")
        top.configure(bg=CARD)
        top.resizable(False, False)
        top.transient(self.root)
        tk.Label(top, text="Integrated Full-Stack System\nConnected to Django REST Endpoint",
                 font=(FONT, 11, "bold"), bg=CARD, fg=TEXT, justify="center").pack(pady=(26, 6))
        tk.Label(top, text=API_URL, font=(FONT, 9), bg=CARD, fg=MUTED).pack()
        ttk.Button(top, text="Close", style="Secondary.TButton",
                   command=top.destroy).pack(pady=20)

    def show_list_message(self, title, hint, error=False):
        # Message shown inside the list card (empty inventory or no connection)
        box = tk.Frame(self.list_frame, bg=CARD)
        box.pack(fill="x", pady=40)
        tk.Label(box, text=title, font=(FONT, 11, "bold"), bg=CARD,
                 fg=DANGER_TEXT if error else TEXT).pack()
        tk.Label(box, text=hint, font=(FONT, 9), bg=CARD, fg=MUTED).pack(pady=(4, 0))

    def add_row(self, item):
        out_of_stock = item["quantity"] <= 0
        row = tk.Frame(self.list_frame, bg=CARD)
        row.pack(fill="x")

        inner = tk.Frame(row, bg=CARD)
        inner.pack(fill="x", padx=20, pady=10)
        inner.grid_columnconfigure(0, weight=1)

        tk.Label(inner, text=item["name"], font=(FONT, 10, "bold"), bg=CARD,
                 fg=TEXT, anchor="w").grid(row=0, column=0, sticky="w")
        tk.Label(inner, text=f"ID {item['id']}", font=(FONT, 8), bg=CARD,
                 fg=MUTED, anchor="w").grid(row=1, column=0, sticky="w")

        qty = item["quantity"]
        tk.Label(inner, text=f"{qty:,} unit{'s' if qty != 1 else ''}", font=(FONT, 10),
                 bg=CARD, fg=TEXT).grid(row=0, column=1, rowspan=2, padx=16)
        tk.Label(inner, text="Out of Stock" if out_of_stock else "In Stock",
                 font=(FONT, 8, "bold"), padx=10, pady=2,
                 bg=DANGER_BG if out_of_stock else SUCCESS_BG,
                 fg=DANGER_TEXT if out_of_stock else SUCCESS_TEXT).grid(
            row=0, column=2, rowspan=2, padx=(0, 16))

        # lambda callback passing specific item ID
        ttk.Button(
            inner, text="Delete", style="Danger.TButton",
            command=lambda i=item['id']: self.delete_item(i)
        ).grid(row=0, column=3, rowspan=2)

        tk.Frame(row, bg=BORDER, height=1).pack(fill="x")

    def fetch_items(self, notice=None):
        self.set_status("Refreshing data...", "info")
        self.root.update_idletasks()  # show the message before we wait for the server

        for widget in self.list_frame.winfo_children():
            widget.destroy()

        try:
            response = requests.get(API_URL, timeout=5)
            response.raise_for_status()
            items = response.json().get("items", [])

            self.items_by_id = {item["id"]: item["name"] for item in items}
            self.total_items_var.set(f"{len(items):,}")
            self.total_qty_var.set(f"{sum(item['quantity'] for item in items):,}")
            self.count_lbl.config(text=f"{len(items)} record{'s' if len(items) != 1 else ''}")

            if not items:
                self.show_list_message("No items yet",
                                       "Add your first item using the form above.")
            for item in items:
                self.add_row(item)

            if notice:
                self.set_status(notice, "success")
            else:
                self.set_status(f"Loaded {len(items)} item{'s' if len(items) != 1 else ''}.",
                                "info")

        except requests.exceptions.RequestException as e:
            self.items_by_id = {}
            self.total_items_var.set("-")
            self.total_qty_var.set("-")
            self.count_lbl.config(text="")
            self.show_list_message(
                "Can't reach the Django server",
                "Start it with: python manage.py runserver   then click Refresh Data.",
                error=True)
            self.set_status(f"Connection failed: {e}", "error")

    def add_item(self):
        name = self.name_var.get().strip()
        qty_text = self.qty_var.get().strip()

        # Check both fields first and show red messages under the bad ones
        name_problem = self.name_problem(name)
        qty_problem = self.quantity_problem(qty_text)
        self.name_error_lbl.config(text=name_problem)
        self.name_entry.configure(style="Invalid.TEntry" if name_problem else "Field.TEntry")
        self.validation_lbl.config(text=qty_problem)
        self.qty_entry.configure(style="Invalid.TEntry" if qty_problem else "Field.TEntry")
        if name_problem or qty_problem:
            self.set_status("Please fix the highlighted field and try again.", "error")
            (self.name_entry if name_problem else self.qty_entry).focus_set()
            return

        try:
            qty = int(qty_text)  # Specific ValueError check

            response = requests.post(
                API_URL, json={"name": name, "quantity": qty}, timeout=5)
            response.raise_for_status()

            self.name_var.set("")
            self.qty_var.set("")
            self.name_entry.focus_set()
            self.fetch_items(notice=f"Added '{name}' (quantity {qty}) to the central database.")

        except ValueError as ve:
            messagebox.showwarning("Invalid Input", str(ve))
        except requests.exceptions.RequestException as err:
            messagebox.showerror("API Error",
                                 f"Server error:\n{self.api_error_text(err)}")
            self.set_status("Could not add the item.", "error")

    def delete_item(self, item_id):
        name = self.items_by_id.get(item_id)
        label = f"'{name}' (ID {item_id})" if name else f"item ID {item_id}"
        if not messagebox.askyesno("Confirm Delete", f"Delete {label}?"):
            return
        try:
            response = requests.delete(
                f"{API_URL}delete/{item_id}/", timeout=5)
            response.raise_for_status()
            self.fetch_items(notice=f"Deleted {label}.")
        except requests.exceptions.RequestException as e:
            messagebox.showerror(
                "Delete Error", f"Could not delete item:\n{self.api_error_text(e)}")
            self.set_status("Could not delete the item.", "error")


if __name__ == "__main__":
    root = tk.Tk()
    app = AdminDashboard(root)
    root.mainloop()