#modul layanan bisnis (mengelola autentikasi, pelaporan warga, penggabungan duplikat, verifikasi, tindak lanjut, dan manajemen petugas)
#library datetime & modul internal (mengimpor datetime serta modul algoritma, storage, dan validasi dari package roadwatch)
from datetime import datetime

from . import algoritma
from .storage import (
    baca_laporan,
    baca_pengguna,
    baca_tindak_lanjut,
    catat_log,
    simpan_laporan,
    simpan_pengguna,
    simpan_tindak_lanjut,
)
from .validasi import (
    mengandung_pemisah,
    normalisasi_tingkat,
    validasi_foto,
    validasi_password,
    validasi_teks,
)

#konstanta aturan bisnis (mendefinisikan bobot tingkat kerusakan dan daftar status laporan yang sah)
BOBOT_TINGKAT = {
    "ringan": 1,
    "sedang": 2,
    "berat": 3,
}

STATUS_VALID = ("Baru", "Terverifikasi", "Dalam Penanganan", "Selesai", "Ditolak")


#kalkulasi prioritas (menghitung skor urgensi berdasarkan bobot tingkat kerusakan dikali 10 ditambah jumlah pelapor)
def hitung_skor(tingkat, jumlah_pelapor):
    bobot = BOBOT_TINGKAT.get(str(tingkat).strip().lower(), 1)
    return bobot * 10 + int(jumlah_pelapor)


#generator ID laporan (mencari nomor urut tertinggi dari kode RW-XXXX lalu menghasilkan kode berikutnya secara otomatis)
def buat_kode_baru(daftar_laporan):
    max_num = 0
    for l in daftar_laporan:
        kode = l["kode"].upper()
        if kode.startswith("RW-"):
            angka_str = kode.replace("RW-", "")
            if angka_str.isdigit():
                num = int(angka_str)
                if num > max_num:
                    max_num = num
    return f"RW-{max_num + 1:04d}"


#helper muat laporan tersinkron (membaca laporan sekaligus memastikan nilai skor selalu sinkron dengan bobot dan jumlah pelapor)
def muat_laporan_sinkron():
    daftar = baca_laporan()
    for l in daftar:
        l["skor"] = hitung_skor(l["tingkat"], l["jumlah_pelapor"])
    return daftar


#autentikasi - verifikasi login (mencocokkan username dan password terhadap pengguna.txt dan mengembalikan profil aman tanpa password)
def autentikasi_pengguna(username, password):
    user_bersih = str(username or "").strip()
    pass_bersih = str(password or "").strip()
    for u in baca_pengguna():
        if u["username"] == user_bersih and u["password"] == pass_bersih:
            catat_log(f"Login berhasil: {user_bersih}")
            return {
                "id": u["id"],
                "nama": u["nama"],
                "username": u["username"],
                "peran": u["peran"],
                "jabatan": u["jabatan"],
            }
    catat_log(f"Login gagal: {user_bersih}")
    return None


#autentikasi - profil pengguna aktif (mengambil profil pengguna berdasarkan user_id yang tersimpan di sesi)
def ambil_pengguna_by_id(user_id):
    if not user_id:
        return None
    for u in baca_pengguna():
        if u["id"] == user_id:
            return {
                "id": u["id"],
                "nama": u["nama"],
                "username": u["username"],
                "peran": u["peran"],
                "jabatan": u["jabatan"],
            }
    return None


#statistik - agregasi ringkasan (menghitung total laporan, rekap per status, persentase selesai, dan total pelapor rekursif)
def hitung_statistik():
    daftar = muat_laporan_sinkron()
    rekap = {status: 0 for status in STATUS_VALID}
    for l in daftar:
        status = l["status"]
        if status in rekap:
            rekap[status] += 1

    total = len(daftar)
    persentase_selesai = round((rekap["Selesai"] / total) * 100) if total > 0 else 0
    total_pelapor = algoritma.total_pelapor_rekursif(daftar)

    return {
        "total": total,
        "rekap_status": rekap,
        "persentase_selesai": persentase_selesai,
        "total_pelapor": total_pelapor,
    }


#laporan - filter & sorting dinamis (menyaring laporan berdasarkan status/kecamatan/tingkat lalu mengurutkannya sesuai metode pilihan)
def ambil_daftar_laporan(status="", kecamatan="", tingkat="", metode="selection"):
    daftar = muat_laporan_sinkron()

    if status:
        daftar = [l for l in daftar if l["status"].lower() == status.strip().lower()]
    if kecamatan:
        daftar = [l for l in daftar if l["kecamatan"].lower() == kecamatan.strip().lower()]
    if tingkat:
        daftar = [l for l in daftar if l["tingkat"].lower() == tingkat.strip().lower()]

    metode_norm = str(metode or "selection").strip().lower()
    if metode_norm == "bubble":
        return algoritma.bubble_sort_prioritas(daftar)
    if metode_norm == "insertion":
        return algoritma.insertion_sort_prioritas(daftar)
    if metode_norm == "kode":
        return algoritma.insertion_sort_kode(daftar)
    return algoritma.selection_sort_prioritas(daftar)


#laporan - kirim & gabung duplikat (memvalidasi input warga, menggabungkan laporan lokasi aktif yang sama, atau menyimpan laporan baru)
def kirim_laporan(jalan, kecamatan, tingkat, nama_file_foto, simpan_file_callback=None):
    jalan_raw = str(jalan or "").strip()
    kecamatan_raw = str(kecamatan or "").strip()
    tingkat_norm = normalisasi_tingkat(tingkat)

    if not jalan_raw or not kecamatan_raw or not tingkat_norm:
        raise ValueError("Nama jalan, kecamatan, dan tingkat kerusakan wajib diisi.")

    if mengandung_pemisah(jalan_raw) or mengandung_pemisah(kecamatan_raw):
        raise ValueError("Input tidak boleh mengandung karakter '|'.")

    if not nama_file_foto or not str(nama_file_foto).strip():
        raise ValueError("Foto bukti kerusakan wajib diunggah.")

    validasi_foto(str(nama_file_foto).strip())

    daftar = muat_laporan_sinkron()
    jalan_norm = jalan_raw.lower()
    kecamatan_norm = kecamatan_raw.lower()

    for l in daftar:
        if (
            l["jalan"].strip().lower() == jalan_norm
            and l["kecamatan"].strip().lower() == kecamatan_norm
            and l["status"] not in ("Selesai", "Ditolak")
        ):
            l["jumlah_pelapor"] += 1
            bobot_lama = BOBOT_TINGKAT.get(l["tingkat"].lower(), 1)
            bobot_baru = BOBOT_TINGKAT.get(tingkat_norm.lower(), 1)
            if bobot_baru > bobot_lama:
                l["tingkat"] = tingkat_norm
            l["skor"] = hitung_skor(l["tingkat"], l["jumlah_pelapor"])
            simpan_laporan(daftar)
            catat_log(f"Laporan digabungkan pada {l['kode']} (total pelapor: {l['jumlah_pelapor']})")
            return {
                "duplikat": True,
                "kode": l["kode"],
                "pesan": f"Lokasi sudah pernah dilaporkan ({l['kode']}). Laporan digabungkan, total pelapor kini {l['jumlah_pelapor']} orang dengan skor {l['skor']}.",
            }

    kode_baru = buat_kode_baru(daftar)
    nama_tersimpan = (
        simpan_file_callback(kode_baru)
        if callable(simpan_file_callback)
        else str(nama_file_foto).strip()
    )

    skor_awal = hitung_skor(tingkat_norm, 1)
    tanggal_hari_ini = datetime.now().strftime("%d-%m-%Y")

    laporan_baru = {
        "kode": kode_baru,
        "jalan": jalan_raw,
        "kecamatan": kecamatan_raw,
        "tingkat": tingkat_norm,
        "jumlah_pelapor": 1,
        "skor": skor_awal,
        "status": "Baru",
        "tanggal": tanggal_hari_ini,
        "foto": nama_tersimpan,
    }
    daftar.append(laporan_baru)
    simpan_laporan(daftar)
    catat_log(f"Laporan baru dikirim: {kode_baru} - {jalan_raw}, {kecamatan_raw}")

    return {
        "duplikat": False,
        "kode": kode_baru,
        "pesan": f"Laporan berhasil dikirim! Simpan kode {kode_baru} untuk memantau progres perbaikan.",
    }


#laporan - pelacakan kode (mencari detail laporan via Linear Search atau Binary Search beserta riwayat tindak lanjutnya)
def lacak_detail_laporan(kode, pakai_binary=False):
    daftar = muat_laporan_sinkron()

    if pakai_binary:
        terurut = algoritma.insertion_sort_kode(daftar)
        ditemukan = algoritma.binary_search_kode(terurut, kode)
        nama_algoritma = "Binary Search (Insertion Sort)"
    else:
        ditemukan = algoritma.linear_search_kode(daftar, kode)
        nama_algoritma = "Linear Search"

    if not ditemukan:
        raise LookupError(f"Laporan dengan kode '{str(kode).strip().upper()}' tidak ditemukan.")

    semua_riwayat = baca_tindak_lanjut()
    riwayat_kode = [r for r in semua_riwayat if r["kode"].upper() == ditemukan["kode"].upper()]

    return {
        "algoritma": nama_algoritma,
        "laporan": ditemukan,
        "riwayat": riwayat_kode,
    }


#petugas - verifikasi laporan (mengubah status laporan 'Baru' menjadi 'Terverifikasi' atau 'Ditolak')
def verifikasi_laporan(kode, valid, nama_petugas="Petugas"):
    daftar = muat_laporan_sinkron()
    target = algoritma.linear_search_kode(daftar, kode)
    if not target:
        raise LookupError("Laporan tidak ditemukan.")

    if target["status"] != "Baru":
        raise ValueError("Hanya laporan berstatus Baru yang dapat diverifikasi.")

    target["status"] = "Terverifikasi" if valid else "Ditolak"
    simpan_laporan(daftar)
    catat_log(f"Laporan {target['kode']} diubah ke {target['status']} oleh {nama_petugas}")
    return target


#petugas - catat tindak lanjut (menyimpan rencana perbaikan dan mengubah status laporan menjadi 'Dalam Penanganan')
def catat_tindak_lanjut(kode, catatan, penanggung_jawab, tanggal_rencana):
    kode_bersih = str(kode or "").strip().upper()
    catatan_bersih = str(catatan or "").strip()
    pj_bersih = str(penanggung_jawab or "").strip()
    tgl_bersih = str(tanggal_rencana or "").strip()

    if not kode_bersih or not catatan_bersih or not pj_bersih or not tgl_bersih:
        raise ValueError("Semua kolom tindak lanjut wajib diisi.")

    if (
        mengandung_pemisah(catatan_bersih)
        or mengandung_pemisah(pj_bersih)
        or mengandung_pemisah(tgl_bersih)
    ):
        raise ValueError("Input tidak boleh mengandung karakter '|'.")

    daftar = muat_laporan_sinkron()
    target = algoritma.linear_search_kode(daftar, kode_bersih)
    if not target:
        raise LookupError("Laporan tidak ditemukan.")

    if target["status"] not in ("Terverifikasi", "Dalam Penanganan"):
        raise ValueError("Laporan harus berstatus Terverifikasi atau Dalam Penanganan.")

    target["status"] = "Dalam Penanganan"
    simpan_laporan(daftar)

    daftar_tl = baca_tindak_lanjut()
    entri_baru = {
        "kode": target["kode"],
        "penanggung_jawab": pj_bersih,
        "catatan": catatan_bersih,
        "tanggal_rencana": tgl_bersih,
        "tanggal_selesai": "-",
        "foto_sesudah": "-",
    }
    daftar_tl.append(entri_baru)
    simpan_tindak_lanjut(daftar_tl)
    catat_log(f"Tindak lanjut dicatat untuk {target['kode']} oleh {pj_bersih}")
    return entri_baru


#petugas - tandai selesai (memvalidasi bukti perbaikan, memperbarui riwayat tindak lanjut, dan mengubah status ke 'Selesai')
def tandai_selesai(kode, tanggal_selesai, nama_file_sesudah, nama_petugas="Petugas", simpan_file_callback=None):
    kode_bersih = str(kode or "").strip().upper()
    tgl_bersih = str(tanggal_selesai or "").strip()

    if not kode_bersih or not tgl_bersih:
        raise ValueError("Kode laporan dan tanggal selesai wajib diisi.")

    if mengandung_pemisah(tgl_bersih):
        raise ValueError("Input tidak boleh mengandung karakter '|'.")

    if not nama_file_sesudah or not str(nama_file_sesudah).strip():
        raise ValueError("Foto sesudah perbaikan wajib diunggah.")

    validasi_foto(str(nama_file_sesudah).strip())

    daftar = muat_laporan_sinkron()
    target = algoritma.linear_search_kode(daftar, kode_bersih)
    if not target:
        raise LookupError("Laporan tidak ditemukan.")

    if target["status"] not in ("Terverifikasi", "Dalam Penanganan"):
        raise ValueError("Laporan belum diverifikasi atau sudah selesai.")

    nama_tersimpan = (
        simpan_file_callback(target["kode"])
        if callable(simpan_file_callback)
        else str(nama_file_sesudah).strip()
    )

    target["status"] = "Selesai"
    simpan_laporan(daftar)

    daftar_tl = baca_tindak_lanjut()
    diperbarui = False
    for r in reversed(daftar_tl):
        if r["kode"].upper() == target["kode"].upper() and r["tanggal_selesai"] == "-":
            r["tanggal_selesai"] = tgl_bersih
            r["foto_sesudah"] = nama_tersimpan
            diperbarui = True
            break

    if not diperbarui:
        daftar_tl.append({
            "kode": target["kode"],
            "penanggung_jawab": nama_petugas,
            "catatan": "Perbaikan jalan telah diselesaikan",
            "tanggal_rencana": tgl_bersih,
            "tanggal_selesai": tgl_bersih,
            "foto_sesudah": nama_tersimpan,
        })

    simpan_tindak_lanjut(daftar_tl)
    catat_log(f"Laporan {target['kode']} ditandai Selesai oleh {nama_petugas}")
    return target["kode"]


#admin - daftar pengguna (mengambil seluruh data akun petugas dan admin tanpa menyertakan password)
def daftar_pengguna_publik():
    return [
        {
            "id": u["id"],
            "nama": u["nama"],
            "username": u["username"],
            "peran": u["peran"],
            "jabatan": u["jabatan"],
        }
        for u in baca_pengguna()
    ]


#admin - tambah petugas (memvalidasi keunikan ID dan username lalu menyimpan akun petugas baru ke pengguna.txt)
def tambah_petugas(id_baru, nama, username, password):
    id_bersih = str(id_baru or "").strip().upper()
    nama_bersih = str(nama or "").strip()
    user_bersih = str(username or "").strip()
    pass_bersih = str(password or "").strip()

    if not id_bersih or not nama_bersih or not user_bersih or not pass_bersih:
        raise ValueError("Semua kolom petugas wajib diisi.")

    if any(mengandung_pemisah(v) for v in (id_bersih, nama_bersih, user_bersih, pass_bersih)):
        raise ValueError("Input tidak boleh mengandung karakter '|'.")

    validasi_password(pass_bersih, minimal=6)

    daftar = baca_pengguna()
    for u in daftar:
        if u["id"].upper() == id_bersih:
            raise ValueError(f"ID {id_bersih} sudah terdaftar.")
        if u["username"].lower() == user_bersih.lower():
            raise ValueError(f"Username '{user_bersih}' sudah digunakan.")

    pengguna_baru = {
        "id": id_bersih,
        "nama": nama_bersih,
        "username": user_bersih,
        "password": pass_bersih,
        "peran": "petugas",
        "jabatan": "Petugas PUPR",
    }
    daftar.append(pengguna_baru)
    simpan_pengguna(daftar)
    catat_log(f"Akun petugas ditambahkan: {id_bersih} ({user_bersih})")

    return {
        "id": pengguna_baru["id"],
        "nama": pengguna_baru["nama"],
        "username": pengguna_baru["username"],
        "peran": pengguna_baru["peran"],
        "jabatan": pengguna_baru["jabatan"],
    }


#admin - hapus petugas (menghapus akun petugas berdasarkan ID sambil melindungi akun aktif dan admin utama)
def hapus_petugas(target_id, current_user_id):
    id_bersih = str(target_id or "").strip().upper()
    if id_bersih == str(current_user_id or "").strip().upper():
        raise ValueError("Tidak dapat menghapus akun yang sedang aktif digunakan.")

    daftar = baca_pengguna()
    baru = []
    ditemukan = False
    for u in daftar:
        if u["id"].upper() == id_bersih:
            if u["peran"] == "admin":
                raise ValueError("Akun Administrator utama tidak dapat dihapus.")
            ditemukan = True
            continue
        baru.append(u)

    if not ditemukan:
        raise LookupError("Akun petugas tidak ditemukan.")

    simpan_pengguna(baru)
    catat_log(f"Akun petugas dihapus: {id_bersih}")
    return id_bersih


#admin - reset password (memperbarui password akun petugas tertentu setelah memvalidasi panjang minimal 6 karakter)
def reset_password_petugas(target_id, password_baru):
    pass_bersih = str(password_baru or "").strip()
    validasi_password(pass_bersih, minimal=6)

    id_bersih = str(target_id or "").strip().upper()
    daftar = baca_pengguna()
    ditemukan = False
    for u in daftar:
        if u["id"].upper() == id_bersih:
            u["password"] = pass_bersih
            ditemukan = True
            break

    if not ditemukan:
        raise LookupError("Akun petugas tidak ditemukan.")

    simpan_pengguna(daftar)
    catat_log(f"Password direset untuk akun: {id_bersih}")
    return id_bersih