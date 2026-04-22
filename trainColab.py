import os  # untuk operasi sistem (misalnya mengakses direktori)
import numpy as np  # untuk manipulasi data numerik/array
import matplotlib.pyplot as plt  # untuk visualisasi data/grafik
import tensorflow as tf  # framework utama deep learning
from tensorflow.keras.preprocessing.image import ImageDataGenerator  # untuk augmentasi & preprocessing gambar
from tensorflow.keras.applications import ResNet50V2  # impor arsitektur CNN ResNet50V2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout  # layer fully connected, pooling, dan dropout
from tensorflow.keras.models import Model  # untuk membangun model kustom (Functional API)
from tensorflow.keras.optimizers import Adam  # optimizer Adam untuk training
from google.colab import drive  # akses Google Drive di Colab

# Mount Google Drive
drive.mount('/content/drive')

# Path dataset di Google Drive (pastikan folder train/val/test sesuai struktur)
dataset_path = "/content/drive/MyDrive/Colab Notebooks/dataset/daunpisang_8020/"

# Menentukan parameter dasar gambar dan batch
img_height, img_width = 224, 224   # Ukuran input gambar (sesuai ResNet50V2)
batch_size = 32                    # Jumlah gambar per batch saat training

# Membuat generator untuk data training (dengan augmentasi untuk memperbanyak variasi data)
train_datagen = ImageDataGenerator(
    rescale=1./255,                # Normalisasi pixel ke rentang [0,1]
    rotation_range=20,             # Rotasi acak hingga 20 derajat
    horizontal_flip=True,          # Membalik gambar secara horizontal
    fill_mode='nearest',           # Cara mengisi piksel kosong setelah rotasi
    brightness_range=[0.8, 1.2]    # Variasi kecerahan gambar
)

# Generator untuk data validasi dan test (hanya normalisasi tanpa augmentasi)
val_datagen = ImageDataGenerator(rescale=1./255)

# Memuat data training dari folder train
train_generator = train_datagen.flow_from_directory(
    os.path.join(dataset_path, 'train'),  # Path folder train
    target_size=(img_height, img_width),  # Resize gambar ke 224x224
    batch_size=batch_size,                # Ukuran batch
    class_mode='categorical'              # Label dalam bentuk one-hot (multi-kelas)
)

# Memuat data validasi dari folder val
val_generator = val_datagen.flow_from_directory(
    os.path.join(dataset_path, 'val'),
    target_size=(img_height, img_width),
    batch_size=batch_size,
    class_mode='categorical'
)

# Memuat data test dari folder test
test_generator = val_datagen.flow_from_directory(
    os.path.join(dataset_path, 'test'),
    target_size=(img_height, img_width),
    batch_size=batch_size,
    class_mode='categorical',
    shuffle=False                         # Tidak acak agar urutan label sesuai untuk evaluasi
)

# Mengimpor model dasar ResNet50V2 yang sudah dilatih di dataset ImageNet
base_model = ResNet50V2(weights='imagenet', include_top=False, input_shape=(img_height, img_width, 3))
base_model.trainable = False  # Freeze layer ResNet agar bobot tidak ikut dilatih ulang

# Menambahkan layer kustom di atas model dasar
x = base_model.output
x = GlobalAveragePooling2D()(x)           # Merata-ratakan feature map menjadi 1D vector
x = Dropout(0.4)(x)                       # Dropout 40% untuk mencegah overfitting
x = Dense(128, activation='relu')(x)      # Fully connected layer dengan 128 neuron
outputs = Dense(5, activation='softmax')(x)  # Layer output dengan 5 kelas (Cordana, Healthy, Pestalotiopsis, Sigatoka, Nonbanana)

# Membuat model akhir dengan input dari ResNet50V2 dan output kustom
model = Model(inputs=base_model.input, outputs=outputs)

# Meng-compile model dengan optimizer Adam, loss categorical crossentropy, dan metrik akurasi
model.compile(optimizer=Adam(learning_rate=0.0001),
              loss='categorical_crossentropy',
              metrics=['accuracy'])

# Menampilkan ringkasan arsitektur model
model.summary()

# Melatih model menggunakan data training dan validasi
history = model.fit(
    train_generator,
    epochs=50,                 # Jumlah epoch (iterasi pelatihan)
    validation_data=val_generator
)

# Plot akurasi & loss
plt.figure(figsize=(10, 5))                                    # membuat canvas plot dengan ukuran 10x5 inci
plt.subplot(1, 2, 1)                                           # membuat subplot pertama (1 baris, 2 kolom, posisi ke-1)
plt.plot(history.history['accuracy'], label='Train Accuracy')  # plot akurasi data training
plt.plot(history.history['val_accuracy'], label='Val Accuracy')  # plot akurasi data validasi
plt.legend()                                                   # menampilkan keterangan garis (legend)
plt.title('Accuracy')                                          # judul grafik akurasi

plt.subplot(1, 2, 2)                                           # membuat subplot kedua (posisi ke-2)
plt.plot(history.history['loss'], label='Train Loss')          # plot nilai loss data training
plt.plot(history.history['val_loss'], label='Val Loss')        # plot nilai loss data validasi
plt.legend()                                                   # menampilkan keterangan garis (legend)
plt.title('Loss')                                              # judul grafik loss
plt.show()                                                     # menampilkan semua grafik

# Evaluasi model pada data test
test_loss, test_acc = model.evaluate(test_generator)
print(f'Akurasi pada data uji: {test_acc:.2%}')

# Evaluasi lebih detail
from sklearn.metrics import classification_report, confusion_matrix      # untuk membuat laporan dan matriks konfusi
import seaborn as sns                                                    # untuk visualisasi heatmap

test_generator.reset()                                                   # reset urutan data test agar sesuai sebelum prediksi
predictions = model.predict(test_generator)                              # melakukan prediksi pada seluruh data test
y_pred = np.argmax(predictions, axis=1)                                  # mengambil indeks kelas dengan probabilitas tertinggi

cm = confusion_matrix(test_generator.classes, y_pred)                    # membuat confusion matrix antara label asli dan prediksi
plt.figure(figsize=(8, 6))                                               # ukuran figure 8x6 inci
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',                       # menampilkan heatmap confusion matrix
            xticklabels=list(test_generator.class_indices.keys()),       # label sumbu X = kelas prediksi
            yticklabels=list(test_generator.class_indices.keys()))       # label sumbu Y = kelas sebenarnya
plt.xlabel('Predicted')                                                  # label sumbu X
plt.ylabel('True')                                                       # label sumbu Y
plt.title('Confusion Matrix')                                            # judul grafik
plt.show()                                                               # tampilkan heatmap

print('Classification Report:')                                          # judul output laporan klasifikasi
print(classification_report(test_generator.classes, y_pred,              # tampilkan precision, recall, f1-score
                            target_names=list(test_generator.class_indices.keys())))  # nama kelas sesuai urutan

# Simpan model
model.save('/content/drive/MyDrive/Colab Notebooks/pengujian_daunpisang8020_50.h5')
print("Model saved successfully!")

# Muat model yang sudah disimpan
loaded_model = tf.keras.models.load_model('/content/drive/MyDrive/Colab Notebooks/pengujian_daunpisang8020_50.h5')   # memuat model tersimpan (.h5) dari Google Drive

# Tampilkan label kelas
print("Label kelas dari model:")                                                                                      # mencetak judul daftar label kelas
print(list(test_generator.class_indices.keys()))                                                                      # menampilkan nama-nama kelas yang digunakan model
