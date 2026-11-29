"""Pengujian sederhana Buzinice. Jalankan: python -m unittest -v"""

import os
import tempfile
import unittest

from product import Product
from inventory import Inventory
from storage import Storage
from report import build_report, save_report


class BuziniceTest(unittest.TestCase):
    def setUp(self):
        # setiap test memakai folder sementara agar data asli tidak terganggu
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "products.csv")
        self.inventory = Inventory(Storage(self.path))

    def tearDown(self):
        self.folder.cleanup()

    # ---------- Validasi ----------
    def test_harga_negatif_ditolak(self):
        with self.assertRaises(ValueError):
            Product("X1", "Barang", "Umum", -1, 5)

    def test_stok_negatif_ditolak(self):
        with self.assertRaises(ValueError):
            Product("X1", "Barang", "Umum", 1000, -5)

    def test_harga_bukan_angka_ditolak(self):
        with self.assertRaises(ValueError):
            Product("X1", "Barang", "Umum", "abc", 5)

    def test_id_duplikat_ditolak(self):
        with self.assertRaises(ValueError):
            self.inventory.add_product(Product("P001", "Lain", "Umum", 1000, 1))

    # ---------- CRUD ----------
    def test_tambah_produk(self):
        self.inventory.add_product(Product("P100", "Penghapus", "Alat Tulis", 2000, 8))
        self.assertIsNotNone(self.inventory.find_by_id("P100"))

    def test_id_produk_berikutnya_mengikuti_nomor_terbesar(self):
        self.inventory.add_product(Product("P010", "Penghapus", "Alat Tulis", 2000, 8))
        self.assertEqual(self.inventory.next_product_id(), "P011")

    def test_id_produk_berikutnya_memakai_nomor_awal_jika_kosong(self):
        for product in list(self.inventory.get_all_products()):
            self.inventory.remove_product(product.product_id)
        self.assertEqual(self.inventory.next_product_id(), "P001")

    def test_ubah_produk_dengan_kwargs(self):
        self.inventory.update_product("P001", price=7000, stock=15)
        product = self.inventory.find_by_id("P001")
        self.assertEqual(product.price, 7000)
        self.assertEqual(product.stock, 15)

    def test_ubah_produk_tidak_valid_tidak_mengubah_data(self):
        with self.assertRaises(ValueError):
            self.inventory.update_product("P001", price=9000, stock=-1)
        self.assertEqual(self.inventory.find_by_id("P001").price, 5000)

    def test_hapus_produk(self):
        self.inventory.remove_product("P001")
        self.assertIsNone(self.inventory.find_by_id("P001"))

    # ---------- Cari & urut ----------
    def test_cari_berdasarkan_kategori(self):
        hasil = self.inventory.search_products("aksesori")
        self.assertEqual([p.product_id for p in hasil], ["P003"])

    def test_urut_harga_turun(self):
        hasil = self.inventory.sort_products("price", descending=True)
        harga = [p.price for p in hasil]
        self.assertEqual(harga, sorted(harga, reverse=True))

    def test_urut_nama_naik(self):
        hasil = self.inventory.sort_products("name")
        nama = [p.name.lower() for p in hasil]
        self.assertEqual(nama, sorted(nama))

    # ---------- File CSV ----------
    def test_data_tersimpan_dan_dimuat_ulang(self):
        self.inventory.add_product(Product("P100", "Penghapus", "Alat Tulis", 2000, 8))
        baru = Inventory(Storage(self.path))
        self.assertIsNotNone(baru.find_by_id("P100"))

    def test_file_rusak_memakai_data_awal(self):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("isi,tidak,sesuai\n1,2,3\n")
        baru = Inventory(Storage(self.path))
        self.assertEqual(baru.total_products(), 3)
        self.assertTrue(os.path.exists(self.path + ".bak"))

    # ---------- Statistik & laporan ----------
    def test_statistik_data_awal(self):
        # 5000x10 + 3000x20 + 15000x5 = 185000
        self.assertEqual(self.inventory.total_value(), 185000)
        self.assertEqual(self.inventory.total_stock(), 35)

    def test_stok_menipis_dan_habis(self):
        self.inventory.update_product("P002", stock=0)
        self.assertEqual([p.product_id for p in self.inventory.low_stock_products()], ["P003"])
        self.assertEqual([p.product_id for p in self.inventory.out_of_stock_products()], ["P002"])

    def test_ringkasan_kategori(self):
        ringkasan = self.inventory.category_summary()
        self.assertEqual(ringkasan["Alat Tulis"]["jumlah"], 2)

    def test_laporan_disimpan_ke_file(self):
        lokasi = os.path.join(self.folder.name, "laporan.txt")
        save_report(self.inventory, lokasi)
        with open(lokasi, "r", encoding="utf-8") as file:
            self.assertIn("LAPORAN INVENTARIS BUZINICE", file.read())
        self.assertIn("Total produk", build_report(self.inventory))

    def test_log_aktivitas_tercatat(self):
        self.inventory.remove_product("P001")
        log_path = os.path.join(self.folder.name, "activity_log.txt")
        with open(log_path, "r", encoding="utf-8") as file:
            self.assertIn("HAPUS P001", file.read())


if __name__ == "__main__":
    unittest.main()
