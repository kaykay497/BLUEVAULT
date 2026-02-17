from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect('bluevault.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        # Tabel Produk dengan Modal untuk hitung laba
        conn.execute('''CREATE TABLE IF NOT EXISTS produk 
            (id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT UNIQUE, modal INTEGER, harga INTEGER, stok INTEGER)''')
        # Tabel Laporan Keuangan
        conn.execute('''CREATE TABLE IF NOT EXISTS laporan 
            (id INTEGER PRIMARY KEY AUTOINCREMENT, nama_barang TEXT, jumlah INTEGER, 
             total_harga INTEGER, laba INTEGER, waktu TEXT)''')
        conn.commit()

init_db()

@app.context_processor
def utility_processor():
    def format_rp(value):
        return "{:,.0f}".format(value or 0).replace(",", ".")
    return dict(format_rp=format_rp)

@app.route('/')
def index():
    conn = get_db()
    items = conn.execute('SELECT * FROM produk').fetchall()
    laporan = conn.execute('SELECT * FROM laporan ORDER BY id DESC LIMIT 8').fetchall()
    
    # Kalkulasi Keuangan
    total_revenue = conn.execute('SELECT SUM(total_harga) FROM laporan').fetchone()[0] or 0
    total_laba = conn.execute('SELECT SUM(laba) FROM laporan').fetchone()[0] or 0
    
    return render_template('index.html', items=items, laporan=laporan, 
                           total_revenue=total_revenue, total_laba=total_laba,
                           nama_produk=[i['nama'] for i in items], 
                           stok_produk=[i['stok'] for i in items])

@app.route('/update', methods=['POST'])
def update():
    nama = request.form.get('nama').strip().upper()
    modal = int(request.form.get('modal'))
    harga = int(request.form.get('harga'))
    stok = int(request.form.get('stok'))
    
    conn = get_db()
    # Logika Anti-Double (UPSERT)
    conn.execute('''INSERT INTO produk (nama, modal, harga, stok) VALUES (?, ?, ?, ?)
                    ON CONFLICT(nama) DO UPDATE SET 
                    modal=excluded.modal, harga=excluded.harga, stok=stok+excluded.stok''', 
                 (nama, modal, harga, stok))
    conn.commit()
    return redirect(url_for('index'))

@app.route('/jual', methods=['POST'])
def jual():
    id_p = request.form.get('id_produk')
    qty = int(request.form.get('jumlah'))
    
    conn = get_db()
    p = conn.execute('SELECT * FROM produk WHERE id = ?', (id_p,)).fetchone()
    
    if p and p['stok'] >= qty:
        total = qty * p['harga']
        laba = (p['harga'] - p['modal']) * qty
        waktu = datetime.now().strftime("%H:%M | %d %b")
        
        conn.execute('UPDATE produk SET stok = stok - ? WHERE id = ?', (qty, id_p))
        conn.execute('INSERT INTO laporan (nama_barang, jumlah, total_harga, laba, waktu) VALUES (?,?,?,?,?)',
                     (p['nama'], qty, total, laba, waktu))
        conn.commit()
    return redirect(url_for('index'))

@app.route('/hapus/<int:id>')
def hapus(id):
    conn = get_db()
    conn.execute('DELETE FROM produk WHERE id = ?', (id,))
    conn.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)