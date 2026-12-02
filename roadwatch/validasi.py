#modul validasi input (memeriksa kelayakan teks, tingkat kerusakan, ekstensi foto, tanggal, dan panjang password)
#library datetime & set ekstensi (mengimpor datetime untuk validasi format tanggal serta daftar ekstensi foto yang diizinkan)
from datetime import datetime

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}


#validasi separator (mengecek keberadaan karakter '|' pada teks agar format penyimpanan delimiter file tidak rusak)
def mengandung_pemisah(teks):
    return "|" in str(teks or "")


#validasi ekstensi unggahan (memeriksa apakah ekstensi file gambar termasuk dalam daftar ALLOWED_EXTENSIONS)
def ekstensi_valid(nama_file):
    if "." not in str(nama_file or ""):
        return False
    eks = str(nama_file).rsplit(".", 1)[1].lower()
    return eks in ALLOWED_EXTENSIONS


#validasi teks umum (memastikan nilai bertipe string tidak kosong dan bebas dari karakter pemisah '|')
def validasi_teks(nilai, nama_kolom="Input"):
    if not isinstance(nilai, str) or nilai.strip() == "":
        raise ValueError(f"{nama_kolom} tidak boleh kosong.")
    if mengandung_pemisah(nilai):
        raise ValueError(f"{nama_kolom} tidak boleh mengandung karakter '|'.")
    return nilai.strip()


#normalisasi input kategori (menyeragamkan teks tingkat kerusakan menjadi 'Berat', 'Sedang', atau 'Ringan')
def normalisasi_tingkat(tingkat):
    t = str(tingkat or "").strip().lower()
    if t == "berat":
        return "Berat"
    if t == "sedang":
        return "Sedang"
    if t == "ringan":
        return "Ringan"
    return ""


#validasi tingkat kerusakan (memastikan kategori kerusakan bernilai Ringan, Sedang, atau Berat)
def validasi_tingkat(tingkat):
    hasil = normalisasi_tingkat(tingkat)
    if not hasil:
        raise ValueError("Tingkat kerusakan harus ringan, sedang, atau berat.")
    return hasil


#validasi file foto (memastikan nama file foto tidak kosong, aman dari delimiter '|', dan berekstensi .jpg/.jpeg/.png)
def validasi_foto(nama_file):
    nama_bersih = validasi_teks(nama_file, "Nama file foto")
    if not ekstensi_valid(nama_bersih):
        raise ValueError("Format foto harus .jpg, .jpeg, atau .png.")
    return nama_bersih


#validasi format tanggal (memastikan teks tanggal sesuai pola dd-MM-yyyy menggunakan datetime.strptime)
def validasi_tanggal(teks, format_tanggal="%d-%m-%Y"):
    teks_bersih = validasi_teks(teks, "Tanggal")
    try:
        datetime.strptime(teks_bersih, format_tanggal)
    except ValueError:
        pola = format_tanggal.replace("%d", "dd").replace("%m", "MM").replace("%Y", "yyyy")
        raise ValueError(f"Format tanggal harus {pola}.")
    return teks_bersih


#validasi password akun (memastikan password bertipe string minimal 6 karakter dan bebas karakter '|')
def validasi_password(password, minimal=6):
    if not isinstance(password, str) or len(password) < minimal:
        raise ValueError(f"Password minimal {minimal} karakter.")
    if mengandung_pemisah(password):
        raise ValueError("Password tidak boleh mengandung karakter '|'.")
    return password