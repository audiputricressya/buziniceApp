"""Tampilan GUI Buzinice menggunakan Tkinter."""

from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from invoice import InvoiceManager, InvoiceStorageError
from product import Product, format_rupiah
from storage import StorageError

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
        if product:
            ttk.Button(
                buttons, text="Hapus Produk", command=self.delete
            ).pack(side="left", padx=5)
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
        except (ValueError, StorageError) as error:
            messagebox.showerror("Gagal", str(error), parent=self)
            return

        self.destroy()
        self.app.refresh()
        messagebox.showinfo("Berhasil", pesan)

    def delete(self):
        if not self.product:
            return
        if not messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Yakin hapus '{self.product.name}'?",
            parent=self,
        ):
            return
        try:
            self.app.inventory.remove_product(self.product.product_id)
        except (ValueError, StorageError) as error:
            messagebox.showerror("Gagal Menghapus Produk", str(error), parent=self)
            return
        self.destroy()
        self.app.refresh()
        messagebox.showinfo("Berhasil", "Produk berhasil dihapus.")


class BuziniceApp:
    """Jendela utama aplikasi."""

    def __init__(self, inventory):
        self.inventory = inventory
        self.invoice_manager = InvoiceManager()
        self.sort_key = None
        self.sort_desc = False
        self.invoice_items = []
        self.editing_invoice = None
        self.invoice_product_options = {}

        self.root = tk.Tk()
        self.root.title("Buzinice - Product & Inventory Management")
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = max(480, min(980, screen_width - 40))
        window_height = max(400, min(700, screen_height - 100))
        self.root.geometry(f"{window_width}x{window_height}")
        self.root.minsize(min(760, window_width), min(520, window_height))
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
        self.invoice_page = ttk.Frame(self.root)
        self.invoice_history_page = ttk.Frame(self.root)

        self.build_dashboard(self.main_page)
        self.build_toolbar(self.main_page)
        self.build_buttons(self.main_page)
        self.build_table(self.main_page)
        self.build_report_page()
        self.build_invoice_page()
        self.build_invoice_history_page()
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
        descriptions = {
            "Total Produk": "Jumlah jenis produk terdaftar",
            "Total Stok": "Akumulasi unit seluruh produk",
            "Stok Menipis": "Produk dengan stok 1-3 unit",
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
            value.pack(anchor="w")
            self.cards[name] = value
            tk.Label(
                content, text=descriptions[name], bg=background, fg="#627386",
                font=("Arial", 8), wraplength=205, justify="left",
            ).pack(anchor="w", pady=(1, 0))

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
        self.order_var = tk.StringVar(value="Ascending")
        ttk.Combobox(
            frame, textvariable=self.order_var, width=16, state="readonly",
            values=("Ascending", "Descending"),
        ).pack(side="left")
        ttk.Button(frame, text="Terapkan", command=self.sort_from_toolbar).pack(
            side="left", padx=5
        )

    def build_table(self, parent):
        """Tabel produk (Treeview)."""
        frame = ttk.Frame(parent, padding=10)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame, text="Klik dua kali produk untuk mengubah atau menghapusnya.",
            foreground="#627386",
        ).pack(anchor="w", pady=(0, 4))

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
        frame.pack(side="bottom", fill="x")
        buttons = (
            ("Tambah Produk", self.add_product),
            ("Laporan", self.show_report),
            ("Buat Invoice", self.show_invoice_create),
            ("Riwayat Invoice", self.show_invoice_history),
            ("Keluar", self.root.destroy),
        )
        for column in range(len(buttons)):
            frame.columnconfigure(column, weight=1, uniform="main-actions")
        for column, (label, command) in enumerate(buttons):
            ttk.Button(frame, text=label, command=command).grid(
                row=0, column=column, sticky="ew", padx=3, pady=2
            )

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

    def build_invoice_page(self):
        header = ttk.Frame(self.invoice_page, padding=(16, 14, 16, 8))
        header.pack(fill="x")
        title_block = ttk.Frame(header)
        title_block.pack(side="left")
        ttk.Label(
            title_block, text="Buat Invoice",
            font=("Arial", 16, "bold"), foreground="#17324d",
        ).pack(anchor="w")
        ttk.Label(
            title_block, text="Tambahkan produk untuk menghitung total secara otomatis",
            font=("Arial", 9), foreground="#627386",
        ).pack(anchor="w", pady=(2, 0))
        ttk.Button(
            header, text="Kembali ke Menu Utama", command=self.show_main_page
        ).pack(side="right")

        customer_frame = ttk.LabelFrame(
            self.invoice_page, text="  Informasi Invoice  ", padding=10
        )
        customer_frame.pack(fill="x", padx=14, pady=(0, 8))
        ttk.Label(customer_frame, text="Nama pelanggan:").grid(
            row=0, column=0, sticky="w"
        )
        self.invoice_customer_var = tk.StringVar()
        ttk.Entry(
            customer_frame, textvariable=self.invoice_customer_var, width=38
        ).grid(row=0, column=1, sticky="w", padx=(8, 24))
        ttk.Label(customer_frame, text="Tanggal & waktu:").grid(
            row=0, column=2, sticky="w"
        )
        self.invoice_time_label = ttk.Label(customer_frame, text="-")
        self.invoice_time_label.grid(row=0, column=3, sticky="w", padx=(8, 0))

        products_frame = ttk.LabelFrame(
            self.invoice_page, text="  Produk Invoice  ", padding=9
        )
        products_frame.pack(fill="both", expand=True, padx=14, pady=5)
        chooser = ttk.Frame(products_frame)
        chooser.pack(fill="x", pady=(0, 8))
        ttk.Label(chooser, text="Produk:").pack(side="left")
        self.invoice_product_var = tk.StringVar()
        self.invoice_product_combo = ttk.Combobox(
            chooser, textvariable=self.invoice_product_var, width=39, state="readonly"
        )
        self.invoice_product_combo.pack(side="left", padx=6)
        ttk.Label(chooser, text="Jumlah:").pack(side="left", padx=(8, 0))
        self.invoice_quantity_var = tk.StringVar(value="1")
        ttk.Spinbox(
            chooser, from_=1, to=100000, textvariable=self.invoice_quantity_var,
            width=8,
        ).pack(side="left", padx=6)
        ttk.Button(chooser, text="Tambah Produk", command=self.add_invoice_item).pack(
            side="left", padx=4
        )

        columns = ("id", "name", "price", "quantity", "total")
        self.invoice_items_tree = ttk.Treeview(
            products_frame, columns=columns, show="headings", height=8,
            selectmode="browse",
        )
        for column, title, width, anchor in (
            ("id", "ID Produk", 95, "w"),
            ("name", "Nama Produk", 260, "w"),
            ("price", "Harga Satuan", 140, "e"),
            ("quantity", "Jumlah", 85, "center"),
            ("total", "Subtotal", 150, "e"),
        ):
            self.invoice_items_tree.heading(column, text=title)
            self.invoice_items_tree.column(column, width=width, anchor=anchor)
        self.invoice_items_tree.pack(fill="both", expand=True)
        ttk.Button(
            products_frame, text="Hapus Produk Terpilih",
            command=self.remove_invoice_item,
        ).pack(anchor="w", pady=(7, 0))

        footer = ttk.Frame(self.invoice_page, padding=(14, 7, 14, 12))
        footer.pack(side="bottom", fill="x")
        options = ttk.Frame(footer)
        options.pack(fill="x")
        ttk.Label(options, text="Diskon (opsional):").grid(
            row=0, column=0, sticky="w"
        )
        self.invoice_discount_var = tk.StringVar()
        discount_entry = ttk.Spinbox(
            options, from_=0, to=100, increment=1,
            textvariable=self.invoice_discount_var, width=6,
        )
        discount_entry.grid(row=0, column=1, sticky="w", padx=(7, 0))
        ttk.Label(options, text="%").grid(row=0, column=2, sticky="w", padx=(4, 0))
        self.invoice_discount_var.trace_add("write", self.update_invoice_totals)
        self.invoice_paid_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            options, text="Sudah lunas", variable=self.invoice_paid_var
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

        bottom_row = ttk.Frame(footer)
        bottom_row.pack(fill="x", pady=(8, 0))
        totals = ttk.Frame(bottom_row)
        totals.pack(side="left", padx=(0, 20))
        self.invoice_subtotal_label = ttk.Label(
            totals, text="Subtotal: Rp0", font=("Arial", 10)
        )
        self.invoice_subtotal_label.pack(anchor="e")
        self.invoice_total_label = ttk.Label(
            totals, text="Total: Rp0", font=("Arial", 13, "bold"),
            foreground="#17324d",
        )
        self.invoice_total_label.pack(anchor="e", pady=(4, 0))

        actions = ttk.Frame(bottom_row)
        actions.pack(side="right", anchor="n")
        self.invoice_save_button = ttk.Button(
            actions, text="Simpan Invoice", command=self.save_invoice
        )
        self.invoice_save_button.pack(side="left", padx=4)
        ttk.Button(actions, text="Batal", command=self.show_main_page).pack(
            side="left", padx=4
        )

    def build_invoice_history_page(self):
        header = ttk.Frame(self.invoice_history_page, padding=(16, 14, 16, 8))
        header.pack(fill="x")
        title_block = ttk.Frame(header)
        title_block.pack(side="left")
        ttk.Label(
            title_block, text="Riwayat Invoice",
            font=("Arial", 16, "bold"), foreground="#17324d",
        ).pack(anchor="w")
        ttk.Label(
            title_block, text="Lihat, ubah, dan hapus invoice yang tersimpan",
            font=("Arial", 9), foreground="#627386",
        ).pack(anchor="w", pady=(2, 0))
        actions = ttk.Frame(header)
        actions.pack(side="right")
        ttk.Button(
            actions, text="Buat Invoice Baru", command=self.show_invoice_create
        ).pack(side="left", padx=4)
        ttk.Button(
            actions, text="Kembali ke Menu Utama", command=self.show_main_page
        ).pack(side="left", padx=4)

        metrics = ttk.Frame(self.invoice_history_page, padding=(12, 4, 12, 10))
        metrics.pack(fill="x")
        self.invoice_summary_cards = {}
        colors = {
            "Total Invoice Keseluruhan": ("#eaf2ff", "#2563eb"),
            "Belum Dibayar": ("#fff4df", "#d97706"),
            "Total Income (Semua Invoice)": ("#e8f6ef", "#198754"),
        }
        for column, title in enumerate(colors):
            background, accent = colors[title]
            card = tk.Frame(
                metrics, bg=background, padx=12, pady=9, relief="solid", bd=1
            )
            card.grid(row=0, column=column, padx=4, sticky="nsew")
            metrics.columnconfigure(column, weight=1, uniform="invoice-summary")
            tk.Label(
                card, text=title.upper(), bg=background, fg="#526477",
                font=("Arial", 8, "bold"),
            ).pack(anchor="w")
            value = tk.Label(
                card, text="Rp0", bg=background, fg=accent,
                font=("Arial", 14, "bold"),
            )
            value.pack(anchor="w", pady=(3, 0))
            self.invoice_summary_cards[title] = value

        sort_frame = ttk.Frame(self.invoice_history_page, padding=(14, 0, 14, 8))
        sort_frame.pack(fill="x")
        ttk.Label(sort_frame, text="Urutkan berdasarkan:").pack(side="left")
        self.invoice_sort_var = tk.StringVar(value="Tanggal")
        ttk.Combobox(
            sort_frame, textvariable=self.invoice_sort_var, width=19,
            state="readonly",
            values=("Tanggal", "Nama Pelanggan", "Total Pembayaran"),
        ).pack(side="left", padx=5)
        self.invoice_order_var = tk.StringVar(value="Descending")
        ttk.Combobox(
            sort_frame, textvariable=self.invoice_order_var, width=12,
            state="readonly", values=("Ascending", "Descending"),
        ).pack(side="left")
        ttk.Button(
            sort_frame, text="Terapkan", command=self.update_invoice_history
        ).pack(side="left", padx=5)

        list_frame = ttk.LabelFrame(
            self.invoice_history_page, text="  Daftar Invoice  ", padding=8
        )
        list_frame.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        columns = ("id", "customer", "created", "total", "status")
        self.invoice_history_tree = ttk.Treeview(
            list_frame, columns=columns, show="headings", height=8,
            selectmode="browse",
        )
        for column, title, width, anchor in (
            ("id", "No. Invoice", 115, "w"),
            ("customer", "Nama", 220, "w"),
            ("created", "Tanggal & Waktu", 175, "center"),
            ("total", "Total", 145, "e"),
            ("status", "Status", 110, "center"),
        ):
            self.invoice_history_tree.heading(column, text=title)
            self.invoice_history_tree.column(column, width=width, anchor=anchor)
        self.invoice_history_tree.tag_configure("unpaid", background="#fff4df")
        self.invoice_history_tree.pack(fill="both", expand=True)
        self.invoice_history_tree.bind(
            "<<TreeviewSelect>>", self.show_selected_invoice_items
        )
        self.invoice_history_tree.bind(
            "<Double-1>", lambda event: self.edit_selected_invoice()
        )

        detail_frame = ttk.LabelFrame(
            self.invoice_history_page, text="  Produk pada Invoice Terpilih  ",
            padding=8,
        )
        detail_frame.pack(fill="x", padx=14, pady=(0, 8))
        self.invoice_detail_tree = ttk.Treeview(
            detail_frame, columns=("name", "price", "quantity", "total"),
            show="headings", height=3,
        )
        for column, title, width, anchor in (
            ("name", "Produk", 350, "w"),
            ("price", "Harga Satuan", 160, "e"),
            ("quantity", "Jumlah", 100, "center"),
            ("total", "Subtotal", 170, "e"),
        ):
            self.invoice_detail_tree.heading(column, text=title)
            self.invoice_detail_tree.column(column, width=width, anchor=anchor)
        self.invoice_detail_tree.pack(fill="x", expand=True)
        controls = ttk.Frame(self.invoice_history_page, padding=(12, 0, 12, 10))
        controls.pack(fill="x")
        ttk.Button(
            controls, text="Ubah Invoice", command=self.edit_selected_invoice
        ).pack(side="left", padx=3)
        ttk.Button(
            controls, text="Simpan TXT", command=self.save_selected_invoice_txt
        ).pack(side="left", padx=3)
        ttk.Button(
            controls, text="Hapus Invoice", command=self.delete_selected_invoice
        ).pack(side="left", padx=3)

    def update_invoice_product_choices(self):
        options = {}
        for product in self.inventory.get_all_products():
            if product.stock <= 0:
                continue
            label = f"{product.product_id} - {product.name}"
            options[label] = {
                "product_id": product.product_id,
                "name": product.name,
                "price": product.price,
            }
        self.invoice_product_options = options
        values = list(options)
        self.invoice_product_combo.configure(values=values)
        if values and self.invoice_product_var.get() not in options:
            self.invoice_product_var.set(values[0])
        elif not values:
            self.invoice_product_var.set("")

    def show_invoice_create(self, invoice=None):
        self.editing_invoice = invoice
        self.invoice_items = []
        self.invoice_customer_var.set(invoice.customer_name if invoice else "")
        self.invoice_discount_var.set(
            str(invoice.discount) if invoice and invoice.discount else ""
        )
        self.invoice_paid_var.set(invoice.paid if invoice else False)
        self.invoice_time_label.config(
            text=self._format_invoice_time(
                invoice.created_at if invoice else datetime.now().astimezone().isoformat()
            )
        )
        self.invoice_save_button.config(
            text="Simpan Perubahan" if invoice else "Simpan Invoice"
        )
        self.invoice_items_tree.delete(*self.invoice_items_tree.get_children())
        self.update_invoice_product_choices()
        if invoice:
            self.invoice_items = [dict(item) for item in invoice.items]
            self.refresh_invoice_items()
        self.update_invoice_totals()
        self.show_page(self.invoice_page)

    def add_invoice_item(self):
        label = self.invoice_product_var.get()
        item = self.invoice_product_options.get(label)
        if item is None:
            messagebox.showwarning(
                "Pilih Produk", "Pilih produk yang akan dimasukkan.", parent=self.root
            )
            return
        try:
            quantity = int(self.invoice_quantity_var.get())
            if quantity < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Jumlah Tidak Valid", "Jumlah produk harus bilangan bulat minimal 1.",
                parent=self.root,
            )
            return
        self.invoice_items.append({
            "product_id": item["product_id"],
            "name": item["name"],
            "price": item["price"],
            "quantity": quantity,
        })
        self.refresh_invoice_items()

    def remove_invoice_item(self):
        selected = self.invoice_items_tree.selection()
        if not selected:
            messagebox.showwarning(
                "Pilih Produk", "Pilih produk invoice yang akan dihapus.",
                parent=self.root,
            )
            return
        index = int(selected[0])
        del self.invoice_items[index]
        self.refresh_invoice_items()

    def refresh_invoice_items(self):
        self.invoice_items_tree.delete(*self.invoice_items_tree.get_children())
        for index, item in enumerate(self.invoice_items):
            line_total = item["price"] * item["quantity"]
            self.invoice_items_tree.insert(
                "", "end", iid=str(index),
                values=(
                    item["product_id"], item["name"], format_rupiah(item["price"]),
                    item["quantity"], format_rupiah(line_total),
                ),
            )
        self.update_invoice_totals()

    def update_invoice_totals(self, *_):
        subtotal = sum(item["price"] * item["quantity"] for item in self.invoice_items)
        try:
            discount = int(self.invoice_discount_var.get() or 0)
        except ValueError:
            discount = 0
        total = subtotal * (100 - discount) / 100
        self.invoice_subtotal_label.config(text=f"Subtotal: {format_rupiah(subtotal)}")
        self.invoice_total_label.config(text=f"Total: {format_rupiah(total)}")

    def save_invoice(self):
        try:
            discount = int(self.invoice_discount_var.get() or 0)
            if self.editing_invoice:
                self.invoice_manager.update_invoice(
                    self.editing_invoice.invoice_id,
                    self.invoice_customer_var.get(),
                    self.invoice_items,
                    discount,
                    self.invoice_paid_var.get(),
                )
                message = "Invoice berhasil diperbarui."
            else:
                self.invoice_manager.create_invoice(
                    self.invoice_customer_var.get(),
                    self.invoice_items,
                    discount,
                    self.invoice_paid_var.get(),
                )
                message = "Invoice berhasil disimpan."
        except (ValueError, InvoiceStorageError) as error:
            messagebox.showerror("Gagal Menyimpan Invoice", str(error), parent=self.root)
            return
        self.update_invoice_history()
        self.show_invoice_history()
        messagebox.showinfo("Berhasil", message, parent=self.root)

    def update_invoice_history(self):
        sort_keys = {
            "Tanggal": lambda invoice: self._invoice_date_sort_key(
                invoice.created_at
            ),
            "Nama Pelanggan": lambda invoice: invoice.customer_name.casefold(),
            "Total Pembayaran": lambda invoice: invoice.total,
        }
        invoices = sorted(
            self.invoice_manager.get_all(),
            key=sort_keys[self.invoice_sort_var.get()],
            reverse=self.invoice_order_var.get() == "Descending",
        )
        self.invoice_summary_cards["Total Invoice Keseluruhan"].config(
            text=(
                f"{self.invoice_manager.total_count()} invoice | "
                f"{format_rupiah(self.invoice_manager.total_amount())}"
            )
        )
        self.invoice_summary_cards["Belum Dibayar"].config(
            text=(
                f"{self.invoice_manager.unpaid_count()} invoice | "
                f"{format_rupiah(self.invoice_manager.unpaid_amount())}"
            )
        )
        self.invoice_summary_cards["Total Income (Semua Invoice)"].config(
            text=format_rupiah(self.invoice_manager.income_amount())
        )
        self.invoice_history_tree.delete(*self.invoice_history_tree.get_children())
        for invoice in invoices:
            self.invoice_history_tree.insert(
                "", "end", iid=invoice.invoice_id,
                tags=("unpaid",) if not invoice.paid else (),
                values=(
                    invoice.invoice_id,
                    invoice.customer_name,
                    self._format_invoice_time(invoice.created_at),
                    format_rupiah(invoice.total),
                    "Lunas" if invoice.paid else "Belum lunas",
                ),
            )
        self.invoice_detail_tree.delete(*self.invoice_detail_tree.get_children())

    @staticmethod
    def _invoice_date_sort_key(value):
        try:
            return (0, datetime.fromisoformat(value).timestamp())
        except ValueError:
            return (1, value.casefold())

    @staticmethod
    def _format_invoice_time(value):
        try:
            return datetime.fromisoformat(value).astimezone().strftime("%d-%m-%Y %H:%M")
        except ValueError:
            return value

    def show_selected_invoice_items(self, _event=None):
        self.invoice_detail_tree.delete(*self.invoice_detail_tree.get_children())
        selected = self.invoice_history_tree.selection()
        invoice = self.invoice_manager.find_by_id(selected[0]) if selected else None
        if invoice is None:
            return
        for item in invoice.items:
            self.invoice_detail_tree.insert(
                "", "end",
                values=(
                    item["name"], format_rupiah(item["price"]), item["quantity"],
                    format_rupiah(item["price"] * item["quantity"]),
                ),
            )

    def get_selected_invoice(self):
        selected = self.invoice_history_tree.selection()
        if not selected:
            messagebox.showwarning(
                "Pilih Invoice", "Pilih invoice di daftar terlebih dahulu.",
                parent=self.root,
            )
            return None
        return self.invoice_manager.find_by_id(selected[0])

    def edit_selected_invoice(self):
        invoice = self.get_selected_invoice()
        if invoice:
            self.show_invoice_create(invoice)

    @staticmethod
    def _build_invoice_text(invoice):
        separator = "=" * 58
        subtotal = invoice.subtotal
        discount_amount = subtotal * invoice.discount / 100
        lines = [
            separator,
            "                         BUZINICE",
            "                    INVOICE PENJUALAN",
            separator,
            f"No. Invoice       : {invoice.invoice_id}",
            f"Tanggal           : {BuziniceApp._format_invoice_time(invoice.created_at)}",
            f"Pelanggan         : {invoice.customer_name}",
            "",
            "-" * 58,
            "RINCIAN PRODUK",
            "-" * 58,
        ]
        for item in invoice.items:
            line_total = item["price"] * item["quantity"]
            lines.extend((
                f"{item['product_id']} - {item['name']}",
                f"  {item['quantity']} x {format_rupiah(item['price'])}"
                f" = {format_rupiah(line_total)}",
            ))
        lines.extend((
            "-" * 58,
            f"{'Subtotal':<24}: {format_rupiah(subtotal)}",
            f"{f'Diskon ({invoice.discount}%)':<24}: "
            f"-{format_rupiah(discount_amount)}",
            f"{'TOTAL PEMBAYARAN':<24}: {format_rupiah(invoice.total)}",
            "",
            f"Status Pembayaran : {'LUNAS' if invoice.paid else 'BELUM LUNAS'}",
            separator,
            "Terima kasih telah berbelanja.",
        ))
        return "\n".join(lines) + "\n"

    def save_selected_invoice_txt(self):
        invoice = self.get_selected_invoice()
        if invoice is None:
            return
        filepath = filedialog.asksaveasfilename(
            parent=self.root,
            title="Simpan Invoice sebagai TXT",
            initialfile=f"Invoice-{invoice.invoice_id}.txt",
            defaultextension=".txt",
            filetypes=(("File teks", "*.txt"),),
        )
        if not filepath:
            return
        try:
            with open(filepath, "w", encoding="utf-8") as file:
                file.write(self._build_invoice_text(invoice))
        except OSError as error:
            messagebox.showerror(
                "Gagal Menyimpan Invoice", str(error), parent=self.root
            )
            return
        messagebox.showinfo(
            "Berhasil", f"Invoice disimpan ke:\n{filepath}", parent=self.root
        )

    def delete_selected_invoice(self):
        invoice = self.get_selected_invoice()
        if invoice is None:
            return
        if not messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Yakin ingin menghapus invoice {invoice.invoice_id}?",
            parent=self.root,
        ):
            return
        try:
            self.invoice_manager.delete_invoice(invoice.invoice_id)
        except (ValueError, InvoiceStorageError) as error:
            messagebox.showerror("Gagal Menghapus Invoice", str(error), parent=self.root)
            return
        self.update_invoice_history()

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
        self.sort_desc = self.order_var.get() == "Descending"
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
            "Descending" if self.sort_desc else "Ascending"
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

    # ---------- Navigasi halaman ----------
    def show_report(self):
        self.update_report_page()
        self.show_page(self.report_page)

    def show_main_page(self):
        self.show_page(self.main_page)

    def show_invoice_history(self):
        self.update_invoice_history()
        self.show_page(self.invoice_history_page)

    def show_page(self, page):
        for existing_page in (
            self.main_page,
            self.report_page,
            self.invoice_page,
            self.invoice_history_page,
        ):
            existing_page.pack_forget()
        page.pack(fill="both", expand=True)

    def run(self):
        self.root.mainloop()
