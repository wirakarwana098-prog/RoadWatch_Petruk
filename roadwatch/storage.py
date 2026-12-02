#modul penyimpanan file teks (mengelola operasi baca, tulis, seed data awal, dan log aktivitas berpemisah '|')
#library os & datetime (mengimpor modul manajemen path direktori/file serta stempel waktu untuk pencatatan log)
import os
from datetime import datetime

#konfigurasi path direktori & berkas (menentukan lokasi folder data, unggahan foto, serta berkas laporan, pengguna, dan tindak lanjut)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")

FILE_LAPORAN = os.path.join(DATA_DIR, "laporan.txt")
FILE_PENGGUNA = os.path.join(DATA_DIR, "pengguna.txt")
FILE_TINDAK_LANJUT = os.path.join(DATA_DIR, "tindak_lanjut.txt")
FILE_LOG = os.path.join(DATA_DIR, "aktivitas.log")


#file handling - inisialisasi direktori & seed data (membuat folder data/uploads dan mengisi data awal jika file teks belum tersedia)
def pastikan_direktori_dan_file():
    os.makedirs(os.path.dirname(FILE_PENGGUNA) or DATA_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(FILE_LAPORAN) or DATA_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(FILE_TINDAK_LANJUT) or DATA_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    if not os.path.exists(FILE_PENGGUNA):
        with open(FILE_PENGGUNA, "w", encoding="utf-8") as f:
            f.write("A001|Administrator|admin|admin123|admin|Admin PUPR\n")
            f.write("P001|Wira Karwana|wira|wira123|petugas|Petugas PUPR\n")

    if not os.path.exists(FILE_LAPORAN):
        with open(FILE_LAPORAN, "w", encoding="utf-8") as f:
            f.write("RW-0001|Jl. ZA Pagar Alam|Kedaton|Berat|1|31|Baru|25-11-2026|contoh_1.jpg\n")
            f.write("RW-0002|Jl. Teuku Umar|Kedaton|Sedang|3|23|Terverifikasi|24-11-2026|contoh_2.jpg\n")
            f.write("RW-0003|Jl. Ryacudu|Sukarame|Berat|2|32|Dalam Penanganan|23-11-2026|contoh_3.jpg\n")

    if not os.path.exists(FILE_TINDAK_LANJUT):
        with open(FILE_TINDAK_LANJUT, "w", encoding="utf-8") as f:
            f.write("RW-0003|Tim Bina Marga Wilayah II|Penambalan aspal hotmix dan perataan bahu jalan|26-11-2026|-|-\n")


#file handling - baca pengguna (memuat seluruh akun admin dan petugas dari pengguna.txt menggunakan with open mode 'r')
def baca_pengguna():
    pastikan_direktori_dan_file()
    daftar = []
    with open(FILE_PENGGUNA, "r", encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris:
                continue
            bagian = baris.split("|")
            if len(bagian) >= 6:
                daftar.append({
                    "id": bagian[0],
                    "nama": bagian[1],
                    "username": bagian[2],
                    "password": bagian[3],
                    "peran": bagian[4],
                    "jabatan": bagian[5],
                })
    return daftar


#file handling - simpan pengguna (menulis ulang daftar akun pengguna terbaru ke pengguna.txt menggunakan mode 'w')
def simpan_pengguna(daftar):
    pastikan_direktori_dan_file()
    with open(FILE_PENGGUNA, "w", encoding="utf-8") as f:
        for u in daftar:
            f.write(
                f"{u['id']}|{u['nama']}|{u['username']}|{u['password']}|{u['peran']}|{u['jabatan']}\n"
            )


#file handling - baca laporan (mengurai tiap baris laporan.txt menjadi list of dict berstruktur 9 kolom)
def baca_laporan():
    pastikan_direktori_dan_file()
    daftar = []
    with open(FILE_LAPORAN, "r", encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris:
                continue
            bagian = baris.split("|")
            if len(bagian) >= 9 and bagian[0].lower() != "kode":
                daftar.append({
                    "kode": bagian[0],
                    "jalan": bagian[1],
                    "kecamatan": bagian[2],
                    "tingkat": bagian[3],
                    "jumlah_pelapor": int(bagian[4]),
                    "skor": int(bagian[5]),
                    "status": bagian[6],
                    "tanggal": bagian[7],
                    "foto": bagian[8],
                })
    return daftar


#file handling - simpan laporan (menyimpan seluruh data laporan secara permanen ke laporan.txt berpemisah '|')
def simpan_laporan(daftar):
    pastikan_direktori_dan_file()
    with open(FILE_LAPORAN, "w", encoding="utf-8") as f:
        for l in daftar:
            f.write(
                f"{l['kode']}|{l['jalan']}|{l['kecamatan']}|{l['tingkat']}|"
                f"{l['jumlah_pelapor']}|{l['skor']}|{l['status']}|{l['tanggal']}|{l['foto']}\n"
            )


#file handling - baca tindak lanjut (memuat riwayat penanganan lapangan dari file tindak_lanjut.txt)
def baca_tindak_lanjut():
    pastikan_direktori_dan_file()
    daftar = []
    with open(FILE_TINDAK_LANJUT, "r", encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris:
                continue
            bagian = baris.split("|")
            if len(bagian) >= 6 and bagian[0].lower() not in ("kode", "kode_laporan"):
                daftar.append({
                    "kode": bagian[0],
                    "penanggung_jawab": bagian[1],
                    "catatan": bagian[2],
                    "tanggal_rencana": bagian[3],
                    "tanggal_selesai": bagian[4],
                    "foto_sesudah": bagian[5],
                })
    return daftar


#file handling - simpan tindak lanjut (menulis ulang seluruh catatan tindak lanjut ke file tindak_lanjut.txt)
def simpan_tindak_lanjut(daftar):
    pastikan_direktori_dan_file()
    with open(FILE_TINDAK_LANJUT, "w", encoding="utf-8") as f:
        for r in daftar:
            f.write(
                f"{r['kode']}|{r['penanggung_jawab']}|{r['catatan']}|"
                f"{r['tanggal_rencana']}|{r['tanggal_selesai']}|{r['foto_sesudah']}\n"
            )


#file handling - log aktivitas (mencatat riwayat aksi sistem ke aktivitas.log menggunakan mode append 'a')
def catat_log(aktivitas):
    os.makedirs(os.path.dirname(FILE_LOG) or DATA_DIR, exist_ok=True)
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(FILE_LOG, "a", encoding="utf-8") as f:
        f.write(f"[{waktu}] {aktivitas}\n")