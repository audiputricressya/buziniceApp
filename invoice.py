"""Model dan penyimpanan invoice Buzinice."""

import csv
import json
import math
import os
from datetime import datetime


DEFAULT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data", "invoices.csv"
)
FIELDNAMES = [
    "invoice_id", "customer_name", "created_at", "items",
    "discount_percent", "paid",
]


class InvoiceStorageError(Exception):
    """Dilempar ketika data invoice tidak dapat dibaca atau disimpan."""


class Invoice:
    """Mewakili invoice dengan snapshot produk saat transaksi dibuat."""

    def __init__(
        self, invoice_id, customer_name, created_at, items, discount=0, paid=False
    ):
        self.invoice_id = str(invoice_id).strip()
        self.customer_name = str(customer_name).strip()
        self.created_at = str(created_at).strip()
        self.items = [self._validate_item(item) for item in items]
        self.discount = self._to_discount_percent(discount)
        if not isinstance(paid, bool):
            raise ValueError("Status pembayaran tidak valid.")
        self.paid = paid
        self.validate()

    @staticmethod
    def _to_amount(value, label):
        try:
            amount = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{label} harus berupa angka.")
        if not math.isfinite(amount):
            raise ValueError(f"{label} harus berupa angka yang valid.")
        if amount < 0:
            raise ValueError(f"{label} tidak boleh negatif.")
        return amount

    @staticmethod
    def _to_discount_percent(value):
        text = str(value).strip()
        if not text.isdigit():
            raise ValueError("Diskon harus berupa persentase bilangan bulat.")
        discount = int(text)
        if discount > 100:
            raise ValueError("Diskon harus berada di antara 0 sampai 100 persen.")
        return discount

    @classmethod
    def _validate_item(cls, item):
        if not isinstance(item, dict):
            raise ValueError("Data produk invoice tidak valid.")
        product_id = str(item.get("product_id", "")).strip()
        name = str(item.get("name", "")).strip()
        price = cls._to_amount(item.get("price"), "Harga produk")
        try:
            quantity_value = float(item.get("quantity"))
        except (TypeError, ValueError):
            raise ValueError("Jumlah produk harus berupa angka bulat.")
        if (
            not math.isfinite(quantity_value)
            or quantity_value != int(quantity_value)
            or quantity_value < 1
        ):
            raise ValueError("Jumlah produk minimal 1 dan harus berupa angka bulat.")
        if not product_id or not name:
            raise ValueError("Produk invoice harus memiliki ID dan nama.")
        return {
            "product_id": product_id,
            "name": name,
            "price": price,
            "quantity": int(quantity_value),
        }

    def validate(self):
        if not self.invoice_id:
            raise ValueError("ID invoice tidak boleh kosong.")
        if not self.customer_name:
            raise ValueError("Nama pelanggan tidak boleh kosong.")
        if not self.created_at:
            raise ValueError("Tanggal invoice tidak boleh kosong.")
        if not self.items:
            raise ValueError("Invoice harus memiliki minimal satu produk.")
    @property
    def subtotal(self):
        return sum(item["price"] * item["quantity"] for item in self.items)

    @property
    def total(self):
        return self.subtotal * (100 - self.discount) / 100

    def to_dict(self):
        return {
            "invoice_id": self.invoice_id,
            "customer_name": self.customer_name,
            "created_at": self.created_at,
            "items": self.items,
            "discount_percent": self.discount,
            "paid": self.paid,
        }


class InvoiceManager:
    """Mengelola invoice dan menyimpannya secara persisten dalam CSV."""

    def __init__(self, filepath=DEFAULT_PATH):
        self.filepath = filepath
        self.invoices = []
        self.load()

    def load(self):
        if not os.path.exists(self.filepath):
            legacy_path = os.path.splitext(self.filepath)[0] + ".json"
            if os.path.exists(legacy_path):
                self._migrate_legacy_json(legacy_path)
                return
            self.invoices = []
            return
        try:
            with open(self.filepath, "r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                if reader.fieldnames is None:
                    raise ValueError("Header file CSV invoice tidak sesuai.")
                fields = set(reader.fieldnames)
                discount_field = (
                    "discount_percent"
                    if "discount_percent" in fields
                    else "discount"
                )
                required = set(FIELDNAMES) - {"discount_percent"}
                if required - fields or discount_field not in fields:
                    raise ValueError("Header file CSV invoice tidak sesuai.")
                self.invoices = []
                for row in reader:
                    paid = row["paid"].strip().lower()
                    if paid not in ("true", "false"):
                        raise ValueError(f"Status pembayaran tidak valid: {paid}")
                    items = json.loads(row["items"])
                    discount = row[discount_field]
                    if discount_field == "discount":
                        discount = self._percent_from_legacy_amount(items, discount)
                    self.invoices.append(Invoice(
                        row["invoice_id"],
                        row["customer_name"],
                        row["created_at"],
                        items,
                        discount,
                        paid == "true",
                    ))
            if not self.invoices:
                legacy_path = os.path.splitext(self.filepath)[0] + ".json"
                if os.path.exists(legacy_path):
                    self._migrate_legacy_json(legacy_path)
        except (
            OSError,
            UnicodeDecodeError,
            csv.Error,
            json.JSONDecodeError,
            KeyError,
            TypeError,
            ValueError,
        ) as error:
            raise InvoiceStorageError(f"Gagal membaca file CSV invoice: {error}")

    def _migrate_legacy_json(self, filepath):
        self._load_legacy_json(filepath)
        self.save()
        archive_path = filepath + ".migrated"
        suffix = 1
        while os.path.exists(archive_path):
            archive_path = f"{filepath}.migrated.{suffix}"
            suffix += 1
        try:
            os.replace(filepath, archive_path)
        except OSError as error:
            raise InvoiceStorageError(
                f"Invoice sudah dikonversi, tetapi file lama tidak dapat "
                f"diarsipkan: {error}"
            )

    def _load_legacy_json(self, filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, list):
                raise ValueError("Format data lama harus berupa daftar invoice.")
            self.invoices = [
                Invoice(
                    item["invoice_id"],
                    item["customer_name"],
                    item["created_at"],
                    item["items"],
                    self._percent_from_legacy_amount(
                        item["items"], item.get("discount", 0)
                    ),
                    item.get("paid", False),
                )
                for item in data
            ]
        except (
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            KeyError,
            TypeError,
            ValueError,
        ) as error:
            raise InvoiceStorageError(f"Gagal membaca data invoice lama: {error}")

    @staticmethod
    def _percent_from_legacy_amount(items, discount_amount):
        amount = Invoice._to_amount(discount_amount, "Diskon lama")
        subtotal = sum(
            float(item["price"]) * int(item["quantity"]) for item in items
        )
        if subtotal == 0:
            if amount == 0:
                return 0
            raise ValueError("Diskon data lama tidak valid.")
        return min(100, round(amount * 100 / subtotal))

    def save(self):
        temp_path = self.filepath + ".tmp"
        try:
            folder = os.path.dirname(self.filepath)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(temp_path, "w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
                writer.writeheader()
                for invoice in self.invoices:
                    row = invoice.to_dict()
                    row["items"] = json.dumps(row["items"], ensure_ascii=False)
                    row["paid"] = str(row["paid"]).lower()
                    writer.writerow(row)
            os.replace(temp_path, self.filepath)
        except OSError as error:
            raise InvoiceStorageError(f"Gagal menyimpan file CSV invoice: {error}")

    def get_all(self):
        return list(self.invoices)

    def find_by_id(self, invoice_id):
        for invoice in self.invoices:
            if invoice.invoice_id.lower() == str(invoice_id).strip().lower():
                return invoice
        return None

    def next_invoice_id(self):
        numbers = []
        for invoice in self.invoices:
            prefix, separator, number = invoice.invoice_id.rpartition("-")
            if prefix.upper() == "INV" and separator and number.isdigit():
                numbers.append(int(number))
        return f"INV-{max(numbers, default=0) + 1:04d}"

    def _save_after_change(self, previous):
        try:
            self.save()
        except InvoiceStorageError:
            self.invoices = previous
            raise

    def create_invoice(self, customer_name, items, discount=0, paid=False):
        invoice = Invoice(
            self.next_invoice_id(),
            customer_name,
            datetime.now().astimezone().isoformat(timespec="seconds"),
            items,
            discount,
            paid,
        )
        previous = list(self.invoices)
        self.invoices.append(invoice)
        self._save_after_change(previous)
        return invoice

    def update_invoice(self, invoice_id, customer_name, items, discount=0, paid=False):
        current = self.find_by_id(invoice_id)
        if current is None:
            raise ValueError("Invoice tidak ditemukan.")
        updated = Invoice(
            current.invoice_id,
            customer_name,
            current.created_at,
            items,
            discount,
            paid,
        )
        previous = list(self.invoices)
        self.invoices[self.invoices.index(current)] = updated
        self._save_after_change(previous)
        return updated

    def delete_invoice(self, invoice_id):
        invoice = self.find_by_id(invoice_id)
        if invoice is None:
            raise ValueError("Invoice tidak ditemukan.")
        previous = list(self.invoices)
        self.invoices.remove(invoice)
        self._save_after_change(previous)
        return invoice

    def total_amount(self):
        return sum(invoice.total for invoice in self.invoices)

    def total_count(self):
        return len(self.invoices)

    def unpaid_amount(self):
        return sum(invoice.total for invoice in self.invoices if not invoice.paid)

    def unpaid_count(self):
        return sum(not invoice.paid for invoice in self.invoices)

    def income_amount(self):
        return sum(invoice.total for invoice in self.invoices if invoice.paid)
