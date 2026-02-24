from flask import Flask, jsonify, request, render_template, redirect, url_for, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import sqlite3, io
from datetime import date
from functools import wraps

app = Flask(__name__)
app.secret_key = "schoolbright2026"
DB = "school.db"

pdfmetrics.registerFont(TTFont('LaoFont', 'NotoSansLao-Regular.ttf'))

def connect():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def init_db():
    conn = connect()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'admin'
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        gender TEXT,
        class_name TEXT,
        phone TEXT,
        parent_phone TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS teachers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        gender TEXT,
        subject TEXT,
        phone TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        date TEXT,
        status TEXT,
        FOREIGN KEY (student_id) REFERENCES students(id)
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS grades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        subject TEXT,
        score REAL,
        FOREIGN KEY (student_id) REFERENCES students(id)
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS school_info (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        school_name TEXT,
        address TEXT,
        phone TEXT,
        principal TEXT
    )""")
    existing = c.execute("SELECT * FROM users WHERE username='admin'").fetchone()
    if not existing:
        c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", generate_password_hash("admin1234"), "admin"))
    conn.commit()
    conn.close()

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data = request.json
        conn = connect()
        user = conn.execute("SELECT * FROM users WHERE username=?", (data["username"],)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], data["password"]):
            session["user"] = user["username"]
            session["role"] = user["role"]
            return jsonify({"success": True})
        return jsonify({"success": False, "message": "ຊື່ຜູ້ໃຊ້ ຫຼື ລະຫັດຜ່ານບໍ່ຖືກຕ້ອງ!"})
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    return render_template("admin.html")

@app.route("/parent")
def parent():
    return render_template("parent.html")

@app.route("/api/students", methods=["GET"])
def get_students():
    conn = connect()
    students = conn.execute("SELECT * FROM students").fetchall()
    conn.close()
    return jsonify([dict(s) for s in students])

@app.route("/api/students", methods=["POST"])
@login_required
def add_student():
    data = request.json
    conn = connect()
    conn.execute("INSERT INTO students (name, gender, class_name, phone, parent_phone) VALUES (?, ?, ?, ?, ?)",
        (data["name"], data["gender"], data["class_name"], data["phone"], data["parent_phone"]))
    conn.commit()
    conn.close()
    return jsonify({"message": "ok"})

@app.route("/api/students/<int:sid>", methods=["DELETE"])
@login_required
def delete_student(sid):
    conn = connect()
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return jsonify({"message": "ok"})

@app.route("/api/teachers", methods=["GET"])
@login_required
def get_teachers():
    conn = connect()
    teachers = conn.execute("SELECT * FROM teachers").fetchall()
    conn.close()
    return jsonify([dict(t) for t in teachers])

@app.route("/api/teachers", methods=["POST"])
@login_required
def add_teacher():
    data = request.json
    conn = connect()
    conn.execute("INSERT INTO teachers (name, gender, subject, phone) VALUES (?, ?, ?, ?)",
        (data["name"], data["gender"], data["subject"], data["phone"]))
    conn.commit()
    conn.close()
    return jsonify({"message": "ok"})

@app.route("/api/teachers/<int:tid>", methods=["DELETE"])
@login_required
def delete_teacher(tid):
    conn = connect()
    conn.execute("DELETE FROM teachers WHERE id=?", (tid,))
    conn.commit()
    conn.close()
    return jsonify({"message": "ok"})

@app.route("/api/attendance", methods=["POST"])
@login_required
def mark_attendance():
    data = request.json
    today = date.today().strftime("%Y-%m-%d")
    conn = connect()
    conn.execute("INSERT INTO attendance (student_id, date, status) VALUES (?, ?, ?)",
        (data["student_id"], today, data["status"]))
    conn.commit()
    conn.close()
    return jsonify({"message": "ok"})

@app.route("/api/attendance/<int:sid>", methods=["GET"])
def get_attendance(sid):
    conn = connect()
    rows = conn.execute("SELECT a.date, a.status FROM attendance a WHERE a.student_id=? ORDER BY a.date DESC", (sid,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/attendance/today", methods=["GET"])
@login_required
def get_today_attendance():
    today = date.today().strftime("%Y-%m-%d")
    conn = connect()
    rows = conn.execute("SELECT s.name, s.class_name, a.status FROM attendance a JOIN students s ON a.student_id=s.id WHERE a.date=?", (today,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/grades", methods=["POST"])
@login_required
def add_grade():
    data = request.json
    conn = connect()
    conn.execute("INSERT INTO grades (student_id, subject, score) VALUES (?, ?, ?)",
        (data["student_id"], data["subject"], data["score"]))
    conn.commit()
    conn.close()
    return jsonify({"message": "ok"})

@app.route("/api/grades/<int:sid>", methods=["GET"])
def get_grades(sid):
    conn = connect()
    rows = conn.execute("SELECT subject, score FROM grades WHERE student_id=?", (sid,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/dashboard", methods=["GET"])
@login_required
def get_dashboard():
    conn = connect()
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_teachers = conn.execute("SELECT COUNT(*) FROM teachers").fetchone()[0]
    today = date.today().strftime("%Y-%m-%d")
    came = conn.execute("SELECT COUNT(*) FROM attendance WHERE date=? AND status='ມາ'", (today,)).fetchone()[0]
    absent = conn.execute("SELECT COUNT(*) FROM attendance WHERE date=? AND status='ຂາດ'", (today,)).fetchone()[0]
    conn.close()
    return jsonify({"total_students": total_students, "total_teachers": total_teachers, "came_today": came, "absent_today": absent})

@app.route("/api/school", methods=["GET"])
def get_school():
    conn = connect()
    info = conn.execute("SELECT * FROM school_info LIMIT 1").fetchone()
    conn.close()
    return jsonify(dict(info) if info else {})

@app.route("/api/school", methods=["POST"])
@login_required
def save_school():
    data = request.json
    conn = connect()
    conn.execute("DELETE FROM school_info")
    conn.execute("INSERT INTO school_info (school_name, address, phone, principal) VALUES (?, ?, ?, ?)",
        (data["school_name"], data["address"], data["phone"], data["principal"]))
    conn.commit()
    conn.close()
    return jsonify({"message": "ok"})

def make_pdf(title, subtitle, headers, rows, col_widths, color):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    title_style = styles["Title"].clone("lao_title")
    title_style.fontName = "LaoFont"
    heading_style = styles["Heading2"].clone("lao_heading")
    heading_style.fontName = "LaoFont"
    elements.append(Paragraph(title, title_style))
    elements.append(Paragraph(subtitle, heading_style))
    elements.append(Spacer(1, 12))
    data = [headers] + [list(r) for r in rows]
    table = Table(data, colWidths=col_widths)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor(color)),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,-1), "LaoFont"),
        ("FONTSIZE", (0,0), (-1,-1), 10),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f8f9fa")]),
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("PADDING", (0,0), (-1,-1), 6),
    ]))
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return buffer

@app.route("/api/pdf/students")
@login_required
def pdf_students():
    conn = connect()
    students = conn.execute("SELECT * FROM students").fetchall()
    school = conn.execute("SELECT * FROM school_info LIMIT 1").fetchone()
    conn.close()
    school_name = school["school_name"] if school else "School Bright"
    rows = [[str(s["id"]), s["name"], s["gender"], s["class_name"], s["phone"] or "", s["parent_phone"] or ""] for s in students]
    buf = make_pdf(school_name, "ລາຍງານລາຍຊື່ນັກຮຽນ", ["ID", "ຊື່", "ເພດ", "ຫ້ອງ", "ເບີໂທ", "ເບີຜູ້ປົກຄອງ"], rows, [30, 120, 50, 50, 90, 100], "#0062ff")
    return send_file(buf, mimetype="application/pdf", download_name="students.pdf")

@app.route("/api/pdf/attendance")
@login_required
def pdf_attendance():
    conn = connect()
    rows = conn.execute("SELECT s.name, s.class_name, a.status, a.date FROM attendance a JOIN students s ON a.student_id=s.id ORDER BY a.date DESC").fetchall()
    school = conn.execute("SELECT * FROM school_info LIMIT 1").fetchone()
    conn.close()
    school_name = school["school_name"] if school else "School Bright"
    data = [[r["name"], r["class_name"], r["status"], r["date"]] for r in rows]
    buf = make_pdf(school_name, "ລາຍງານການເຂົ້າຮຽນ", ["ຊື່", "ຫ້ອງ", "ສະຖານະ", "ວັນທີ"], data, [150, 80, 80, 100], "#28a745")
    return send_file(buf, mimetype="application/pdf", download_name="attendance.pdf")

@app.route("/api/pdf/grades")
@login_required
def pdf_grades():
    conn = connect()
    rows = conn.execute("SELECT s.name, s.class_name, g.subject, g.score FROM grades g JOIN students s ON g.student_id=s.id ORDER BY s.name").fetchall()
    school = conn.execute("SELECT * FROM school_info LIMIT 1").fetchone()
    conn.close()
    school_name = school["school_name"] if school else "School Bright"
    data = [[r["name"], r["class_name"], r["subject"], str(r["score"]),
        "ດີເລີດ" if r["score"] >= 90 else "ດີ" if r["score"] >= 75 else "ຜ່ານ" if r["score"] >= 60 else "ຕ້ອງປັບປຸງ"] for r in rows]
    buf = make_pdf(school_name, "ລາຍງານຄະແນນນັກຮຽນ", ["ຊື່", "ຫ້ອງ", "ວິຊາ", "ຄະແນນ", "ລະດັບ"], data, [120, 60, 100, 60, 80], "#dc3545")
    return send_file(buf, mimetype="application/pdf", download_name="grades.pdf")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)