# Sistem Klasifikasi Penyakit Daun Pisang 🍌

Sistem ini adalah aplikasi berbasis web yang digunakan untuk mengklasifikasikan kondisi daun pisang menjadi 5 kategori menggunakan metode Convolutional Neural Network (CNN) dengan arsitektur **ResNet50v2**. Aplikasi web ini dibangun menggunakan **Flask** (Python) dan terintegrasi dengan database MySQL.

## Kategori Klasifikasi
Model dapat mengenali 5 kategori/kelas gambar daun pisang:
1. Black Sigatoka
2. Cordana
3. Healthy (Sehat)
4. Yellow Sigatoka
5. Bukan Daun Pisang

## Fitur Aplikasi
- **Registrasi & Login**: Autentikasi user dan admin yang aman menggunakan `Flask-Login` dan `Flask-Bcrypt`.
- **User Dashboard**: Pengguna dapat mengunggah gambar daun pisang untuk diklasifikasi secara real-time.
- **Riwayat Klasifikasi (User)**: Pengguna dapat melihat hasil deteksi yang pernah dilakukan sebelumnya.
- **Admin Dashboard**: Admin dapat mengelola dan memantau akun pengguna serta melihat keseluruhan riwayat hasil klasifikasi dari semua pengguna.
- **Validasi Gambar**: Sistem otomatis mengecek ukuran gambar (maksimal 20 MB) dan resolusi piksel sebelum diproses agar server tidak terbebani (mencegah *DecompressionBomb*).

## Teknologi yang Digunakan
- **Backend/Framework**: Python 3, Flask
- **Machine Learning**: TensorFlow, Keras (Arsitektur ResNet50v2)
- **Database**: MySQL, SQLAlchemy (ORM)
- **Image Processing**: Pillow (PIL), NumPy
- **Frontend**: HTML, CSS, JavaScript, Bootstrap (Jinja2 Templates)

---

## 🚀 Cara Menjalankan Project (Local Environment)

### 1. Clone Repository
```bash
git clone
cd Flask_CNN
```

### 2. Setup Virtual Environment (Direkomendasikan)
Buat dan aktifkan virtual environment agar library tidak bentrok dengan project Python lainnya.
```bash
python -m venv venv

# Pengguna Windows:
venv\Scripts\activate

# Pengguna Mac/Linux:
source venv/bin/activate
```

### 3. Install Dependensi
```bash
pip install -r requirements.txt
```

### 4. Setup Database (MySQL)
- Pastikan server database (seperti XAMPP/MySQL) sudah berjalan.
- Buat database baru dengan nama `flask_db`.
- Import file `flask_db.sql` ke dalam database untuk mendapatkan skema tabel awal, atau Anda bisa langsung jalankan aplikasi karena library SQLAlchemy akan otomatis men-generate tabel (`db.create_all()`) bila tabel kosong.

> **Note:** Jika URL atau kredensial MySQL (username/password) Anda berbeda, ubah pada baris konfigurasi di file `app.py`:
> ```python
> app.config['SQLALCHEMY_DATABASE_URI'] = "mysql+pymysql://root:password_anda@localhost/flask_db"
> ```

### 5. Jalankan Aplikasi Web
```bash
python app.py
```
Aplikasi berhasil dijalankan dan dapat diakses pada browser di [http://localhost:5000/](http://localhost:5000/).

---

## 📂 Struktur Direktori Utama
- `app.py`: File utama (Backend) yang mengatur seluruh routing dan logika program Flask.
- `model/`: Folder yang berisi file _pretrained model_ dalam bentuk `.h5`.
- `templates/`: Folder yang memuat komponen HTML dan UI dari sistem.
- `static/`: Folder tempat file assets (CSS, gambar) serta `uploads/` untuk user.
- `trainColab.py`: Skrip training algoritma CNN yang dijalankan sebelumnya pada platform Google Colab.

---
