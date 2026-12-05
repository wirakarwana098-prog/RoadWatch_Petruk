import os
import tempfile
import unittest

from roadwatch import algoritma, services, storage
from roadwatch.validasi import (
    validasi_tingkat,
    validasi_foto,
    validasi_password,
    validasi_teks,
)


class TestValidasi(unittest.TestCase):
    def test_tingkat_valid(self):
        self.assertEqual(validasi_tingkat("berat"), "Berat")

    def test_tingkat_tidak_valid(self):
        with self.assertRaises(ValueError):
            validasi_tingkat("parah")

    def test_teks_dengan_pipa_ditolak(self):
        with self.assertRaises(ValueError):
            validasi_teks("jalan|rusak", "Nama jalan")

    def test_foto_tidak_valid(self):
        with self.assertRaises(ValueError):
            validasi_foto("gambar.gif")

    def test_password_pendek(self):
        with self.assertRaises(ValueError):
            validasi_password("123")


class TestAlgoritma(unittest.TestCase):
    def setUp(self):
        self.data = [
            {"kode": "RW-0003", "jumlah_pelapor": 4, "skor": 34},
            {"kode": "RW-0001", "jumlah_pelapor": 2, "skor": 22},
            {"kode": "RW-0002", "jumlah_pelapor": 9, "skor": 39},
        ]

    def test_linear_search_ditemukan(self):
        hasil = algoritma.linear_search_kode(self.data, "RW-0002")
        self.assertIsNotNone(hasil)
        self.assertEqual(hasil["kode"], "RW-0002")

    def test_linear_search_tidak_ditemukan(self):
        self.assertIsNone(algoritma.linear_search_kode(self.data, "RW-9999"))

    def test_binary_search_ditemukan(self):
        terurut = algoritma.insertion_sort_kode(self.data)
        hasil = algoritma.binary_search_kode(terurut, "RW-0003")
        self.assertIsNotNone(hasil)
        self.assertEqual(hasil["kode"], "RW-0003")

    def test_bubble_sort_menurun(self):
        hasil = algoritma.bubble_sort_prioritas(self.data)
        self.assertEqual(hasil[0]["jumlah_pelapor"], 9)

    def test_selection_sort_menurun(self):
        hasil = algoritma.selection_sort_prioritas(self.data)
        self.assertEqual(hasil[-1]["jumlah_pelapor"], 2)

    def test_total_pelapor_rekursif(self):
        self.assertEqual(algoritma.total_pelapor_rekursif(self.data), 15)


class TestServices(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.asli_laporan = storage.FILE_LAPORAN
        self.asli_pengguna = storage.FILE_PENGGUNA
        self.asli_tl = storage.FILE_TINDAK_LANJUT
        self.asli_log = storage.FILE_LOG

        storage.FILE_LAPORAN = os.path.join(self.tmpdir.name, "laporan.txt")
        storage.FILE_PENGGUNA = os.path.join(self.tmpdir.name, "pengguna.txt")
        storage.FILE_TINDAK_LANJUT = os.path.join(self.tmpdir.name, "tindak_lanjut.txt")
        storage.FILE_LOG = os.path.join(self.tmpdir.name, "aktivitas.log")
        storage.pastikan_direktori_dan_file()

    def tearDown(self):
        storage.FILE_LAPORAN = self.asli_laporan
        storage.FILE_PENGGUNA = self.asli_pengguna
        storage.FILE_TINDAK_LANJUT = self.asli_tl
        storage.FILE_LOG = self.asli_log
        self.tmpdir.cleanup()

    def test_kirim_laporan_baru(self):
        res = services.kirim_laporan("Jl. Test Baru", "Rajabasa", "berat", "a.jpg")
        self.assertFalse(res["duplikat"])
        self.assertEqual(res["kode"], "RW-0004")

    def test_laporan_lokasi_sama_digabung(self):
        res1 = services.kirim_laporan("Jl. Test Gabung", "Rajabasa", "berat", "a.jpg")
        res2 = services.kirim_laporan("Jl. Test Gabung", "Rajabasa", "ringan", "b.jpg")
        self.assertTrue(res2["duplikat"])
        self.assertEqual(res1["kode"], res2["kode"])
        detail = services.lacak_detail_laporan(res1["kode"])["laporan"]
        self.assertEqual(detail["jumlah_pelapor"], 2)

    def test_skor_prioritas(self):
        self.assertEqual(services.hitung_skor("Berat", 3), 33)

    def test_verifikasi_ubah_status(self):
        kode = services.kirim_laporan("Jl. Verif", "Rajabasa", "berat", "a.jpg")["kode"]
        services.verifikasi_laporan(kode, True, "Petugas Uji")
        detail = services.lacak_detail_laporan(kode)["laporan"]
        self.assertEqual(detail["status"], "Terverifikasi")

    def test_verifikasi_ulang_ditolak(self):
        kode = services.kirim_laporan("Jl. Tolak", "Rajabasa", "berat", "a.jpg")["kode"]
        services.verifikasi_laporan(kode, True, "Petugas Uji")
        with self.assertRaises(ValueError):
            services.verifikasi_laporan(kode, False, "Petugas Uji")

    def test_login_berhasil(self):
        self.assertIsNotNone(services.autentikasi_pengguna("admin", "admin123"))

    def test_login_gagal(self):
        self.assertIsNone(services.autentikasi_pengguna("admin", "salah"))


if __name__ == "__main__":
    unittest.main()