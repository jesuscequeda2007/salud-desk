from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, init_db

app = Flask(__name__)
app.secret_key = "saluddesk_secret_key_dev"

init_db()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        correo = request.form["correo"].strip().lower()
        password = request.form["password"]

        conn = get_db_connection()
        usuario = conn.execute(
            """
            SELECT u.*, a.nombre AS area_nombre
            FROM usuarios u
            JOIN areas a ON u.area_id = a.id
            WHERE u.correo = ?
            """,
            (correo,),
        ).fetchone()
        conn.close()

        if usuario and check_password_hash(usuario["password_hash"], password):
            nombre_completo = f"{usuario['nombres']} {usuario['apellidos']}".strip()
            session["user_id"] = usuario["id"]
            session["user_nombre"] = nombre_completo
            session["user_rol"] = usuario["rol"]
            session["user_area_id"] = usuario["area_id"]
            session["user_area_nombre"] = usuario["area_nombre"]
            flash(f"Bienvenido, {nombre_completo}.", "success")
            return redirect(url_for("index"))
        else:
            flash("Correo o contraseña incorrectos.", "danger")

    return render_template("login.html")


@app.route("/registro", methods=["GET", "POST"])
def registro():
    conn = get_db_connection()

    if request.method == "POST":
        nombres = request.form["nombres"].strip()
        apellidos = request.form["apellidos"].strip()
        tipo_documento = request.form["tipo_documento"]
        numero_documento = request.form["numero_documento"].strip()
        correo = request.form["correo"].strip().lower()
        area_id = request.form["area_id"]
        password = request.form["password"]

        existe = conn.execute(
            "SELECT id FROM usuarios WHERE correo = ?", (correo,)
        ).fetchone()

        if existe:
            flash("Ese correo ya está registrado.", "warning")
        elif (
            nombres
            and apellidos
            and tipo_documento in TIPOS_DOCUMENTO
            and numero_documento
            and correo
            and area_id
            and len(password) >= 6
        ):
            conn.execute(
                """
                INSERT INTO usuarios (
                    nombres, apellidos, tipo_documento, numero_documento,
                    correo, password_hash, rol, area_id
                ) VALUES (?, ?, ?, ?, ?, ?, 'solicitante', ?)
                """,
                (
                    nombres,
                    apellidos,
                    tipo_documento,
                    numero_documento,
                    correo,
                    generate_password_hash(password),
                    area_id,
                ),
            )
            conn.commit()
            conn.close()
            flash("Cuenta creada. Ya puedes iniciar sesión.", "success")
            return redirect(url_for("login"))
        else:
            flash("Completa todos los campos (contraseña mínima de 6 caracteres).", "danger")

    areas = conn.execute("SELECT * FROM areas ORDER BY nombre").fetchall()
    conn.close()
    return render_template("registro.html", areas=areas, tipos_doc=TIPOS_DOCUMENTO)



@app.route("/logout")
def logout():
    session.clear()
    flash("Has cerrado sesión correctamente.", "info")
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    estado_filtro = request.args.get("estado", "")
    prioridad_filtro = request.args.get("prioridad", "")
    es_soporte = session["user_rol"] == "soporte"

    conn = get_db_connection()

    # Condición base según el rol
    where_base = "" if es_soporte else "WHERE usuario_id = ?"
    params_base = [] if es_soporte else [session["user_id"]]

    def contar(condicion_extra=""):
        if where_base:
            sql = f"SELECT COUNT(*) FROM tickets {where_base} {condicion_extra}"
        else:
            sql = f"SELECT COUNT(*) FROM tickets {condicion_extra.replace('AND', 'WHERE', 1)}"
        return conn.execute(sql, params_base).fetchone()[0]

    totales = {
        "todos": contar(),
        "pendiente": contar("AND estado = 'Pendiente'"),
        "revision": contar("AND estado = 'En revisión'"),
        "resuelto": contar("AND estado = 'Resuelto'"),
    }

    query = """
        SELECT t.*, a.nombre AS area_nombre,
               (u.nombres || ' ' || u.apellidos) AS solicitante
        FROM tickets t
        JOIN areas a ON t.area_id = a.id
        JOIN usuarios u ON t.usuario_id = u.id
        WHERE 1=1
    """
    params = []

    if not es_soporte:
        query += " AND t.usuario_id = ?"
        params.append(session["user_id"])

    if estado_filtro:
        query += " AND t.estado = ?"
        params.append(estado_filtro)

    if prioridad_filtro:
        query += " AND t.prioridad = ?"
        params.append(prioridad_filtro)

    query += " ORDER BY t.id DESC"
    tickets = conn.execute(query, params).fetchall()
    conn.close()

    return render_template(
        "index.html",
        tickets=tickets,
        totales=totales,
        estado_filtro=estado_filtro,
        prioridad_filtro=prioridad_filtro,
    )


@app.route("/nuevo", methods=["GET", "POST"])
@login_required
def nuevo_ticket():
    conn = get_db_connection()

    if request.method == "POST":
        titulo = request.form["titulo"].strip()
        descripcion = request.form["descripcion"].strip()
        prioridad = request.form["prioridad"]
        para_otro = request.form.get("para_otro") == "on"
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M")

        if para_otro:
            usuario_id = request.form.get("usuario_id", session["user_id"])
            area_id = request.form.get("area_id", session["user_area_id"])
        else:
            usuario_id = session["user_id"]
            area_id = session["user_area_id"]

        if titulo and descripcion and usuario_id and area_id:
            conn.execute(
                """
                INSERT INTO tickets (
                    titulo, descripcion, usuario_id, area_id,
                    prioridad, estado, fecha_creacion, fecha_cierre
                ) VALUES (?, ?, ?, ?, ?, 'Pendiente', ?, NULL)
                """,
                (titulo, descripcion, usuario_id, area_id, prioridad, ahora),
            )
            conn.commit()
            conn.close()
            flash("Ticket creado correctamente.", "success")
            return redirect(url_for("index"))
        else:
            flash("Por favor completa todos los campos obligatorios.", "danger")

    areas = conn.execute("SELECT * FROM areas ORDER BY nombre").fetchall()
    usuarios = conn.execute(
        """
        SELECT id, (nombres || ' ' || apellidos) AS nombre_completo, area_id
        FROM usuarios
        ORDER BY nombres, apellidos
        """
    ).fetchall()
    conn.close()

    return render_template(
        "nuevo_ticket.html",
        areas=areas,
        usuarios=usuarios,
    )


@app.route("/ticket/<int:ticket_id>")
@login_required
def detalle_ticket(ticket_id):
    conn = get_db_connection()
    ticket = conn.execute(
        """
        SELECT t.*, a.nombre AS area_nombre,
               (u.nombres || ' ' || u.apellidos) AS solicitante
        FROM tickets t
        JOIN areas a ON t.area_id = a.id
        JOIN usuarios u ON t.usuario_id = u.id
        WHERE t.id = ?
        """,
        (ticket_id,),
    ).fetchone()

    if ticket is None:
        conn.close()
        flash("El ticket solicitado no existe.", "danger")
        return redirect(url_for("index"))

    # Un solicitante no puede abrir tickets de otra persona
    if session["user_rol"] != "soporte" and ticket["usuario_id"] != session["user_id"]:
        conn.close()
        flash("No tienes permiso para ver ese ticket.", "danger")
        return redirect(url_for("index"))

    notas = conn.execute(
        "SELECT * FROM notas_soporte WHERE ticket_id = ? ORDER BY id DESC",
        (ticket_id,),
    ).fetchall()
    conn.close()

    return render_template("detalle_ticket.html", ticket=ticket, notas=notas)


@app.route("/ticket/<int:ticket_id>/estado", methods=["POST"])
@login_required
def actualizar_estado(ticket_id):
    if session["user_rol"] != "soporte":
        flash("Solo el personal de soporte puede cambiar el estado.", "danger")
        return redirect(url_for("detalle_ticket", ticket_id=ticket_id))

    nuevo_estado = request.form["estado"]
    fecha_cierre = (
        datetime.now().strftime("%Y-%m-%d %H:%M")
        if nuevo_estado == "Resuelto"
        else None
    )

    conn = get_db_connection()
    conn.execute(
        "UPDATE tickets SET estado = ?, fecha_cierre = ? WHERE id = ?",
        (nuevo_estado, fecha_cierre, ticket_id),
    )
    conn.commit()
    conn.close()

    flash(f"Estado actualizado a '{nuevo_estado}'.", "success")
    return redirect(url_for("detalle_ticket", ticket_id=ticket_id))


@app.route("/ticket/<int:ticket_id>/nota", methods=["POST"])
@login_required
def agregar_nota(ticket_id):
    if session["user_rol"] != "soporte":
        flash("Solo el personal de soporte puede agregar notas técnicas.", "danger")
        return redirect(url_for("detalle_ticket", ticket_id=ticket_id))

    comentario = request.form["comentario"].strip()
    if comentario:
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO notas_soporte (ticket_id, comentario, fecha) VALUES (?, ?, ?)",
            (ticket_id, comentario, ahora),
        )
        conn.commit()
        conn.close()
        flash("Nota técnica agregada.", "success")
    else:
        flash("La nota no puede estar vacía.", "warning")

    return redirect(url_for("detalle_ticket", ticket_id=ticket_id))

TIPOS_DOCUMENTO = {
    "CC": "Cédula de Ciudadanía (CC)",
    "CE": "Cédula de Extranjería (CE)",
    "PA": "Pasaporte (PA)",
    "PPT": "Permiso por Protección Temporal (PPT)",
}


@app.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    conn = get_db_connection()

    if request.method == "POST":
        nombres = request.form["nombres"].strip()
        apellidos = request.form["apellidos"].strip()
        tipo_documento = request.form["tipo_documento"]
        numero_documento = request.form["numero_documento"].strip()

        if nombres and apellidos and tipo_documento in TIPOS_DOCUMENTO and numero_documento:
            conn.execute(
                """
                UPDATE usuarios
                SET nombres = ?, apellidos = ?, tipo_documento = ?, numero_documento = ?
                WHERE id = ?
                """,
                (nombres, apellidos, tipo_documento, numero_documento, session["user_id"]),
            )
            conn.commit()
            session["user_nombre"] = f"{nombres} {apellidos}".strip()
            flash("Tus datos de perfil fueron actualizados.", "success")
        else:
            flash("Completa todos los campos correctamente.", "danger")

    usuario = conn.execute(
        """
        SELECT u.*, a.nombre AS area_nombre
        FROM usuarios u
        JOIN areas a ON u.area_id = a.id
        WHERE u.id = ?
        """,
        (session["user_id"],),
    ).fetchone()
    conn.close()

    return render_template("perfil.html", usuario=usuario, tipos_doc=TIPOS_DOCUMENTO)


@app.route("/olvide-password", methods=["GET", "POST"])
def olvide_password():
    paso = "verificar"
    usuario_encontrado = None

    if request.method == "POST":
        accion = request.form.get("accion")
        correo = request.form.get("correo", "").strip().lower()

        conn = get_db_connection()
        usuario = conn.execute(
            "SELECT id, nombres, apellidos, correo, rol FROM usuarios WHERE correo = ?",
            (correo,),
        ).fetchone()

        if not usuario:
            conn.close()
            flash("No existe un usuario registrado con ese correo.", "danger")
            return render_template("olvide_password.html", paso="verificar")

        # Paso 1: Verificar correo y detectar rol
        if accion == "verificar":
            conn.close()
            return render_template(
                "olvide_password.html",
                paso="formulario",
                usuario=usuario,
            )

        # Paso 2: Procesar cambio según el rol
        if accion == "cambiar":
            nueva_password = request.form.get("nueva_password", "")
            confirmar_password = request.form.get("confirmar_password", "")

            if len(nueva_password) < 6:
                conn.close()
                flash("La contraseña debe tener al menos 6 caracteres.", "warning")
                return render_template("olvide_password.html", paso="formulario", usuario=usuario)

            if nueva_password != confirmar_password:
                conn.close()
                flash("Las contraseñas no coinciden.", "warning")
                return render_template("olvide_password.html", paso="formulario", usuario=usuario)

            # Si es SOPORTE: cambio directo sin permiso
            if usuario["rol"] == "soporte":
                conn.execute(
                    "UPDATE usuarios SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(nueva_password), usuario["id"]),
                )
                conn.commit()
                conn.close()
                flash("Contraseña de Soporte actualizada. Ya puedes iniciar sesión.", "success")
                return redirect(url_for("login"))

            # Si es SOLICITANTE: requiere motivo y aprobación de soporte
            else:
                motivo = request.form.get("motivo", "").strip()
                if not motivo:
                    conn.close()
                    flash("Debes indicar el motivo del cambio de contraseña.", "warning")
                    return render_template("olvide_password.html", paso="formulario", usuario=usuario)

                ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
                conn.execute(
                    """
                    INSERT INTO solicitudes_password (
                        usuario_id, nueva_password_hash, motivo, estado, fecha_solicitud
                    ) VALUES (?, ?, ?, 'Pendiente', ?)
                    """,
                    (usuario["id"], generate_password_hash(nueva_password), motivo, ahora),
                )
                conn.commit()
                conn.close()
                flash("Solicitud enviada. Soporte TI revisará y aprobará el cambio.", "info")
                return redirect(url_for("login"))

        conn.close()

    return render_template("olvide_password.html", paso=paso, usuario=usuario_encontrado)



@app.route("/solicitudes-password")
@login_required
def solicitudes_password():
    if session["user_rol"] != "soporte":
        flash("No tienes permiso para acceder a esta sección.", "danger")
        return redirect(url_for("index"))

    conn = get_db_connection()
    solicitudes = conn.execute(
        """
        SELECT s.*, (u.nombres || ' ' || u.apellidos) AS usuario_nombre,
               u.correo, a.nombre AS area_nombre
        FROM solicitudes_password s
        JOIN usuarios u ON s.usuario_id = u.id
        JOIN areas a ON u.area_id = a.id
        ORDER BY s.id DESC
        """
    ).fetchall()
    conn.close()

    return render_template("solicitudes_password.html", solicitudes=solicitudes)


@app.route("/solicitudes-password/<int:solicitud_id>/<accion>", methods=["POST"])
@login_required
def responder_solicitud_password(solicitud_id, accion):
    if session["user_rol"] != "soporte":
        flash("No tienes permiso para realizar esta acción.", "danger")
        return redirect(url_for("index"))

    conn = get_db_connection()
    solicitud = conn.execute(
        "SELECT * FROM solicitudes_password WHERE id = ? AND estado = 'Pendiente'",
        (solicitud_id,),
    ).fetchone()

    if not solicitud:
        conn.close()
        flash("Solicitud no encontrada o ya procesada.", "warning")
        return redirect(url_for("solicitudes_password"))

    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")

    if accion == "aprobar":
        conn.execute(
            "UPDATE usuarios SET password_hash = ? WHERE id = ?",
            (solicitud["nueva_password_hash"], solicitud["usuario_id"]),
        )
        conn.execute(
            "UPDATE solicitudes_password SET estado = 'Aprobada', fecha_respuesta = ? WHERE id = ?",
            (ahora, solicitud_id),
        )
        flash("Cambio de contraseña aprobado y aplicado.", "success")
    elif accion == "rechazar":
        conn.execute(
            "UPDATE solicitudes_password SET estado = 'Rechazada', fecha_respuesta = ? WHERE id = ?",
            (ahora, solicitud_id),
        )
        flash("Solicitud de cambio de contraseña rechazada.", "info")

    conn.commit()
    conn.close()
    return redirect(url_for("solicitudes_password"))

@app.route("/usuarios")
@login_required
def listar_usuarios():
    if session["user_rol"] != "soporte":
        flash("No tienes permiso para ver esta sección.", "danger")
        return redirect(url_for("index"))

    conn = get_db_connection()
    usuarios = conn.execute(
        """
        SELECT u.id, (u.nombres || ' ' || u.apellidos) AS nombre,
               u.correo, u.rol, a.nombre AS area_nombre
        FROM usuarios u
        JOIN areas a ON u.area_id = a.id
        ORDER BY u.id ASC
        """
    ).fetchall()
    conn.close()

    return render_template("usuarios.html", usuarios=usuarios)

@app.route("/perfil/cambiar-password", methods=["POST"])
@login_required
def cambiar_password_perfil():
    password_actual = request.form["password_actual"]
    nueva_password = request.form["nueva_password"]
    confirmar_password = request.form["confirmar_password"]

    conn = get_db_connection()
    usuario = conn.execute(
        "SELECT password_hash FROM usuarios WHERE id = ?",
        (session["user_id"],),
    ).fetchone()

    if not usuario or not check_password_hash(usuario["password_hash"], password_actual):
        conn.close()
        flash("La contraseña actual es incorrecta.", "danger")
        return redirect(url_for("perfil"))

    if len(nueva_password) < 6:
        conn.close()
        flash("La nueva contraseña debe tener al menos 6 caracteres.", "warning")
        return redirect(url_for("perfil"))

    if nueva_password != confirmar_password:
        conn.close()
        flash("La nueva contraseña y su confirmación no coinciden.", "warning")
        return redirect(url_for("perfil"))

    conn.execute(
        "UPDATE usuarios SET password_hash = ? WHERE id = ?",
        (generate_password_hash(nueva_password), session["user_id"]),
    )
    conn.commit()
    conn.close()

    flash("Tu contraseña ha sido actualizada correctamente.", "success")
    return redirect(url_for("perfil"))

@app.route("/reportes")
@login_required
def reportes():
    if session["user_rol"] != "soporte":
        flash("No tienes permiso para ver los reportes.", "danger")
        return redirect(url_for("index"))

    conn = get_db_connection()

    # 1. Conteo por estado (Pendiente, En revisión, Resuelto)
    estados_raw = conn.execute(
        """
        SELECT estado, COUNT(*) AS total
        FROM tickets
        GROUP BY estado
        """
    ).fetchall()
    conteo_estados = {"Pendiente": 0, "En revisión": 0, "Resuelto": 0}
    for fila in estados_raw:
        if fila["estado"] in conteo_estados:
            conteo_estados[fila["estado"]] = fila["total"]

    # 2. Áreas que más piden soporte (de mayor a menor)
    areas_top = conn.execute(
        """
        SELECT a.nombre AS area, COUNT(t.id) AS total
        FROM areas a
        LEFT JOIN tickets t ON t.area_id = a.id
        GROUP BY a.id, a.nombre
        ORDER BY total DESC, a.nombre ASC
        """
    ).fetchall()

    # 3. Usuarios que más solicitan soporte (de mayor a menor)
    solicitantes_top = conn.execute(
        """
        SELECT (u.nombres || ' ' || u.apellidos) AS nombre,
               a.nombre AS area,
               COUNT(t.id) AS total
        FROM tickets t
        JOIN usuarios u ON t.usuario_id = u.id
        JOIN areas a ON u.area_id = a.id
        GROUP BY u.id, nombre, a.nombre
        ORDER BY total DESC, nombre ASC
        LIMIT 10
        """
    ).fetchall()

    total_tickets = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    conn.close()

    return render_template(
        "reportes.html",
        conteo_estados=conteo_estados,
        areas_top=areas_top,
        solicitantes_top=solicitantes_top,
        total_tickets=total_tickets,
    )


if __name__ == "__main__":
    app.run(debug=True)
