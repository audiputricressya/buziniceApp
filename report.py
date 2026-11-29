"""Pembuatan laporan dan statistik inventaris Buzinice."""

import os
from datetime import datetime

from product import format_rupiah

REPORT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data", "laporan_inventaris.txt"
)


def build_report(inventory):
    """Menyusun laporan inventaris dalam bentuk teks."""
    garis = "=" * 56
    waktu = datetime.now().strftime("%d-%m-%Y %H:%M")
    lines = [
        garis,
        "  LAPORAN INVENTARIS BUZINICE",
        f"  Dibuat pada: {waktu}",
        garis,
        "",
        "RINGKASAN",
        f"  Total produk      : {inventory.total_products()}",
        f"  Total stok        : {inventory.total_stock()}",
        f"  Nilai persediaan  : {format_rupiah(inventory.total_value())}",
        f"  Rata-rata harga   : {format_rupiah(inventory.average_price())}",
        f"  Kondisi           : {inventory.condition()}",
    ]

    mahal = inventory.highest_price()
    if mahal:
        lines.append(f"  Harga tertinggi   : {mahal.name} ({format_rupiah(mahal.price)})")

    lines.append("")
    lines.append("RINGKASAN PER KATEGORI")
    summary = inventory.category_summary()
    if not summary:
        lines.append("  (belum ada data)")
    for kategori, data in summary.items():
        lines.append(
            f"  {kategori:<14} {data['jumlah']} produk | "
            f"stok {data['stok']} | nilai {format_rupiah(data['nilai'])}"
        )

    lines.append("")
    lines.append("STOK MENIPIS (1 - %d)" % inventory.LOW_STOCK_LIMIT)
    low = inventory.low_stock_products()
    if not low:
        lines.append("  Tidak ada.")
    for product in low:
        lines.append(f"  - {product.product_id} {product.name} (sisa {product.stock})")

    lines.append("")
    lines.append("STOK HABIS")
    empty = inventory.out_of_stock_products()
    if not empty:
        lines.append("  Tidak ada.")
    for product in empty:
        lines.append(f"  - {product.product_id} {product.name}")

    lines.append("")
    lines.append(garis)
    return "\n".join(lines)


def save_report(inventory, filepath=REPORT_PATH):
    """Menyimpan laporan ke file teks; mengembalikan lokasi file."""
    folder = os.path.dirname(filepath)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as file:
        file.write(build_report(inventory))
    return filepath
