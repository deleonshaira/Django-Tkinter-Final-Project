import os
import tkinter as tk
from tkinter import messagebox, ttk
import requests
from PIL import Image, ImageTk  # Pillow for image handling

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "inventory", "static", "img", "logo.png")

# --- Color palette: pink, red, blue, yellow ---
BLUE, BLUE_DARK, BLUE_SOFT = "#1f3fae", "#162d82", "#e8edfc"
PINK, PINK_SOFT, PINK_LINE = "#ff5c9d", "#fff0f6", "#f6d5e3"
RED, RED_BG = "#d92d3a", "#fde8ea"
YELLOW = "#ffc933"
TEXT, TEXT_SOFT, WHITE = "#1b1f3b", "#666a8a", "#ffffff"
FONT = "Segoe UI"

API_URL = "http://127.0.0.1:8000/api/products/"
CATEGORIES = ["tops", "bottoms", "outerwear", "dresses", "footwear", "accessories"]
SIZES = ["XS", "S", "M", "L", "XL", "XXL", "FREE"]
LOW_STOCK_LIMIT = 5


class AdminDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Threadline Clothing Co. - Admin Dashboard")
        self.root.geometry("820x740")
        self.root.minsize(720, 620)
        self.root.configure(bg=PINK_SOFT)

        self.setup_styles()

        # 1. Menu System with tearoff=0
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Refresh Catalog", command=self.fetch_products)
        file_menu.add_command(label="About System", command=self.open_about_window)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)

        # 2. Pillow logo banner
        banner = tk.Frame(self.root, bg=BLUE)
        banner.pack(fill="x")
        try:
            logo = Image.open(LOGO_PATH).convert("RGBA")
            logo.thumbnail((48, 48))
            self.logo_img = ImageTk.PhotoImage(logo)  # keep a reference
            tk.Label(banner, image=self.logo_img, bg=BLUE).pack(
                side="left", padx=(18, 10), pady=10)
            self.root.iconphoto(True, self.logo_img)
        except (FileNotFoundError, OSError):
            pass  # app still runs if the logo is missing
        tk.Label(banner, text="THREADLINE", fg=YELLOW, bg=BLUE,
                 font=("Georgia", 18, "bold")).pack(side="left")
        tk.Label(banner, text="Store Control Panel", fg="#dbe4ff", bg=BLUE,
                 font=(FONT, 10)).pack(side="left", padx=12)
        # four-color stripe under the banner
        stripe = tk.Frame(self.root, height=4)
        stripe.pack(fill="x")
        for color in (PINK, RED, YELLOW, "#4da3ff"):
            tk.Frame(stripe, bg=color, height=4).pack(side="left", fill="x", expand=True)

        # 3. Product form card with real-time validation (trace_add)
        card_edge = tk.Frame(self.root, bg=PINK)  # pink top edge
        card_edge.pack(fill="x", padx=24, pady=(18, 6))
        card = ttk.Frame(card_edge, style="Card.TFrame", padding=(20, 14, 20, 16))
        card.pack(fill="x", pady=(4, 0))

        ttk.Label(card, text="Add New Product", style="CardHeading.TLabel").pack(
            anchor="w", pady=(0, 8))

        form = ttk.Frame(card, style="Card.TFrame")
        form.pack(fill="x")
        form.columnconfigure(0, weight=1, uniform="col")
        form.columnconfigure(1, weight=1, uniform="col")

        self.name_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.size_var = tk.StringVar(value="M")
        self.color_var = tk.StringVar()
        self.price_var = tk.StringVar()
        self.qty_var = tk.StringVar()
        self.price_var.trace_add("write", self.validate_numbers)
        self.qty_var.trace_add("write", self.validate_numbers)

        self._label(form, "PRODUCT NAME", 0, 0)
        ttk.Entry(form, textvariable=self.name_var).grid(
            row=1, column=0, sticky="ew", padx=(0, 10), pady=(0, 10))
        self._label(form, "COLOR", 0, 1)
        ttk.Entry(form, textvariable=self.color_var).grid(
            row=1, column=1, sticky="ew", padx=(10, 0), pady=(0, 10))

        self._label(form, "CATEGORY", 2, 0)
        ttk.Combobox(form, textvariable=self.category_var, values=CATEGORIES,
                     state="readonly").grid(
            row=3, column=0, sticky="ew", padx=(0, 10), pady=(0, 10))
        self._label(form, "SIZE", 2, 1)
        ttk.Combobox(form, textvariable=self.size_var, values=SIZES,
                     state="readonly").grid(
            row=3, column=1, sticky="ew", padx=(10, 0), pady=(0, 10))

        self._label(form, "PRICE (PHP)", 4, 0)
        ttk.Entry(form, textvariable=self.price_var).grid(
            row=5, column=0, sticky="ew", padx=(0, 10), pady=(0, 6))
        self._label(form, "STOCK", 4, 1)
        ttk.Entry(form, textvariable=self.qty_var).grid(
            row=5, column=1, sticky="ew", padx=(10, 0), pady=(0, 6))

        self.validation_lbl = ttk.Label(card, text="", style="Error.TLabel")
        self.validation_lbl.pack(anchor="w", pady=(0, 6))

        ttk.Button(card, text="Add to Catalog",
                   command=self.add_product).pack(fill="x")

        # 4. Catalog list (scrollable) with dynamic lambda delete buttons
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=24, pady=(14, 4))
        ttk.Label(header, text="Store Catalog", style="Heading.TLabel").pack(side="left")
        self.count_lbl = ttk.Label(header, text="", foreground=TEXT_SOFT)
        self.count_lbl.pack(side="right")

        wrap = ttk.Frame(self.root)
        wrap.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        self.canvas = tk.Canvas(wrap, bg=PINK_SOFT, highlightthickness=0)
        scrollbar = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.list_frame = ttk.Frame(self.canvas)
        self.list_window = self.canvas.create_window(
            (0, 0), window=self.list_frame, anchor="nw")
        self.list_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self.list_window, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self.on_mousewheel)

        self.fetch_products()

    # ---------- styling helpers ----------
    def setup_styles(self):
        s = ttk.Style()
        s.theme_use("clam")
        self.root.option_add("*TCombobox*Listbox.background", WHITE)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", PINK)
        self.root.option_add("*TCombobox*Listbox.selectForeground", WHITE)

        s.configure("TFrame", background=PINK_SOFT)
        s.configure("Card.TFrame", background=WHITE)
        s.configure("TLabel", background=PINK_SOFT, foreground=TEXT, font=(FONT, 10))
        s.configure("Heading.TLabel", background=PINK_SOFT, foreground=BLUE,
                    font=("Georgia", 15, "bold"))
        s.configure("CardHeading.TLabel", background=WHITE, foreground=BLUE,
                    font=("Georgia", 15, "bold"))
        s.configure("Field.TLabel", background=WHITE, foreground=BLUE,
                    font=(FONT, 8, "bold"))
        s.configure("Error.TLabel", background=WHITE, foreground=RED,
                    font=(FONT, 9))
        s.configure("RowTitle.TLabel", background=WHITE, foreground=TEXT,
                    font=(FONT, 11, "bold"))
        s.configure("RowSub.TLabel", background=WHITE, foreground=TEXT_SOFT,
                    font=(FONT, 9))

        s.configure("TEntry", fieldbackground="#fffafc", foreground=TEXT,
                    bordercolor=PINK_LINE, lightcolor=PINK_LINE,
                    darkcolor=PINK_LINE, padding=6)
        s.map("TEntry", bordercolor=[("focus", PINK)],
              lightcolor=[("focus", PINK)], darkcolor=[("focus", PINK)])
        s.configure("TCombobox", fieldbackground="#fffafc", background=BLUE_SOFT,
                    foreground=TEXT, bordercolor=PINK_LINE, lightcolor=PINK_LINE,
                    darkcolor=PINK_LINE, arrowcolor=BLUE, padding=6)
        s.map("TCombobox", fieldbackground=[("readonly", "#fffafc")],
              bordercolor=[("focus", PINK)])

        s.configure("TButton", background=BLUE, foreground=WHITE, borderwidth=0,
                    padding=(14, 8), font=(FONT, 10, "bold"), focuscolor=BLUE)
        s.map("TButton", background=[("active", BLUE_DARK)])
        s.configure("Danger.TButton", background=RED_BG, foreground=RED,
                    padding=(12, 5), font=(FONT, 9, "bold"), focuscolor=RED_BG)
        s.map("Danger.TButton", background=[("active", RED)],
              foreground=[("active", WHITE)])

        s.configure("TScrollbar", background=PINK_LINE, troughcolor=PINK_SOFT,
                    bordercolor=PINK_SOFT, arrowcolor=BLUE)

    def _label(self, parent, text, row, col):
        pad = (0, 10) if col == 0 else (10, 0)
        ttk.Label(parent, text=text, style="Field.TLabel").grid(
            row=row, column=col, sticky="w", padx=pad, pady=(0, 3))

    def on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ---------- logic ----------
    def validate_numbers(self, *args):
        price = self.price_var.get()
        qty = self.qty_var.get()
        msg = ""
        try:
            if price and float(price) < 0:
                msg = "Price cannot be negative."
        except ValueError:
            msg = "Price must be a number."
        if not msg and qty and not qty.isdigit():
            msg = "Stock must be a positive whole number."
        self.validation_lbl.config(text=msg)

    def open_about_window(self):
        # Toplevel child window
        top = tk.Toplevel(self.root)
        top.title("System Info")
        top.geometry("360x150")
        top.configure(bg=PINK_SOFT)
        ttk.Label(top, text="Threadline Clothing Co.",
                  style="Heading.TLabel").pack(pady=(24, 6))
        ttk.Label(top, text="Connected to Django REST Endpoint").pack()

    def fetch_products(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        try:
            response = requests.get(API_URL, timeout=5)
            response.raise_for_status()
            products = response.json().get("products", [])

            for p in products:
                low = p["quantity"] <= LOW_STOCK_LIMIT
                edge = tk.Frame(self.list_frame, bg=RED if low else BLUE)  # accent edge
                edge.pack(fill="x", pady=4)
                row = ttk.Frame(edge, style="Card.TFrame", padding=(14, 10))
                row.pack(fill="x", padx=(5, 0))

                # delete button first so it sits at the far right
                # lambda callback passing specific product ID
                ttk.Button(
                    row, text="Delete", style="Danger.TButton",
                    command=lambda i=p['id']: self.delete_product(i)
                ).pack(side="right")

                badge_text = f"Stock: {p['quantity']}" + ("  •  LOW" if low else "")
                tk.Label(row, text=badge_text,
                         bg=RED_BG if low else BLUE_SOFT,
                         fg=RED if low else BLUE,
                         font=(FONT, 9, "bold"), padx=10, pady=3
                         ).pack(side="right", padx=12)

                info = ttk.Frame(row, style="Card.TFrame")
                info.pack(side="left", fill="x", expand=True)
                ttk.Label(info, text=p["name"], style="RowTitle.TLabel").pack(anchor="w")
                ttk.Label(
                    info,
                    text=(f"{p['category'].title()}  •  {p['color']} / {p['size']}"
                          f"  •  PHP {p['price']:,.2f}"),
                    style="RowSub.TLabel").pack(anchor="w")

            if not products:
                ttk.Label(self.list_frame, text="No products yet.").pack(pady=10)
            self.count_lbl.config(text=f"{len(products)} item(s)")

        except requests.exceptions.RequestException as e:
            messagebox.showerror("Connection Error",
                                 f"Failed to reach Django server:\n{e}")

    def add_product(self):
        name = self.name_var.get().strip()
        color = self.color_var.get().strip()
        try:
            if not name:
                raise ValueError("Product name cannot be empty.")
            if not color:
                raise ValueError("Color cannot be empty.")
            price = float(self.price_var.get())  # Specific ValueError checks
            qty = int(self.qty_var.get())
            if price < 0 or qty < 0:
                raise ValueError("Price and stock cannot be negative.")

            payload = {
                "name": name,
                "category": self.category_var.get(),
                "size": self.size_var.get(),
                "color": color,
                "price": price,
                "quantity": qty,
            }
            response = requests.post(API_URL, json=payload, timeout=5)
            response.raise_for_status()

            messagebox.showinfo("Success", "Product added to the catalog.")
            self.name_var.set("")
            self.color_var.set("")
            self.price_var.set("")
            self.qty_var.set("")
            self.fetch_products()

        except ValueError as ve:
            messagebox.showwarning("Invalid Input", str(ve))
        except requests.exceptions.RequestException as re:
            messagebox.showerror("API Error", f"Server error:\n{re}")

    def delete_product(self, product_id):
        if not messagebox.askyesno("Confirm Delete", f"Delete product ID {product_id}?"):
            return
        try:
            response = requests.delete(
                f"{API_URL}delete/{product_id}/", timeout=5)
            response.raise_for_status()
            self.fetch_products()
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Delete Error", f"Could not delete product:\n{e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = AdminDashboard(root)
    root.mainloop()