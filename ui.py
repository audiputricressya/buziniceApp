"""Tampilan GUI Buzinice menggunakan Tkinter."""

import tkinter as tk
from tkinter import messagebox, ttk

from product import Product, format_rupiah

# (nama kolom di tabel, judul, lebar, kunci sorting atau None)
COLUMNS = (
    ("id", "ID", 70, None),
    ("name", "Nama", 180, "name"),
    ("category", "Kategori", 130, None),
    ("price", "Harga", 110, "price"),
    ("stock", "Stok", 70, "stock"),
)


class ProductForm(tk.Toplevel):
    """Jendela form untuk tambah atau edit produk."""

    def __init__(self, app, product=None):
        super().__init__(app.root)
        self.app = app
        self.product = product  # None = tambah, ada isi = edit
        self.title("Ubah Produk" if product else "Tambah Produk")
        self.resizable(False, False)
        self.transient(app.root)
        self.grab_set()

        body = ttk.Frame(self, padding=15)
        body.pack()

        labels = ["ID Produk", "Nama", "Kategori", "Harga", "Stok"]
        self.entries = {}
        for row, label in enumerate(labels):
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="w", pady=4)
            if label == "Kategori":
                entry = ttk.Combobox(
                    body, width=28, values=app.get_categories(), state="normal"
                )
            else:
                entry = ttk.Entry(body, width=30)
            entry.grid(row=row, column=1, pady=4, padx=(10, 0))
            self.entries[label] = entry

        if product:
            self.entries["ID Produk"].insert(0, product.product_id)
            self.entries["ID Produk"].config(state="disabled")
            self.entries["Nama"].insert(0, product.name)
            self.entries["Kategori"].set(product.category)
            self.entries["Harga"].insert(0, f"{product.price:.0f}")
            self.entries["Stok"].insert(0, product.stock)
        else:
            self.entries["ID Produk"].insert(0, app.inventory.next_product_id())
            self.entries["ID Produk"].config(state="disabled")

        buttons = ttk.Frame(body)
        buttons.grid(row=5, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(buttons, text="Simpan", command=self.save).pack(side="left", padx=5)
        ttk.Button(buttons, text="Batal", command=self.destroy).pack(side="left", padx=5)

    def save(self):
        """Membaca isi form lalu menyimpan lewat Inventory."""
        inventory = self.app.inventory
        name = self.entries["Nama"].get()
        category = self.entries["Kategori"].get()
        price = self.entries["Harga"].get()
        stock = self.entries["Stok"].get()

        try:
            if self.product:
                inventory.update_product(
                    self.product.product_id,
                    name=name, category=category, price=price, stock=stock,
                )
                pesan = "Produk berhasil diubah."
            else:
                product_id = self.entries["ID Produk"].get()
                inventory.add_product(Product(product_id, name, category, price, stock))
                pesan = "Produk berhasil ditambahkan."
        except ValueError as error:
            messagebox.showerror("Gagal", str(error), parent=self)
            return

        self.destroy()
        self.app.refresh()
        messagebox.showinfo("Berhasil", pesan)


class BuziniceApp:
    """Jendela utama aplikasi."""

    def __init__(self, inventory):
        self.inventory = inventory
        self.sort_key = None
        self.sort_desc = False

        self.root = tk.Tk()
        self.root.title("Buzinice - Product & Inventory Management")
        self.root.geometry("860x620")
        self.root.minsize(760, 560)
        self.root.configure(bg="#f3f6fa")
        style = ttk.Style(self.root)
        style.configure(
            "Treeview",
            rowheight=27,
            font=("Arial", 9),
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#243447",
        )
        style.configure(
            "Treeview.Heading",
            font=("Arial", 9, "bold"),
            background="#e7edf4",
            foreground="#243447",
        )
        style.map(
            "Treeview",
            background=[("selected", "#d9e8fb")],
            foreground=[("selected", "#17324d")],
        )

        self.build_title()
        self.main_page = ttk.Frame(self.root)
        self.report_page = ttk.Frame(self.root)

        self.build_dashboard(self.main_page)
        self.build_toolbar(self.main_page)
        self.build_table(self.main_page)
        self.build_buttons(self.main_page)
        self.build_report_page()
        self.main_page.pack(fill="both", expand=True)

        self.refresh()
        for message in self.inventory.pop_messages():
            messagebox.showwarning("Peringatan", message)

    # ---------- Membuat tampilan ----------
    def build_title(self):
        header = tk.Frame(self.root, bg="#17324d", padx=18, pady=9)
        header.pack(fill="x")
        tk.Label(
            header, text="BUZINICE", font=("Arial", 18, "bold"),
            bg="#17324d", fg="white",
        ).pack(side="left")
        tk.Label(
            header, text="PENGELOLAAN INVENTARIS",
            font=("Arial", 9, "bold"), bg="#17324d", fg="#c5d5e5",
        ).pack(side="left", padx=(12, 0), pady=(5, 0))

    def build_dashboard(self, parent):
        """Kartu ringkasan dan status inventaris."""
        frame = ttk.Frame(parent, padding=(14, 14, 14, 0))
        frame.pack(fill="x")

        tk.Label(
            frame, text="Ringkasan Inventaris",
            font=("Arial", 13, "bold"), fg="#17324d",
        ).grid(row=0, column=0, columnspan=3, sticky="w")
        tk.Label(
            frame, text="Pantau jumlah produk dan kondisi persediaan",
            font=("Arial", 9), fg="#627386",
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 9))

        self.cards = {}
        card_colors = {
            "Total Produk": ("#eaf2ff", "#2563eb"),
            "Total Stok": ("#e8f6ef", "#198754"),
            "Stok Menipis": ("#fff4df", "#d97706"),
        }
        for i, name in enumerate(("Total Produk", "Total Stok", "Stok Menipis")):
            background, accent = card_colors[name]
            card = tk.Frame(
                frame, bg=background, padx=12, pady=9, relief="solid", bd=1
            )
            card.grid(row=2, column=i, padx=4, sticky="nsew")
            frame.columnconfigure(i, weight=1, uniform="dashboard")
            tk.Frame(card, bg=accent, width=4).pack(side="left", fill="y", padx=(0, 9))
            content = tk.Frame(card, bg=background)
            content.pack(side="left", fill="both", expand=True)
            tk.Label(
                content, text=name.upper(), bg=background, fg="#526477",
                font=("Arial", 8, "bold"),
            ).pack(anchor="w")
            value = tk.Label(
                content, text="-", bg=background, fg=accent,
                font=("Arial", 16, "bold"),
            )
            value.pack()
            self.cards[name] = value

        self.condition_card = tk.Frame(
            frame, padx=12, pady=8, relief="solid", bd=1
        )
        self.condition_card.grid(
            row=3, column=0, columnspan=3, sticky="ew", padx=4, pady=(9, 0)
        )
        self.condition_title = tk.Label(
            self.condition_card, font=("Arial", 10, "bold")
        )
        self.condition_title.pack(anchor="w")
        self.condition_detail = tk.Label(
            self.condition_card, font=("Arial", 9)
        )
        self.condition_detail.pack(anchor="w", pady=(2, 0))

        legend = tk.Frame(frame)
        legend.grid(row=4, column=0, columnspan=3, sticky="w", padx=4, pady=(7, 0))
        for label, color in (
            ("Stok aman", "#198754"),
            ("Stok menipis", "#d97706"),
            ("Stok habis", "#dc3545"),
        ):
            tk.Label(
                legend, text="■", fg=color, font=("Arial", 9),
            ).pack(side="left", padx=(0, 3))
            tk.Label(
                legend, text=label, fg="#627386", font=("Arial", 8),
            ).pack(side="left", padx=(0, 12))

    def build_toolbar(self, parent):
        """Kolom pencarian dan pilihan sorting."""
        frame = ttk.Frame(parent, padding=(14, 10, 14, 0))
        frame.pack(fill="x")

        ttk.Label(frame, text="Cari:").pack(side="left")
        self.search_var = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=self.search_var, width=22)
        entry.pack(side="left", padx=5)
        entry.bind("<Return>", lambda event: self.refresh())
        ttk.Button(frame, text="Cari", command=self.refresh).pack(side="left")
        ttk.Button(frame, text="Reset", command=self.reset_search).pack(side="left", padx=5)

        ttk.Label(frame, text="Urutkan berdasarkan:").pack(side="left", padx=(20, 0))
        self.sort_var = tk.StringVar(value="Nama")
        ttk.Combobox(
            frame, textvariable=self.sort_var, width=9, state="readonly",
            values=("Nama", "Harga", "Stok"),
        ).pack(side="left", padx=5)
        self.order_var = tk.StringVar(value="Kecil ke besar")
        ttk.Combobox(
            frame, textvariable=self.order_var, width=16, state="readonly",
            values=("Kecil ke besar", "Besar ke kecil"),
        ).pack(side="left")
        ttk.Button(frame, text="Terapkan", command=self.sort_from_toolbar).pack(
            side="left", padx=5
        )

    def build_table(self, parent):
        """Tabel produk (Treeview)."""
        frame = ttk.Frame(parent, padding=10)
        frame.pack(fill="both", expand=True)

        names = [col[0] for col in COLUMNS]
        self.tree = ttk.Treeview(frame, columns=names, show="headings", selectmode="browse")
        for name, title, width, sort_key in COLUMNS:
            if sort_key:
                # klik judul kolom untuk mengurutkan
                command = lambda key=sort_key: self.sort_from_header(key)
            else:
                command = ""
            self.tree.heading(name, text=title, command=command)
            anchor = "e" if name in ("price", "stock") else "w"
            self.tree.column(name, width=width, anchor=anchor)

        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # warna baris sesuai kondisi stok
        self.tree.tag_configure("low", background="#fff4df")
        self.tree.tag_configure("empty", background="#fdebed")
        self.tree.bind("<Double-1>", lambda event: self.edit_product())

    def build_buttons(self, parent):
        frame = ttk.Frame(parent, padding=(10, 0, 10, 10))
        frame.pack(fill="x")
        ttk.Button(frame, text="Tambah", command=self.add_product).pack(side="left", padx=3)
        ttk.Button(frame, text="Ubah", command=self.edit_product).pack(side="left", padx=3)
        ttk.Button(frame, text="Hapus", command=self.delete_product).pack(side="left", padx=3)
        ttk.Button(frame, text="Laporan", command=self.show_report).pack(side="left", padx=3)
        ttk.Button(frame, text="Keluar", command=self.root.destroy).pack(side="right", padx=3)

    def build_report_page(self):
        """Membuat halaman laporan visual di jendela utama."""
        header = ttk.Frame(self.report_page, padding=(16, 14, 16, 7))
        header.pack(fill="x")
        title_block = ttk.Frame(header)
        title_block.pack(side="left")
        ttk.Label(
            title_block, text="Laporan Inventaris",
            font=("Arial", 16, "bold"), foreground="#17324d",
        ).pack(anchor="w")
        ttk.Label(
            title_block, text="Ringkasan produk, nilai persediaan, dan status stok",
            font=("Arial", 9), foreground="#627386",
        ).pack(anchor="w", pady=(2, 0))
        ttk.Button(
            header, text="Kembali ke Menu Utama", command=self.show_main_page
        ).pack(side="right")

        metrics = ttk.Frame(self.report_page, padding=(12, 4, 12, 9))
        metrics.pack(fill="x")
        self.report_cards = {}
        report_card_colors = {
            "Total Produk": ("#eaf2ff", "#2563eb"),
            "Total Stok": ("#e8f6ef", "#198754"),
            "Nilai Persediaan": ("#edf2f7", "#17324d"),
            "Stok Menipis": ("#fff4df", "#d97706"),
            "Stok Habis": ("#fdebed", "#dc3545"),
        }
        for column, name in enumerate(
            (
                "Total Produk", "Total Stok", "Nilai Persediaan",
                "Stok Menipis", "Stok Habis",
            )
        ):
            background, accent = report_card_colors[name]
            card = tk.Frame(
                metrics, bg=background, padx=8, pady=8, relief="solid", bd=1
            )
            card.grid(row=0, column=column, padx=4, sticky="nsew")
            metrics.columnconfigure(column, weight=1, uniform="report")
            tk.Label(
                card, text=name.upper(), bg=background, fg="#526477",
                font=("Arial", 7, "bold"),
            ).pack(anchor="w")
            value = tk.Label(
                card, text="-", bg=background, fg=accent,
                font=("Arial", 12, "bold"),
            )
            value.pack()
            self.report_cards[name] = value

        category_frame = ttk.LabelFrame(
            self.report_page, text="  Ringkasan Kategori  ", padding=8
        )
        category_frame.pack(fill="x", padx=12, pady=4)
        self.category_tree = ttk.Treeview(
            category_frame,
            columns=("category", "products", "stock", "value"),
            show="headings",
            height=4,
        )
        for column, title, width, anchor in (
            ("category", "Kategori", 230, "w"),
            ("products", "Jumlah Produk", 130, "center"),
            ("stock", "Total Stok", 110, "center"),
            ("value", "Nilai Persediaan", 190, "e"),
        ):
            self.category_tree.heading(column, text=title)
            self.category_tree.column(column, width=width, anchor=anchor)
        self.category_tree.tag_configure("alternate", background="#f5f8fc")
        self.category_tree.pack(side="left", fill="x", expand=True)
        category_scroll = ttk.Scrollbar(
            category_frame, orient="vertical", command=self.category_tree.yview
        )
        self.category_tree.configure(yscrollcommand=category_scroll.set)
        category_scroll.pack(side="right", fill="y")

        stock_frame = ttk.LabelFrame(
            self.report_page, text="  Stok Perlu Perhatian  ", padding=8
        )
        stock_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self.report_stock_frame = stock_frame
        self.report_stock_tree = ttk.Treeview(
            stock_frame,
            columns=("id", "name", "category", "status", "stock"),
            show="headings",
            height=6,
        )
        for column, title, width, anchor in (
            ("id", "ID Produk", 85, "w"),
            ("name", "Nama Produk", 220, "w"),
            ("category", "Kategori", 190, "w"),
            ("status", "Keterangan", 145, "center"),
            ("stock", "Sisa Stok", 80, "center"),
        ):
            self.report_stock_tree.heading(column, text=title)
            self.report_stock_tree.column(column, width=width, anchor=anchor)
        self.report_stock_tree.tag_configure("empty", background="#fdebed")
        self.report_stock_tree.tag_configure("low", background="#fff4df")
        self.report_stock_tree.tag_configure("alternate", background="#f5f8fc")
        self.report_stock_tree.pack(side="left", fill="both", expand=True)
        stock_scroll = ttk.Scrollbar(
            stock_frame, orient="vertical", command=self.report_stock_tree.yview
        )
        self.report_stock_tree.configure(yscrollcommand=stock_scroll.set)
        stock_scroll.pack(side="right", fill="y")

    # ---------- Memperbarui tampilan ----------
    def get_categories(self):
        """Daftar kategori sebagai saran yang tetap bisa ditambah sendiri."""
        return sorted(self.inventory.category_summary().keys())

    def refresh(self):
        """Mengisi ulang tabel dan dashboard sesuai pencarian dan sorting."""
        keyword = self.search_var.get().strip()
        if keyword:
            products = self.inventory.search_products(keyword)
        else:
            products = self.inventory.get_all_products()

        if self.sort_key:
            products = self.inventory.sort_products(
                self.sort_key, descending=self.sort_desc, products=products
            )

        self.tree.delete(*self.tree.get_children())
        for product in products:
            tag = ""
            if product.stock == 0:
                tag = "empty"
            elif product.stock <= self.inventory.LOW_STOCK_LIMIT:
                tag = "low"
            self.tree.insert(
                "", "end", iid=product.product_id, tags=(tag,),
                values=(product.product_id, product.name, product.category,
                        format_rupiah(product.price), product.stock),
            )
        self.update_dashboard()
        self.update_report_page()

    def update_dashboard(self):
        inv = self.inventory
        self.cards["Total Produk"].config(text=inv.total_products())
        self.cards["Total Stok"].config(text=inv.total_stock())
        self.cards["Stok Menipis"].config(text=len(inv.low_stock_products()))

        condition = inv.condition()
        is_safe = condition.startswith("Aman")
        title = "KONDISI AMAN" if is_safe else "PERLU PERHATIAN"
        detail = condition.partition(" - ")[2]
        background = "#e8f5e9" if is_safe else "#fff3e0"
        foreground = "#2e7d32" if is_safe else "#a65a00"
        self.condition_card.config(bg=background)
        self.condition_title.config(
            text=title, bg=background, fg=foreground
        )
        self.condition_detail.config(
            text=detail, bg=background, fg="#37474f"
        )

    def update_report_page(self):
        inv = self.inventory
        self.report_cards["Total Produk"].config(text=inv.total_products())
        self.report_cards["Total Stok"].config(text=inv.total_stock())
        self.report_cards["Nilai Persediaan"].config(
            text=format_rupiah(inv.total_value())
        )
        self.report_cards["Stok Menipis"].config(text=len(inv.low_stock_products()))
        self.report_cards["Stok Habis"].config(text=len(inv.out_of_stock_products()))

        self.category_tree.delete(*self.category_tree.get_children())
        category_summary = sorted(inv.category_summary().items())
        for index, (category, data) in enumerate(category_summary):
            self.category_tree.insert(
                "", "end",
                tags=("alternate",) if index % 2 else (),
                values=(
                    category,
                    data["jumlah"],
                    data["stok"],
                    format_rupiah(data["nilai"]),
                ),
            )
        if not self.category_tree.get_children():
            self.category_tree.insert(
                "", "end", values=("-", "Belum ada kategori", "-", "-")
            )

        self.report_stock_tree.delete(*self.report_stock_tree.get_children())
        attention_products = sorted(
            (product for product in inv.get_all_products()
             if product.stock <= inv.LOW_STOCK_LIMIT),
            key=lambda product: (product.stock != 0, product.stock, product.name.lower()),
        )
        self.report_stock_frame.configure(
            text=f"  Stok Perlu Perhatian ({len(attention_products)})  "
        )
        for product in attention_products:
            is_empty = product.stock == 0
            self.report_stock_tree.insert(
                "", "end",
                tags=("empty" if is_empty else "low",),
                values=(
                    product.product_id,
                    product.name,
                    product.category,
                    "Stok habis" if is_empty else "Menipis",
                    product.stock,
                ),
            )
        if not attention_products:
            self.report_stock_tree.insert(
                "", "end", values=("-", "Semua stok mencukupi", "-", "-", "-")
            )

    # ---------- Pencarian & sorting ----------
    def reset_search(self):
        self.search_var.set("")
        self.sort_key = None
        self.refresh()

    def sort_from_toolbar(self):
        keys = {"Nama": "name", "Harga": "price", "Stok": "stock"}
        self.sort_key = keys[self.sort_var.get()]
        self.sort_desc = self.order_var.get() == "Besar ke kecil"
        self.refresh()

    def sort_from_header(self, key):
        """Klik judul kolom: urutkan, klik lagi untuk membalik urutan."""
        if self.sort_key == key:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_key = key
            self.sort_desc = False
        labels = {"name": "Nama", "price": "Harga", "stock": "Stok"}
        self.sort_var.set(labels[key])
        self.order_var.set(
            "Besar ke kecil" if self.sort_desc else "Kecil ke besar"
        )
        self.refresh()

    # ---------- CRUD ----------
    def get_selected(self):
        """Mengambil produk yang dipilih di tabel (None jika belum memilih)."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Pilih Produk", "Pilih produk di tabel terlebih dahulu.")
            return None
        return self.inventory.find_by_id(selected[0])

    def add_product(self):
        ProductForm(self)

    def edit_product(self):
        product = self.get_selected()
        if product:
            ProductForm(self, product)

    def delete_product(self):
        product = self.get_selected()
        if product is None:
            return
        if messagebox.askyesno("Konfirmasi", f"Yakin hapus '{product.name}'?"):
            self.inventory.remove_product(product.product_id)
            self.refresh()
            messagebox.showinfo("Berhasil", "Produk berhasil dihapus.")

    # ---------- Navigasi halaman ----------
    def show_report(self):
        self.update_report_page()
        self.main_page.pack_forget()
        self.report_page.pack(fill="both", expand=True)

    def show_main_page(self):
        self.report_page.pack_forget()
        self.main_page.pack(fill="both", expand=True)

    def run(self):
        self.root.mainloop()
