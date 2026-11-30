import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import requests

API = "http://127.0.0.1:8000/api"

BLUE, BLUE_DARK, SOFT, BG = "#1f3fae", "#162d82", "#e8edfc", "#f5f7ff"
RED, GREEN, YELLOW, TEXT = "#d92d3a", "#1c9a5a", "#ffc933", "#1b1f3b"
FONT = "Segoe UI"


class ApiError(Exception):
    pass


class Api:
    """Thin wrapper around requests: adds the login token and turns errors into ApiError."""

    def __init__(self):
        self.token = None

    def call(self, method, path, **kwargs):
        headers = {"Authorization": f"Token {self.token}"} if self.token else {}
        try:
            resp = requests.request(method, API + path, headers=headers, timeout=8, **kwargs)
        except requests.RequestException as exc:
            raise ApiError(f"Cannot reach the Django server.\nIs 'runserver' running?\n\n{exc}")
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if resp.status_code >= 400:
            raise ApiError(data.get("error", f"Server error ({resp.status_code})"))
        return data

    def login(self, username, password):
        data = self.call("POST", "/login/", json={"username": username, "password": password})
        self.token = data["token"]
        return data


def shade(value, vmax):
    """Light blue (0) -> deep blue (max) for the heatmap."""
    if not value or not vmax:
        return "#f1f3f9"
    t = value / vmax
    lo, hi = (232, 237, 252), (31, 63, 174)
    r, g, b = (int(lo[i] + (hi[i] - lo[i]) * t) for i in range(3))
    return f"#{r:02x}{g:02x}{b:02x}"


class App:
    def __init__(self, root):
        self.root = root
        self.api = Api()
        root.title("Campus Room Booking - Admin Dashboard")
        root.geometry("980x640")
        root.minsize(860, 560)
        root.configure(bg=BG)
        self.setup_styles()
        self.show_login()

    # ---------- styling ----------
    def setup_styles(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TFrame", background=BG)
        s.configure("TLabel", background=BG, foreground=TEXT, font=(FONT, 10))
        s.configure("Title.TLabel", font=("Georgia", 18, "bold"), foreground=BLUE)
        s.configure("TButton", background=BLUE, foreground="white", padding=(12, 6),
                    font=(FONT, 10, "bold"), borderwidth=0)
        s.map("TButton", background=[("active", BLUE_DARK)])
        s.configure("Green.TButton", background=GREEN)
        s.map("Green.TButton", background=[("active", "#157a47")])
        s.configure("Red.TButton", background=RED)
        s.map("Red.TButton", background=[("active", "#a8212b")])
        s.configure("Treeview", rowheight=26, font=(FONT, 10))
        s.configure("Treeview.Heading", font=(FONT, 10, "bold"), background=SOFT, foreground=BLUE)
        s.configure("TNotebook.Tab", padding=(16, 8), font=(FONT, 10, "bold"))

    # ---------- login ----------
    def show_login(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.config(menu="")
        frame = ttk.Frame(self.root, padding=40)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(frame, text="CAMPUS ROOM BOOKING", style="Title.TLabel").pack(pady=(0, 4))
        ttk.Label(frame, text="Facility Admin Dashboard").pack(pady=(0, 20))

        self.user_var, self.pass_var = tk.StringVar(), tk.StringVar()
        ttk.Label(frame, text="Username").pack(anchor="w")
        entry = ttk.Entry(frame, textvariable=self.user_var, width=32)
        entry.pack(pady=(0, 10))
        ttk.Label(frame, text="Password").pack(anchor="w")
        pw = ttk.Entry(frame, textvariable=self.pass_var, show="*", width=32)
        pw.pack(pady=(0, 16))
        pw.bind("<Return>", lambda e: self.do_login())
        ttk.Button(frame, text="Log in", command=self.do_login).pack(fill="x")
        entry.focus()

    def do_login(self):
        username, password = self.user_var.get().strip(), self.pass_var.get()
        if not username or not password:
            messagebox.showwarning("Missing info", "Enter your username and password.")
            return
        try:
            self.api.login(username, password)
        except ApiError as exc:
            messagebox.showerror("Login failed", str(exc))
            return
        self.username = username
        self.show_main()

    # ---------- main window ----------
    def show_main(self):
        for w in self.root.winfo_children():
            w.destroy()
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Refresh all", command=self.refresh_all)
        file_menu.add_command(label="About", command=self.open_about)
        file_menu.add_separator()
        file_menu.add_command(label="Log out", command=self.logout)
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)

        top = tk.Frame(self.root, bg=BLUE)
        top.pack(fill="x")
        tk.Label(top, text="CAMPUS ROOM BOOKING", fg=YELLOW, bg=BLUE,
                 font=("Georgia", 16, "bold")).pack(side="left", padx=18, pady=10)
        tk.Label(top, text=f"Logged in as {self.username}", fg="white", bg=BLUE,
                 font=(FONT, 10)).pack(side="right", padx=18)

        tabs = ttk.Notebook(self.root)
        tabs.pack(fill="both", expand=True, padx=14, pady=12)
        self.build_requests_tab(tabs)
        self.build_utilization_tab(tabs)
        self.build_heatmap_tab(tabs)
        self.refresh_all()

    def refresh_all(self):
        self.load_requests()
        self.load_utilization()
        self.load_heatmap()

    def logout(self):
        self.api.token = None
        self.show_login()

    def open_about(self):
        win = tk.Toplevel(self.root)
        win.title("About")
        win.geometry("420x200")
        win.configure(bg=BG)
        ttk.Label(win, text="Campus Room Booking", style="Title.TLabel").pack(pady=(24, 6))
        ttk.Label(win, text="Connected to the Django API.\nApprove or reject requests, spot conflicts,\n"
                            "and study room utilization.", justify="center").pack()

    def run(self, func, *args, **kwargs):
        """Call the API; show a friendly error instead of crashing."""
        try:
            return func(*args, **kwargs)
        except ApiError as exc:
            messagebox.showerror("Error", str(exc))
            return None

    # ---------- tab 1: requests ----------
    def build_requests_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=10)
        tabs.add(tab, text="  Requests  ")

        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Show:").pack(side="left")
        self.filter_var = tk.StringVar(value="pending")
        box = ttk.Combobox(bar, textvariable=self.filter_var, state="readonly", width=14,
                           values=["all", "pending", "cleared", "approved", "rejected", "cancelled"])
        box.pack(side="left", padx=6)
        box.bind("<<ComboboxSelected>>", lambda e: self.load_requests())
        ttk.Button(bar, text="Reject", style="Red.TButton",
                   command=self.reject_selected).pack(side="right", padx=(6, 0))
        ttk.Button(bar, text="Approve", style="Green.TButton",
                   command=self.approve_selected).pack(side="right")

        cols = ("id", "room", "by", "purpose", "date", "time", "status", "flags")
        heads = ("ID", "Room", "Requested by", "Purpose", "Date", "Time", "Status", "Notes")
        widths = (40, 110, 100, 150, 90, 100, 150, 190)
        self.tree = ttk.Treeview(tab, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("conflict", background="#fff3cd")
        self.tree.tag_configure("hall", background="#e8edfc")
        scroll = ttk.Scrollbar(tab, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        self.hint = ttk.Label(tab, text="Yellow row = time conflict with another request.  "
                                        "Blue row = Social Hall (needs higher-up clearance first).")
        self.hint.pack(anchor="w", pady=(8, 0))
        self.bookings = {}

    def load_requests(self):
        status = self.filter_var.get()
        path = "/bookings/" if status == "all" else f"/bookings/?status={status}"
        data = self.run(self.api.call, "GET", path)
        if data is None:
            return
        self.tree.delete(*self.tree.get_children())
        self.bookings = {b["id"]: b for b in data["bookings"]}
        for b in data["bookings"]:
            notes, tags = [], []
            if b["conflicts"]:
                notes.append("Conflicts with #" + ", #".join(map(str, b["conflicts"])))
                tags.append("conflict")
            if b["needs_higher_approval"]:
                tags.append("hall")
                if b["status"] == "pending":
                    notes.append("Awaiting higher-up")
            self.tree.insert("", "end", iid=str(b["id"]), tags=tags, values=(
                b["id"], b["room"], b["requested_by"], b["purpose"], b["date"],
                f"{b['start']}-{b['end']}", b["status_label"], "  |  ".join(notes)))

    def selected_booking(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select a request", "Click a request in the list first.")
            return None
        return self.bookings[int(sel[0])]

    def approve_selected(self):
        b = self.selected_booking()
        if not b:
            return
        if b["needs_higher_approval"] and b["status"] != "cleared":
            messagebox.showwarning("Higher-up needed",
                                   "Social Hall requests must be cleared by a higher-up first.")
            return
        if not messagebox.askyesno("Approve", f"Approve request #{b['id']} for {b['room']}?"):
            return
        if self.run(self.api.call, "POST", f"/bookings/{b['id']}/approve/", json={}) is not None:
            self.refresh_all()

    def reject_selected(self):
        b = self.selected_booking()
        if not b:
            return
        reason = simpledialog.askstring("Reject", "Reason for rejecting (required):", parent=self.root)
        if not reason or not reason.strip():
            return
        if self.run(self.api.call, "POST", f"/bookings/{b['id']}/reject/",
                    json={"remarks": reason.strip()}) is not None:
            self.refresh_all()

    # ---------- tab 2: utilization ----------
    def build_utilization_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=10)
        tabs.add(tab, text="  Room Utilization  ")
        ttk.Label(tab, text="Approved booking hours over the last 30 days "
                            "(available time = 14 hours/day)").pack(anchor="w", pady=(0, 8))
        cols = ("room", "type", "bookings", "hours", "percent", "bar")
        heads = ("Room", "Type", "Bookings", "Hours booked", "Utilization", "")
        widths = (130, 120, 80, 110, 100, 300)
        self.util_tree = ttk.Treeview(tab, columns=cols, show="headings")
        for c, h, w in zip(cols, heads, widths):
            self.util_tree.heading(c, text=h)
            self.util_tree.column(c, width=w, anchor="w")
        self.util_tree.pack(fill="both", expand=True)

    def load_utilization(self):
        data = self.run(self.api.call, "GET", "/utilization/")
        if data is None:
            return
        self.util_tree.delete(*self.util_tree.get_children())
        for r in sorted(data["rooms"], key=lambda r: -r["percent"]):
            bar = "\u2588" * int(r["percent"] // 2) or "\u258f"
            self.util_tree.insert("", "end", values=(
                r["room"], r["type"], r["bookings"], r["hours"], f"{r['percent']}%", bar))

    # ---------- tab 3: heatmap ----------
    def build_heatmap_tab(self, tabs):
        tab = ttk.Frame(tabs, padding=10)
        tabs.add(tab, text="  Busiest Hours Heatmap  ")
        self.peak_lbl = ttk.Label(tab, text="", font=(FONT, 11, "bold"))
        self.peak_lbl.pack(anchor="w", pady=(0, 8))
        self.canvas = tk.Canvas(tab, bg="white", highlightthickness=0, height=330)
        self.canvas.pack(fill="x")
        ttk.Label(tab, text="Darker = more approved bookings at that weekday and hour "
                            "(all rooms combined).").pack(anchor="w", pady=(8, 0))

    def load_heatmap(self):
        data = self.run(self.api.call, "GET", "/heatmap/")
        if data is None:
            return
        days, hours, matrix = data["days"], data["hours"], data["matrix"]
        vmax = max(max(row) for row in matrix)
        cw, ch, left, top = 48, 36, 60, 30
        self.canvas.delete("all")
        for j, h in enumerate(hours):
            self.canvas.create_text(left + j * cw + cw / 2, 14, text=f"{h:02d}h", font=(FONT, 9))
        best = (0, 0, 0)
        for i, day in enumerate(days):
            self.canvas.create_text(28, top + i * ch + ch / 2, text=day, font=(FONT, 10, "bold"))
            for j, value in enumerate(matrix[i]):
                x, y = left + j * cw, top + i * ch
                self.canvas.create_rectangle(x, y, x + cw - 2, y + ch - 2,
                                             fill=shade(value, vmax), outline="")
                if value:
                    dark = vmax and value / vmax > 0.55
                    self.canvas.create_text(x + cw / 2, y + ch / 2, text=str(value),
                                            fill="white" if dark else TEXT, font=(FONT, 9))
                if value > best[0]:
                    best = (value, i, j)
        if best[0]:
            self.peak_lbl.config(text=f"Busiest slot: {days[best[1]]} at {hours[best[2]]:02d}:00 "
                                      f"({best[0]} bookings)")
        else:
            self.peak_lbl.config(text="No approved bookings yet.")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()