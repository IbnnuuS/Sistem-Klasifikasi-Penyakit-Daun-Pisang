from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from functools import wraps
import secrets, os
from datetime import datetime
from werkzeug.utils import secure_filename
import numpy as np
from PIL import Image
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image

# ======================= INISIALISASI APP =======================
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
app.config['SQLALCHEMY_DATABASE_URI'] = "mysql+pymysql://root:@localhost/flask_db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Folder upload
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Inisialisasi extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

#LOAD MODEL CNN
MODEL_PATH = "model/pengujian_daunpisang7030_40.h5"
model = load_model(MODEL_PATH)
CLASS_NAMES = ["Black Sigatoka", "Cordana", "Healthy", "Bukan Daun Pisang", "Yellow Sigatoka"]

#MODEL DATABASE
class User(db.Model, UserMixin):
    __tablename__ = "tb_users"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nama_lengkap = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.Enum('user', 'admin', name='role_enum'), nullable=False, default='user')
    klasifikasi = db.relationship("Klasifikasi", backref="user", lazy=True)

class Klasifikasi(db.Model):
    __tablename__ = "tb_klasifikasi"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_user = db.Column(db.Integer, db.ForeignKey("tb_users.id"), nullable=False)
    gambar = db.Column(db.String(255), nullable=False)
    hasil = db.Column(db.String(100), nullable=False)
    probabilitas = db.Column(db.Float, nullable=False)
    tgl_klasifikasi = db.Column(db.DateTime, nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

#AKSES UNTUK ADMIN
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.role != "admin":
            flash("Akses ditolak! Halaman ini hanya untuk admin.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated_function

#ROUTE DASAR
@app.route("/")
def index():
    return redirect(url_for("login"))

#ROUTE REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nama = request.form.get("nama_lengkap")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm = request.form.get("password_confirmation")

        if password != confirm:
            flash("Password dan konfirmasi tidak sama!", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email sudah digunakan!", "danger")
            return redirect(url_for("register"))

        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
        user = User(nama_lengkap=nama, email=email, password=hashed_pw, role="user")
        db.session.add(user)
        db.session.commit()
        flash("Akun berhasil dibuat, silakan login!", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

#ROUTE LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            flash("Login berhasil!", "success")
            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("dashboard"))
        flash("Email atau password salah!", "danger")
    return render_template("login.html")

# USER: DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role != "user":
        flash("Akses ditolak!", "danger")
        return redirect(url_for("admin_dashboard"))

    total_klasifikasi = Klasifikasi.query.filter_by(id_user=current_user.id).count()
    now = datetime.now()
    klasifikasi_bulan_ini = Klasifikasi.query.filter(
        Klasifikasi.id_user == current_user.id,
        db.extract('year', Klasifikasi.tgl_klasifikasi) == now.year,
        db.extract('month', Klasifikasi.tgl_klasifikasi) == now.month
    ).count()

    return render_template("user/dashboardUser/dashboardUser.html",
                           total_klasifikasi=total_klasifikasi,
                           klasifikasi_bulan_ini=klasifikasi_bulan_ini)

#USER: KLASIFIKASI
@app.route("/klasifikasi", methods=["GET", "POST"])
@login_required
def klasifikasi():
    if current_user.role != "user":
        return redirect(url_for("admin_dashboard"))
    
    # Bersihkan SEMUA flash YANG TIDAK RELEVAN dengan upload klasifikasi
    flashes = session.get('_flashes', [])

    allowed_messages = [
        "Tidak ada file yang diunggah!",
        "Ukuran file terlalu besar! Maksimal 20 MB.",
        "Format file tidak didukung! Harus berupa gambar (JPG, JPEG, atau PNG).",
        "Resolusi gambar terlalu besar! Gunakan gambar dengan resolusi lebih kecil.",
        "Terjadi kesalahan saat memproses gambar."
    ]

    session['_flashes'] = [f for f in flashes if f[1] in allowed_messages]

    allowed_extensions = {"jpg", "jpeg", "png"}  # format gambar yang diizinkan

    if request.method == "POST":
        file = request.files.get("gambar")

        # 1. Cek ada file atau tidak
        if not file or file.filename == "":
            flash("Tidak ada file yang diunggah!", "danger")
            return redirect(url_for("klasifikasi"))

        # 2. Cek ukuran file (maks 20 MB)
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)

        if file_size > 20 * 1024 * 1024:  # 20 MB
            flash("Ukuran file terlalu besar! Maksimal 20 MB.", "danger")
            return redirect(url_for("klasifikasi"))

        # 3. Cek ekstensi file
        ext = os.path.splitext(file.filename)[1].lower().replace(".", "")
        if ext not in allowed_extensions:
            flash("Format file tidak didukung! Harus berupa gambar (JPG, JPEG, atau PNG).", "danger")
            return redirect(url_for("klasifikasi"))

        # 4. Simpan file ke folder uploads
        unique_name = f"{current_user.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{ext}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
        file.save(save_path)

        try:
            # 5. Cek ukuran piksel (resolusi) sebelum diproses CNN
            with Image.open(save_path) as im:
                width, height = im.size
                total_pixels = width * height

                # batas contoh: maksimal 8000x8000 atau 50 juta piksel
                if width > 8000 or height > 8000 or total_pixels > 50_000_000:
                    im.close()
                    if os.path.exists(save_path):
                        os.remove(save_path)
                    flash("Resolusi gambar terlalu besar! Gunakan gambar dengan resolusi lebih kecil.", "danger")
                    return redirect(url_for("klasifikasi"))

            # 6. Load untuk CNN (resize 224x224)
            img = image.load_img(save_path, target_size=(224, 224))
            img_array = np.expand_dims(image.img_to_array(img), axis=0) / 255.0
            preds = model.predict(img_array)

        except Image.DecompressionBombError:
            # Kalau masih kena proteksi Pillow
            if os.path.exists(save_path):
                os.remove(save_path)
            flash("Resolusi gambar terlalu besar! Gunakan gambar dengan resolusi lebih kecil.", "danger")
            return redirect(url_for("klasifikasi"))

        except Exception as e:
            # Error lain saat proses gambar / prediksi
            if os.path.exists(save_path):
                os.remove(save_path)
            print("ERROR saat klasifikasi:", e)
            flash("Terjadi kesalahan saat memproses gambar.", "danger")
            return redirect(url_for("klasifikasi"))

        # 7. Ambil hasil prediksi
        hasil_pred = CLASS_NAMES[np.argmax(preds)]
        prob = round(100 * float(np.max(preds)), 2)

        # 8. Simpan ke database
        klasifikasi = Klasifikasi(
            id_user=current_user.id,
            gambar=unique_name,
            hasil=hasil_pred,
            probabilitas=prob,
            tgl_klasifikasi=datetime.now()
        )
        db.session.add(klasifikasi)
        db.session.commit()

        # 9. Tampilkan halaman hasil
        return render_template(
            "user/klasifikasiUser/klasifikasiUser.html",
            selesai=True,
            gambar=unique_name,
            hasil=hasil_pred,
            probabilitas=prob,
            tgl=datetime.now().strftime("%d-%m-%Y %H:%M")
        )

    # GET: tampilan awal form
    return render_template("user/klasifikasiUser/klasifikasiUser.html", selesai=False)

# ======================= USER: RIWAYAT KLASIFIKASI =======================
@app.route("/riwayat")
@login_required
def riwayat():
    if current_user.role != "user":
        return redirect(url_for("admin_dashboard"))
    page = request.args.get("page", 1, type=int)
    data = Klasifikasi.query.filter_by(id_user=current_user.id)\
        .order_by(Klasifikasi.tgl_klasifikasi.desc())\
        .paginate(page=page, per_page=12)
    return render_template("user/riwayatKlasifikasiUser/riwayatKlasifikasiUser.html", data=data)

# ======================= HAPUS KLASIFIKASI (USER) =======================
@app.route("/hapus_klasifikasi/<int:id>", methods=["POST"], endpoint="hapus_klasifikasi")
@login_required
def hapus_klasifikasi(id):
    klasifikasi = Klasifikasi.query.get_or_404(id)

    # Validasi agar hanya pemilik data yang bisa hapus
    if klasifikasi.id_user != current_user.id:
        flash("Anda tidak punya akses untuk menghapus data ini.", "danger")
        return redirect(url_for("riwayat"))

    try:
        # Hapus file gambar dari folder static/uploads (jika ada)
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], klasifikasi.gambar)
        if os.path.exists(file_path):
            os.remove(file_path)

        db.session.delete(klasifikasi)
        db.session.commit()
        flash("Hasil klasifikasi berhasil dihapus!", "success")

    except Exception as e:
        db.session.rollback()
        flash(f"Gagal menghapus data: {str(e)}", "danger")

    return redirect(url_for("riwayat"))


# ======================= USER: PROFILE =======================
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    # Pastikan hanya user yang boleh akses
    if current_user.role != "user":
        return redirect(url_for("admin_dashboard"))

    # ==== Bersihkan flash lama (misalnya 'Login berhasil!') ====
    flashes = session.get('_flashes', [])
    session['_flashes'] = [f for f in flashes if "Profil berhasil diperbarui!" in f]

    if request.method == "POST":
        nama = request.form.get("nama_lengkap")
        email = request.form.get("email")
        password = request.form.get("password")

        # Update data
        current_user.nama_lengkap = nama
        current_user.email = email
        if password.strip():
            current_user.password = bcrypt.generate_password_hash(password).decode("utf-8")

        db.session.commit()
        flash("Profil berhasil diperbarui!", "success")
        return redirect(url_for("profile"))

    return render_template("user/profileUser/profileUser.html", user=current_user)

# ======================= DASHBOARD ADMIN =======================
@app.route("/admin/dashboard")
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_klasifikasi = Klasifikasi.query.count()

    # hitung klasifikasi bulan ini
    now = datetime.now()
    klasifikasi_bulan_ini = Klasifikasi.query.filter(
        db.extract("year", Klasifikasi.tgl_klasifikasi) == now.year,
        db.extract("month", Klasifikasi.tgl_klasifikasi) == now.month
    ).count()

    return render_template(
        "admin/dashboardAdmin/dashboardAdmin.html",
        total_users=total_users,
        total_klasifikasi=total_klasifikasi,
        klasifikasi_bulan_ini=klasifikasi_bulan_ini
    )


# ======================= HASIL KLASIFIKASI (ADMIN) =======================
@app.route("/admin/hasil_klasifikasi")
@login_required
@admin_required
def admin_hasil_klasifikasi():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    bulan = request.args.get("bulan", type=int)
    tahun = request.args.get("tahun", type=int)
    search = request.args.get("search", "", type=str)

    # query join user
    query = Klasifikasi.query.join(User)

    # filter bulan/tahun
    if bulan:
        query = query.filter(db.extract("month", Klasifikasi.tgl_klasifikasi) == bulan)
    if tahun:
        query = query.filter(db.extract("year", Klasifikasi.tgl_klasifikasi) == tahun)

    # filter search nama user
    if search:
        query = query.filter(User.nama_lengkap.ilike(f"%{search}%"))

    # urutkan terbaru
    data = query.order_by(Klasifikasi.tgl_klasifikasi.desc()).paginate(page=page, per_page=per_page)

    # daftar tahun unik
    tahun_list = [
        t[0] for t in db.session.query(db.extract("year", Klasifikasi.tgl_klasifikasi)).distinct().all()
    ]

    return render_template(
        "admin/hasilKlasifikasi/hasilKlasifikasi.html",
        data=data,
        per_page=per_page,
        bulan=bulan,
        tahun=tahun,
        search=search,
        tahun_list=tahun_list
    )


# ======================= HAPUS HASIL KLASIFIKASI (ADMIN) =======================
@app.route("/admin/hapus_klasifikasi/<int:id>", methods=["POST"])
@login_required
@admin_required
def admin_hapus_klasifikasi(id):
    item = Klasifikasi.query.get_or_404(id)
    try:
        # hapus file gambar fisik juga
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], item.gambar)
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.delete(item)
        db.session.commit()
        flash("Data klasifikasi berhasil dihapus.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Gagal menghapus data: {str(e)}", "danger")
    return redirect(url_for("admin_hasil_klasifikasi"))


# ======================= DATA USER (ADMIN) =======================
@app.route("/admin/data-user")
@login_required
@admin_required
def admin_data_user():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    search = request.args.get("search", "", type=str)

    query = User.query

    if search:
        query = query.filter(
            (User.nama_lengkap.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%"))
        )

    data = query.order_by(User.id.desc()).paginate(page=page, per_page=per_page)

    return render_template(
        "admin/dataUser/dataUser.html",
        data=data,
        per_page=per_page,
        search=search
    )


# ======================= EDIT USER (ADMIN) =======================
@app.route("/admin/edit-user/<int:id>", methods=["GET", "POST"])
@login_required
@admin_required
def admin_edit_user(id):
    user = User.query.get_or_404(id)

    if request.method == "POST":
        nama_lengkap = request.form.get("nama_lengkap")
        email = request.form.get("email")
        role = request.form.get("role")
        password = request.form.get("password")

        # update data
        user.nama_lengkap = nama_lengkap
        user.email = email
        user.role = role

        if password.strip():
            user.password = bcrypt.generate_password_hash(password).decode("utf-8")

        db.session.commit()
        flash("Data user berhasil diperbarui!", "success")
        return redirect(url_for("admin_data_user"))

    return render_template("admin/dataUser/editUser.html", user=user)


# ======================= HAPUS USER (ADMIN) =======================
@app.route("/admin/hapus-user/<int:id>", methods=["POST"])
@login_required
@admin_required
def admin_hapus_user(id):
    user = User.query.get_or_404(id)
    if user.role == "admin":
        flash("Tidak bisa menghapus user dengan role admin!", "danger")
        return redirect(url_for("admin_data_user"))

    db.session.delete(user)
    db.session.commit()
    flash("User berhasil dihapus.", "success")
    return redirect(url_for("admin_data_user"))


# ======================= PROFILE ADMIN =======================
@app.route("/admin/profile", methods=["GET", "POST"])
@login_required
@admin_required
def admin_profile():
    # ==== Bersihkan flash lama (misalnya 'Login berhasil!') ====
    flashes = session.get('_flashes', [])
    session['_flashes'] = [f for f in flashes if "Profil berhasil diperbarui!" in f]

    if request.method == "POST":
        nama_lengkap = request.form.get("nama_lengkap")
        email = request.form.get("email")
        password = request.form.get("password")

        # Update data admin
        current_user.nama_lengkap = nama_lengkap
        current_user.email = email

        if password.strip():
            current_user.password = bcrypt.generate_password_hash(password).decode("utf-8")

        db.session.commit()
        flash("Profil berhasil diperbarui!", "success")
        return redirect(url_for("admin_profile"))

    return render_template("admin/profileAdmin/profileAdmin.html", user=current_user)

# ======================= LOGOUT (USER & ADMIN) =======================
@app.route("/logout")
@login_required
def logout():
    session.pop('_flashes', None)
    logout_user()
    flash("Anda berhasil logout.", "info")
    return redirect(url_for("login"))

# ======================= MAIN =======================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000, debug=True)
