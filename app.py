from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "secreto123"

# -------- BASE DE DATOS --------
def crear_bd():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        correo TEXT UNIQUE,
        password TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS materias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT,
        semestre INTEGER,
        color TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS links (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        materia_id INTEGER,
        url TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS progreso (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        materia_id INTEGER,
        porcentaje INTEGER
    )''')

    conn.commit()
    conn.close()

crear_bd()

# -------- MATERIAS --------
def insertar_materias():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    materias = {
        1: ["Matemáticas 1","Lengua y comunicación 1","Química 1","Ciencias Sociales 1","Ingles 1","Humanidades 1","Cultura Digital 1"],
        2: ["Matemáticas 2","Lengua y comunicación 2","Física 1","Ciencias Sociales 2","Cultura Digital 2","Ingles 2",],
        3: ["Matemáticas 3","Biología 1","Lengua y comunicación 3","Ingles 3"],
        4: ["Matemáticas 4","Historia 1","Ingles 4","Química 2","Ciencias Sociales 3"],
        5: ["Matemáticas 5","Física 2","Historia 2","Ingles 5",],
        6: ["Matemáticas 6","Historia 3","Biología 2","Humanidades 3","Dibujo Técnico"]
    }

    colores = ["#ff6b6b","#feca57","#48dbfb","#1dd1a1","#5f27cd","#ff9ff3"]

    cursor.execute("DELETE FROM materias")
    cursor.execute("DELETE FROM links")

    for semestre, lista in materias.items():
        for materia in lista:
            cursor.execute(
                "INSERT INTO materias (nombre, semestre, color) VALUES (?,?,?)",
                (materia, semestre, colores[semestre-1])
            )
            materia_id = cursor.lastrowid

            cursor.execute(
                "INSERT INTO links (materia_id, url) VALUES (?,?)",
                (materia_id, "https://drive.google.com/")
            )

    conn.commit()
    conn.close()

insertar_materias()

# -------- RUTAS --------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/registro", methods=["GET","POST"])
def registro():
    if request.method == "POST":
        nombre = request.form["nombre"]
        correo = request.form["correo"]
        password = request.form["password"]

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO usuarios (nombre, correo, password) VALUES (?,?,?)",
                       (nombre, correo, password))
        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("registro.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        correo = request.form["correo"]
        password = request.form["password"]

        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM usuarios WHERE correo=? AND password=?",
                       (correo, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session["usuario"] = user[0]
            return redirect("/dashboard")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/dashboard")
def dashboard():
    if "usuario" not in session:
        return redirect("/login")

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("""
    SELECT m.id, m.nombre, m.semestre, m.color,
    IFNULL(p.porcentaje,0)
    FROM materias m
    LEFT JOIN progreso p
    ON m.id = p.materia_id AND p.usuario_id=?
    ORDER BY m.semestre
    """,(session["usuario"],))

    materias = cursor.fetchall()
    conn.close()

    return render_template("dashboard.html", materias=materias)

@app.route("/materia/<int:id>")
def materia(id):
    if "usuario" not in session:
        return redirect("/login")

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("SELECT url FROM links WHERE materia_id=?", (id,))
    link = cursor.fetchone()

    cursor.execute("SELECT porcentaje FROM progreso WHERE usuario_id=? AND materia_id=?",
                   (session["usuario"], id))
    prog = cursor.fetchone()

    progreso = prog[0] if prog else 0

    conn.close()

    return render_template("materia.html", link=link[0], materia_id=id, progreso=progreso)

@app.route("/progreso/<int:materia_id>", methods=["POST"])
def progreso(materia_id):
    p1 = int(request.form["p1"])
    p2 = int(request.form["p2"])
    p3 = int(request.form["p3"])

    total = p1 + p2 + p3

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("DELETE FROM progreso WHERE usuario_id=? AND materia_id=?",
                   (session["usuario"], materia_id))

    cursor.execute("INSERT INTO progreso (usuario_id, materia_id, porcentaje) VALUES (?,?,?)",
                   (session["usuario"], materia_id, total))

    conn.commit()
    conn.close()

    return redirect("/dashboard")

@app.route("/perfil")
def perfil():
    if "usuario" not in session:
        return redirect("/login")

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("SELECT nombre, correo FROM usuarios WHERE id=?",
                   (session["usuario"],))
    user = cursor.fetchone()

    conn.close()

    return render_template("perfil.html", user=user)

if __name__ == "__main__":
    app.run(debug=True) 