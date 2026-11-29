import os

from product import Product
from storage import Storage, StorageError


class Inventory:
    """Menyimpan dan mengelola kumpulan objek Product (CRUD, cari, urut)."""

    # Kunci pengurutan: setiap kunci dipetakan ke fungsi lambda.
    SORT_KEYS = {
        "name": lambda product: product.name.lower(),
        "price": lambda product: product.price,
        "stock": lambda product: product.stock,
    }

    # Produk dengan stok 1 sampai batas ini dianggap "menipis".
    LOW_STOCK_LIMIT = 5

    def __init__(self, storage=None):
        self.storage = storage or Storage()
        self.products = []
        self.messages = []
        self.load_data()

    # ---------- File handling ----------
    def load_data(self):
        """Memuat data dari file; memakai data awal jika file hilang/rusak."""
        try:
            loaded = self.storage.load()
        except FileNotFoundError:
            self.messages.append("File data belum ada, dibuat dengan data awal.")
            self.load_sample_data()
            return
        except StorageError as error:
            self.messages.append(f"File data rusak ({error}).")
            self.backup_corrupt_file()
            self.load_sample_data()
            return

        self.messages.extend(self.storage.warnings)
        for product in loaded:
            try:
                self._insert(product)
            except ValueError as error:
                self.messages.append(f"Produk dilewati: {error}")

    def backup_corrupt_file(self):
        """Mengganti nama file rusak menjadi .bak agar tidak tertimpa."""
        backup_path = self.storage.filepath + ".bak"
        try:
            os.replace(self.storage.filepath, backup_path)
            self.messages.append(f"File rusak disimpan sebagai {backup_path}.")
        except OSError:
            self.messages.append("File rusak tidak dapat dicadangkan.")

    def save(self):
        """Menyimpan data ke file; mengembalikan True jika berhasil."""
        try:
            self.storage.save(self.products)
            return True
        except StorageError as error:
            self.messages.append(str(error))
            return False

    def load_sample_data(self):
        """Mengisi data produk awal lalu menyimpannya ke file."""
        for product in (
            Product("P001", "Buku Tulis", "Alat Tulis", 5000, 10),
            Product("P002", "Pulpen", "Alat Tulis", 3000, 20),
            Product("P003", "Botol Minum", "Aksesori", 15000, 5),
        ):
            self._insert(product)
        self.save()

    def pop_messages(self):
        """Mengambil lalu mengosongkan pesan peringatan."""
        messages, self.messages = self.messages, []
        return messages

    # ---------- Pencarian ID ----------
    def find_by_id(self, product_id):
        """Mencari produk berdasarkan ID; None jika tidak ada."""
        for product in self.products:
            if product.product_id.lower() == str(product_id).strip().lower():
                return product
        return None

    def next_product_id(self):
        """Membuat ID berikutnya dari nomor ID produk terbesar yang tersimpan."""
        existing_numbers = []
        for product in self.products:
            product_id = product.product_id.strip()
            if (
                len(product_id) > 1
                and product_id[0].upper() == "P"
                and product_id[1:].isdigit()
            ):
                existing_numbers.append(int(product_id[1:]))
        return f"P{max(existing_numbers, default=0) + 1:03d}"

    # ---------- Create ----------
    def _insert(self, product):
        """Memasukkan produk ke daftar tanpa menyimpan ke file."""
        if not isinstance(product, Product):
            raise TypeError("Data yang ditambahkan harus berupa Product.")
        if self.find_by_id(product.product_id):
            raise ValueError(f"ID produk '{product.product_id}' sudah digunakan.")
        self.products.append(product)

    def add_product(self, product):
        """Menambahkan satu produk, mencegah ID duplikat, lalu menyimpan."""
        self._insert(product)
        self.save()
        self.storage.log(f"TAMBAH {product.product_id} - {product.name}")

    def add_products(self, *args):
        """Menambahkan banyak produk sekaligus menggunakan *args."""
        for product in args:
            self._insert(product)
        self.save()

    # ---------- Read ----------
    def get_all_products(self):
        """Mengembalikan seluruh produk."""
        return self.products

    # ---------- Update ----------
    def update_product(self, product_id, **kwargs):
        """Mengubah informasi produk menggunakan **kwargs."""
        product = self.find_by_id(product_id)
        if product is None:
            raise ValueError("Produk tidak ditemukan.")
        if not kwargs:
            raise ValueError("Tidak ada data yang diubah.")
        product.update(**kwargs)
        self.save()
        self.storage.log(f"UBAH {product.product_id} - {product.name}")
        return product

    # ---------- Delete ----------
    def remove_product(self, product_id):
        """Menghapus produk berdasarkan ID."""
        product = self.find_by_id(product_id)
        if product is None:
            raise ValueError("Produk tidak ditemukan.")
        self.products.remove(product)
        self.save()
        self.storage.log(f"HAPUS {product.product_id} - {product.name}")
        return product

    # ---------- Search & Sort ----------
    def search_products(self, keyword):
        """Mencari produk yang ID, nama, atau kategorinya memuat keyword."""
        keyword = str(keyword).strip().lower()
        if not keyword:
            return []
        return list(filter(
            lambda p: keyword in p.product_id.lower()
            or keyword in p.name.lower()
            or keyword in p.category.lower(),
            self.products,
        ))

    def sort_products(self, key, descending=False, products=None):
        """Mengurutkan produk berdasarkan name/price/stock (insertion sort).

        products boleh diisi daftar lain (misalnya hasil pencarian);
        jika kosong, seluruh produk yang diurutkan.
        """
        if key not in self.SORT_KEYS:
            raise ValueError("Kunci pengurutan harus name, price, atau stock.")
        get_value = self.SORT_KEYS[key]  # lambda sesuai kriteria

        result = list(self.products if products is None else products)
        for i in range(1, len(result)):
            current = result[i]
            j = i - 1
            while j >= 0:
                if descending:
                    must_move = get_value(result[j]) < get_value(current)
                else:
                    must_move = get_value(result[j]) > get_value(current)
                if not must_move:
                    break
                result[j + 1] = result[j]
                j -= 1
            result[j + 1] = current
        return result

    # ---------- Ringkasan ----------
    def total_products(self):
        return len(self.products)

    def total_stock(self):
        return sum(product.stock for product in self.products)

    def total_value(self):
        """Nilai seluruh persediaan (harga x stok)."""
        return sum(product.price * product.stock for product in self.products)

    # ---------- Statistik & stok (Progress 5) ----------
    def low_stock_products(self, limit=None):
        """Produk yang stoknya menipis (1 sampai limit)."""
        if limit is None:
            limit = self.LOW_STOCK_LIMIT
        return [p for p in self.products if 0 < p.stock <= limit]

    def out_of_stock_products(self):
        """Produk yang stoknya habis."""
        return [p for p in self.products if p.stock == 0]

    def average_price(self):
        """Rata-rata harga produk (0 jika belum ada produk)."""
        if not self.products:
            return 0
        return sum(p.price for p in self.products) / len(self.products)

    def category_summary(self):
        """Ringkasan per kategori: {kategori: {"jumlah", "stok", "nilai"}}."""
        summary = {}
        for product in self.products:
            data = summary.setdefault(
                product.category, {"jumlah": 0, "stok": 0, "nilai": 0}
            )
            data["jumlah"] += 1
            data["stok"] += product.stock
            data["nilai"] += product.price * product.stock
        return summary

    def highest_price(self):
        """Produk dengan harga tertinggi (None jika kosong)."""
        if not self.products:
            return None
        return max(self.products, key=lambda p: p.price)

    def condition(self):
        """Teks kondisi inventaris untuk dashboard."""
        low = len(self.low_stock_products())
        empty = len(self.out_of_stock_products())
        if low == 0 and empty == 0:
            return "Aman - semua stok mencukupi"
        return f"Perhatian - {low} stok menipis, {empty} stok habis"
