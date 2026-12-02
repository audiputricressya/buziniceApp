"""Pengujian sederhana Buzinice. Jalankan: python -m unittest -v"""

import csv
import json
import os
import tempfile
import unittest

from product import Product
from inventory import Inventory
from invoice import InvoiceManager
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
        self.inventory.update_product("P003", stock=3)
        
        self.assertEqual(
        [p.product_id for p in self.inventory.low_stock_products()],
        ["P003"]
    )
        
        self.assertEqual(
        [p.product_id for p in self.inventory.out_of_stock_products()],
        ["P002"]
    )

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


class InvoiceTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "invoices.csv")
        self.manager = InvoiceManager(self.path)
        self.item = {
            "product_id": "P001",
            "name": "Buku Tulis",
            "price": 100,
            "quantity": 2,
        }

    def tearDown(self):
        self.folder.cleanup()

    def test_invoice_otomatis_dihitung_disimpan_dan_dimuat(self):
        paid = self.manager.create_invoice("Ayu", [self.item], discount=25, paid=True)
        unpaid = self.manager.create_invoice(
            "Budi",
            [{"product_id": "P002", "name": "Pulpen", "price": 50, "quantity": 1}],
        )

        self.assertEqual(paid.invoice_id, "INV-0001")
        self.assertEqual(paid.total, 150)
        self.assertTrue(paid.created_at)
        self.assertEqual(self.manager.total_amount(), 200)
        self.assertEqual(self.manager.total_count(), 2)
        self.assertEqual(self.manager.unpaid_amount(), 50)
        self.assertEqual(self.manager.unpaid_count(), 1)
        self.assertEqual(self.manager.income_amount(), 150)

        loaded = InvoiceManager(self.path)
        self.assertEqual(len(loaded.get_all()), 2)
        self.assertEqual(loaded.find_by_id(unpaid.invoice_id).total, 50)
        with open(self.path, "r", newline="", encoding="utf-8") as file:
            saved_row = next(csv.DictReader(file))
            self.assertEqual(saved_row["invoice_id"], "INV-0001")
            self.assertEqual(saved_row["discount_percent"], "25")

    def test_invoice_dapat_diubah_dan_dihapus(self):
        invoice = self.manager.create_invoice("Ayu", [self.item])
        created_at = invoice.created_at
        updated = self.manager.update_invoice(
            invoice.invoice_id, "Ayu Putri", [self.item], discount=10, paid=True
        )

        self.assertEqual(updated.customer_name, "Ayu Putri")
        self.assertEqual(updated.created_at, created_at)
        self.assertEqual(updated.total, 180)
        self.manager.delete_invoice(invoice.invoice_id)
        self.assertEqual(self.manager.get_all(), [])

    def test_diskon_di_luar_persen_bulat_0_sampai_100_ditolak(self):
        with self.assertRaises(ValueError):
            self.manager.create_invoice("Ayu", [self.item], discount=101)
        with self.assertRaises(ValueError):
            self.manager.create_invoice("Ayu", [self.item], discount=2.5)

    def test_data_json_lama_dimigrasikan_ke_csv(self):
        legacy_path = os.path.join(self.folder.name, "invoices.json")
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("invoice_id,customer_name,created_at,items,discount,paid\n")
        with open(legacy_path, "w", encoding="utf-8") as file:
            json.dump([{
                "invoice_id": "INV-0007",
                "customer_name": "Ayu",
                "created_at": "2026-12-02T12:00:00+07:00",
                "items": [self.item],
                "discount": 50,
                "paid": True,
            }], file)

        migrated = InvoiceManager(self.path)
        self.assertEqual(migrated.get_all()[0].invoice_id, "INV-0007")
        self.assertEqual(migrated.get_all()[0].discount, 25)
        self.assertEqual(migrated.get_all()[0].total, 150)
        self.assertTrue(os.path.exists(self.path))
        self.assertTrue(os.path.exists(legacy_path + ".migrated"))
        with open(self.path, "r", newline="", encoding="utf-8") as file:
            self.assertEqual(next(csv.DictReader(file))["paid"], "true")


if __name__ == "__main__":
    unittest.main()
