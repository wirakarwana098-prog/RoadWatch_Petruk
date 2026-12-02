#aplikasi web Flask RoadWatch Lampung (mengatur routing halaman dan endpoint REST API dengan memanggil package modular roadwatch)
#library eksternal & package internal (mengimpor os, datetime, Flask, secure_filename, serta modul services dan storage dari roadwatch)
import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request, send_from_directory, session
from werkzeug.utils import secure_filename

from roadwatch import services
from roadwatch.storage import UPLOAD_DIR, pastikan_direktori_dan_file

#inisialisasi aplikasi Flask (membuat instance web app dan mengatur secret key manajemen sesi login)
app = Flask(__name__)
app.secret_key = "roadwatch-lampung-secret-key-2026"


#helper sesi pengguna (mengambil profil pengguna aktif dari package services berdasarkan user_id pada session Flask)
def pengguna_saat_ini():
    return services.ambil_pengguna_by_id(session.get("user_id"))


#helper simpan unggahan foto (menyimpan file gambar dari request ke folder static/uploads dengan nama file aman)
def simpan_file_unggahan(file_obj, awalan_nama):
    eks = file_obj.filename.rsplit(".", 1)[1].lower()
    nama_aman = secure_filename(f"{awalan_nama}_{int(datetime.now().timestamp())}.{eks}")
    file_obj.save(os.path.join(UPLOAD_DIR, nama_aman))
    return nama_aman


#routing UI - halaman publik (merender template index.html sebagai antarmuka utama pelaporan dan pemantauan warga)
@app.route("/")
def halaman_utama():
    return render_template("index.html")


#routing UI - halaman panel petugas (merender template panel.html untuk dashboard verifikasi petugas dan admin PUPR)
@app.route("/panel")
def halaman_panel():
    return render_template("panel.html")


#routing media (menyajikan file foto bukti kerusakan dari direktori static/uploads ke browser)
@app.route("/uploads/<path:filename>")
def unduh_foto(filename):
    return send_from_directory(UPLOAD_DIR, filename)


#API autentikasi - cek sesi (mengembalikan status login beserta data pengguna aktif dalam format JSON)
@app.route("/api/sesi", methods=["GET"])
def api_sesi():
    user = pengguna_saat_ini()
    if user:
        return jsonify({"login": True, "pengguna": user})
    return jsonify({"login": False, "pengguna": None})


#API autentikasi - login (memverifikasi kredensial melalui services.autentikasi_pengguna lalu menyimpan user_id ke sesi)
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    pengguna = services.autentikasi_pengguna(data.get("username", ""), data.get("password", ""))
    if pengguna:
        session["user_id"] = pengguna["id"]
        return jsonify({"sukses": True, "pengguna": pengguna})
    return jsonify({"sukses": False, "pesan": "Username atau password tidak sesuai."}), 401


#API autentikasi - logout (menghapus user_id dari session Flask untuk mengakhiri sesi login pengguna)
@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.pop("user_id", None)
    return jsonify({"sukses": True})


#API statistik - agregasi data (mengambil ringkasan jumlah laporan dan persentase penyelesaian dari services.hitung_statistik)
@app.route("/api/statistik", methods=["GET"])
def api_statistik():
    hasil = services.hitung_statistik()
    return jsonify({"sukses": True, **hasil})


#API laporan - filter & sorting dinamis (mengambil daftar laporan terfilter dan terurut melalui services.ambil_daftar_laporan)
@app.route("/api/laporan", methods=["GET"])
def api_daftar_laporan():
    daftar = services.ambil_daftar_laporan(
        status=request.args.get("status", ""),
        kecamatan=request.args.get("kecamatan", ""),
        tingkat=request.args.get("tingkat", ""),
        metode=request.args.get("metode", "selection"),
    )
    return jsonify({"sukses": True, "laporan": daftar})


#API laporan - tambah & penggabungan duplikat (meneruskan input form dan file foto warga ke services.kirim_laporan)
@app.route("/api/laporan", methods=["POST"])
def api_tambah_laporan():
    foto = request.files.get("foto")
    nama_foto = foto.filename if foto else ""

    try:
        hasil = services.kirim_laporan(
            jalan=request.form.get("jalan", ""),
            kecamatan=request.form.get("kecamatan", ""),
            tingkat=request.form.get("tingkat", ""),
            nama_file_foto=nama_foto,
            simpan_file_callback=lambda kode: simpan_file_unggahan(foto, kode.lower()),
        )
    except ValueError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 400

    status_http = 200 if hasil["duplikat"] else 201
    return jsonify({"sukses": True, "kode": hasil["kode"], "pesan": hasil["pesan"]}), status_http


#API laporan - pelacakan kode (mencari detail laporan serta riwayat tindak lanjut melalui services.lacak_detail_laporan)
@app.route("/api/laporan/<kode>", methods=["GET"])
def api_detail_laporan(kode):
    pakai_binary = request.args.get("binary", "false").strip().lower() == "true"
    try:
        hasil = services.lacak_detail_laporan(kode, pakai_binary=pakai_binary)
    except LookupError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 404

    return jsonify({"sukses": True, **hasil})


#API petugas - verifikasi laporan (meneruskan keputusan verifikasi petugas ke services.verifikasi_laporan)
@app.route("/api/petugas/verifikasi", methods=["POST"])
def api_verifikasi_laporan():
    user = pengguna_saat_ini()
    if not user:
        return jsonify({"sukses": False, "pesan": "Sesi berakhir, silakan login ulang."}), 401

    data = request.get_json(silent=True) or {}
    try:
        target = services.verifikasi_laporan(
            kode=data.get("kode", ""),
            valid=bool(data.get("valid", False)),
            nama_petugas=user["nama"],
        )
    except LookupError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 404
    except ValueError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 400

    return jsonify({"sukses": True, "laporan": target})


#API petugas - catat tindak lanjut (meneruskan rencana perbaikan lapangan ke services.catat_tindak_lanjut)
@app.route("/api/petugas/tindak-lanjut", methods=["POST"])
def api_catat_tindak_lanjut():
    user = pengguna_saat_ini()
    if not user:
        return jsonify({"sukses": False, "pesan": "Sesi berakhir, silakan login ulang."}), 401

    data = request.get_json(silent=True) or {}
    try:
        services.catat_tindak_lanjut(
            kode=data.get("kode", ""),
            catatan=data.get("catatan", ""),
            penanggung_jawab=data.get("penanggung_jawab", ""),
            tanggal_rencana=data.get("tanggal_rencana", ""),
        )
    except LookupError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 404
    except ValueError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 400

    return jsonify({"sukses": True, "pesan": "Tindak lanjut berhasil dicatat."})


#API petugas - selesaikan laporan (mengunggah foto sesudah perbaikan dan menyelesaikan laporan via services.tandai_selesai)
@app.route("/api/petugas/selesai", methods=["POST"])
def api_tandai_selesai():
    user = pengguna_saat_ini()
    if not user:
        return jsonify({"sukses": False, "pesan": "Sesi berakhir, silakan login ulang."}), 401

    foto_sesudah = request.files.get("foto_sesudah")
    nama_foto = foto_sesudah.filename if foto_sesudah else ""

    try:
        kode_selesai = services.tandai_selesai(
            kode=request.form.get("kode", ""),
            tanggal_selesai=request.form.get("tanggal_selesai", ""),
            nama_file_sesudah=nama_foto,
            nama_petugas=user["nama"],
            simpan_file_callback=lambda kode: simpan_file_unggahan(foto_sesudah, f"selesai_{kode.lower()}"),
        )
    except LookupError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 404
    except ValueError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 400

    return jsonify({"sukses": True, "pesan": f"Laporan {kode_selesai} berhasil ditandai Selesai."})


#API admin - daftar pengguna (mengambil seluruh akun petugas dan admin melalui services.daftar_pengguna_publik)
@app.route("/api/admin/pengguna", methods=["GET"])
def api_admin_daftar_pengguna():
    user = pengguna_saat_ini()
    if not user or user["peran"] != "admin":
        return jsonify({"sukses": False, "pesan": "Akses ditolak. Khusus Administrator."}), 403

    return jsonify({"sukses": True, "pengguna": services.daftar_pengguna_publik()})


#API admin - tambah petugas (mendaftarkan akun petugas baru melalui services.tambah_petugas)
@app.route("/api/admin/pengguna", methods=["POST"])
def api_admin_tambah_pengguna():
    user = pengguna_saat_ini()
    if not user or user["peran"] != "admin":
        return jsonify({"sukses": False, "pesan": "Akses ditolak. Khusus Administrator."}), 403

    data = request.get_json(silent=True) or {}
    try:
        pengguna_baru = services.tambah_petugas(
            id_baru=data.get("id", ""),
            nama=data.get("nama", ""),
            username=data.get("username", ""),
            password=data.get("password", ""),
        )
    except ValueError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 400

    return jsonify({"sukses": True, "pengguna": pengguna_baru}), 201


#API admin - hapus petugas (menghapus akun petugas tertentu melalui services.hapus_petugas)
@app.route("/api/admin/pengguna/<user_id>", methods=["DELETE"])
def api_admin_hapus_pengguna(user_id):
    user = pengguna_saat_ini()
    if not user or user["peran"] != "admin":
        return jsonify({"sukses": False, "pesan": "Akses ditolak. Khusus Administrator."}), 403

    try:
        target_id = services.hapus_petugas(user_id, user["id"])
    except LookupError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 404
    except ValueError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 400

    return jsonify({"sukses": True, "pesan": f"Akun petugas {target_id} berhasil dihapus."})


#API admin - reset password (memperbarui password akun petugas melalui services.reset_password_petugas)
@app.route("/api/admin/pengguna/<user_id>/reset-password", methods=["POST"])
def api_admin_reset_password(user_id):
    user = pengguna_saat_ini()
    if not user or user["peran"] != "admin":
        return jsonify({"sukses": False, "pesan": "Akses ditolak. Khusus Administrator."}), 403

    data = request.get_json(silent=True) or {}
    try:
        target_id = services.reset_password_petugas(user_id, data.get("password_baru", ""))
    except LookupError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 404
    except ValueError as e:
        return jsonify({"sukses": False, "pesan": str(e)}), 400

    return jsonify({"sukses": True, "pesan": f"Password untuk {target_id} berhasil diperbarui."})


#entry point aplikasi (memastikan folder dan file data siap lalu menjalankan server pengembangan Flask pada port 5000)
if __name__ == "__main__":
    pastikan_direktori_dan_file()
    app.run(debug=True, port=5000)