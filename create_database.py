import sqlite3
import os

# Tentukan path database di folder xampp
db_path = r'C:\xampp\htdocs\sistem_deteksi\deteksi.db'

# Hapus database lama jika ada (opsional)
if os.path.exists(db_path):
    print(f"Database sudah ada di: {db_path}")
    overwrite = input("Apakah ingin membuat ulang database? (y/n): ")
    if overwrite.lower() == 'y':
        os.remove(db_path)
        print("Database lama dihapus.")
    else:
        print("Membatalkan pembuatan database.")
        exit()

# Koneksi ke database (akan dibuat otomatis jika belum ada)
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("Membuat tabel sessions...")
# Buat tabel sessions
cursor.execute('''
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_time TEXT NOT NULL,
    end_time TEXT,
    duration REAL DEFAULT 0,
    total_events INTEGER DEFAULT 0,
    average_severity REAL DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
''')

print("Membuat tabel detections...")
# Buat tabel detections
cursor.execute('''
CREATE TABLE IF NOT EXISTS detections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    timestamp TEXT NOT NULL,
    reason TEXT,
    severity INTEGER CHECK(severity >= 0 AND severity <= 100),
    pitch REAL,
    yaw REAL,
    roll REAL,
    duration REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
)
''')

# Buat index untuk performa lebih baik
print("Membuat index...")
cursor.execute('''
CREATE INDEX IF NOT EXISTS idx_detections_session_id 
ON detections(session_id)
''')

cursor.execute('''
CREATE INDEX IF NOT EXISTS idx_sessions_start_time 
ON sessions(start_time)
''')

# Commit perubahan
conn.commit()

# Verifikasi tabel yang dibuat
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print("\n" + "="*50)
print("DATABASE BERHASIL DIBUAT!")
print("="*50)
print(f"Lokasi: {db_path}")
print(f"\nTabel yang dibuat:")
for table in tables:
    print(f"  - {table[0]}")

# Tampilkan struktur tabel sessions
print("\n" + "-"*50)
print("Struktur tabel SESSIONS:")
print("-"*50)
cursor.execute("PRAGMA table_info(sessions)")
for col in cursor.fetchall():
    print(f"  {col[1]:20} {col[2]:10}")

# Tampilkan struktur tabel detections
print("\n" + "-"*50)
print("Struktur tabel DETECTIONS:")
print("-"*50)
cursor.execute("PRAGMA table_info(detections)")
for col in cursor.fetchall():
    print(f"  {col[1]:20} {col[2]:10}")

print("\n" + "="*50)

# Tutup koneksi
conn.close()

print("\nDatabase siap digunakan!")
print(f"Anda bisa membuka database dengan DB Browser for SQLite")
print(f"atau langsung digunakan di aplikasi Flask Anda.")