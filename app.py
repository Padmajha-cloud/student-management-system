import os
import sqlite3
from functools import wraps
from flask import (
    Flask, render_template, request,
    redirect, session, url_for
)

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY")

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

if not app.secret_key or not ADMIN_USERNAME or not ADMIN_PASSWORD:
    raise RuntimeError("Please configure SECRET_KEY, ADMIN_USERNAME and ADMIN_PASSWORD.")

# Database initialization
def init_db():
    conn = sqlite3.connect("students.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            student_name TEXT,
            department TEXT,
            email TEXT,
            phone TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


# Login protection
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "logged_in" not in session:
            return redirect(url_for("home"))
        return function(*args, **kwargs)
    return wrapper


# Login page
@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("dashboard"))

        return "Invalid username or password"

    return render_template("login.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# Dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# Student registration
@app.route("/students", methods=["GET", "POST"])
@login_required
def students():
    if request.method == "POST":
        student_id = request.form["student_id"]
        student_name = request.form["student_name"]
        department = request.form["department"]
        email = request.form["email"]
        phone = request.form["phone"]

        conn = sqlite3.connect("students.db")

        try:
            conn.execute(
                """INSERT INTO students
                VALUES (?, ?, ?, ?, ?)""",
                (student_id, student_name, department, email, phone)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return "Student ID already exists!"

        conn.close()

        return render_template(
            "students.html",
            student_id=student_id,
            student_name=student_name,
            department=department,
            email=email,
            phone=phone
        )

    return render_template("students.html")


# View all students
@app.route("/view_students")
@login_required
def view_students():
    conn = sqlite3.connect("students.db")
    conn.row_factory = sqlite3.Row

    students_list = conn.execute(
        "SELECT * FROM students"
    ).fetchall()

    conn.close()

    return render_template(
        "view_students.html",
        students=students_list
    )


# Delete student
@app.route("/delete_student/<student_id>", methods=["POST"])
@login_required
def delete_student(student_id):
    conn = sqlite3.connect("students.db")

    conn.execute(
        "DELETE FROM students WHERE student_id = ?",
        (student_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("view_students"))


# Edit student
@app.route("/edit_student/<student_id>", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    conn = sqlite3.connect("students.db")
    conn.row_factory = sqlite3.Row

    if request.method == "POST":
        student_name = request.form["student_name"]
        department = request.form["department"]
        email = request.form["email"]
        phone = request.form["phone"]

        conn.execute(
            """UPDATE students
            SET student_name = ?, department = ?, email = ?, phone = ?
            WHERE student_id = ?""",
            (student_name, department, email, phone, student_id)
        )

        conn.commit()
        conn.close()

        return redirect(url_for("view_students"))

    student = conn.execute(
        "SELECT * FROM students WHERE student_id = ?",
        (student_id,)
    ).fetchone()

    conn.close()

    if student is None:
        return "Student not found", 404

    return render_template(
        "edit_student.html",
        student=student
    )


if __name__ == "__main__":
    app.run(debug=False)
    