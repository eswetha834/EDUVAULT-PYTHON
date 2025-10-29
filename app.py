from flask import Flask, render_template, request
import sqlite3, hashlib, qrcode, os

app = Flask(__name__)

# ---------- Database Setup ----------
# Create database and table if not exists
with sqlite3.connect('database.db') as conn:
    conn.execute('''CREATE TABLE IF NOT EXISTS certificates
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     student_name TEXT,
                     reg_no TEXT,
                     course TEXT,
                     year TEXT,
                     certificate_hash TEXT,
                     file_path TEXT)''')
    conn.commit()


# ---------- Route 1: Upload Certificate ----------
@app.route('/', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        student_name = request.form['name']
        reg_no = request.form['regno']
        course = request.form['course']
        year = request.form['year']
        file = request.files['file']

        # Ensure folders exist
        os.makedirs('certificates', exist_ok=True)
        os.makedirs('static/qrcodes', exist_ok=True)

        # Save uploaded certificate
        filepath = os.path.join('certificates', file.filename)
        file.save(filepath)

        # Generate unique hash for verification
        data = f"{student_name}{reg_no}{course}{year}"
        certificate_hash = hashlib.sha256(data.encode()).hexdigest()

        # Generate QR code that links to verification page
        verify_url = f"http://127.0.0.1:5000/verify/{certificate_hash}"
        qr = qrcode.make(verify_url)
        qr_filename = f"{reg_no}.png"
        qr.save(os.path.join('static/qrcodes', qr_filename))

        # Store data in database
        with sqlite3.connect('database.db') as conn:
            cur = conn.cursor()
            cur.execute('''INSERT INTO certificates 
                           (student_name, reg_no, course, year, certificate_hash, file_path)
                           VALUES (?, ?, ?, ?, ?, ?)''',
                        (student_name, reg_no, course, year, certificate_hash, filepath))
            conn.commit()

        # Render result page with QR code and hash
        return render_template('result.html',
                               name=student_name,
                               qr_code=qr_filename,
                               hash=certificate_hash)

    # Show upload page
    return render_template('upload.html')


# ---------- Route 2: Verify Certificate ----------
@app.route('/verify/<hash_value>')
def verify(hash_value):
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM certificates WHERE certificate_hash=?", (hash_value,))
        data = cur.fetchone()

    if data:
        return render_template('verify.html', data=data)
    else:
        return "❌ Invalid or Fake Certificate"


# ---------- Run App ----------
if __name__ == '__main__':
    app.run(debug=True)
