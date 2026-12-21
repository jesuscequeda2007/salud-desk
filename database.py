import os
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "saluddesk.db")


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Tabla de áreas del centro de salud
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS areas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE
        )
    """)

    # 2. Tabla de usuarios (con nombres, apellidos y documento colombiano)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombres TEXT NOT NULL,
            apellidos TEXT NOT NULL DEFAULT '',
            tipo_documento TEXT NOT NULL DEFAULT 'CC'
                CHECK (tipo_documento IN ('CC', 'CE', 'PA', 'PPT')),
            numero_documento TEXT NOT NULL DEFAULT '',
            correo TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            rol TEXT NOT NULL CHECK (rol IN ('solicitante', 'soporte')),
            area_id INTEGER NOT NULL,
            FOREIGN KEY (area_id) REFERENCES areas (id)
        )
    """)

    # 3. Tabla de tickets
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            usuario_id INTEGER NOT NULL,
            area_id INTEGER NOT NULL,
            prioridad TEXT NOT NULL CHECK (prioridad IN ('Baja', 'Media', 'Alta')),
            estado TEXT NOT NULL DEFAULT 'Pendiente'
                CHECK (estado IN ('Pendiente', 'En revisión', 'Resuelto')),
            fecha_creacion TEXT NOT NULL,
            fecha_cierre TEXT,
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id),
            FOREIGN KEY (area_id) REFERENCES areas (id)
        )
    """)

    # 4. Tabla de notas técnicas
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notas_soporte (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            comentario TEXT NOT NULL,
            fecha TEXT NOT NULL,
            FOREIGN KEY (ticket_id) REFERENCES tickets (id) ON DELETE CASCADE
        )
    """)

    # 5. Tabla de solicitudes de cambio de contraseña (aprobadas por Soporte)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS solicitudes_password (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            nueva_password_hash TEXT NOT NULL,
            motivo TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Pendiente'
                CHECK (estado IN ('Pendiente', 'Aprobada', 'Rechazada')),
            fecha_solicitud TEXT NOT NULL,
            fecha_respuesta TEXT,
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        )
    """)

    # Áreas por defecto
    areas_default = [
        "Recepción",
        "Ecografía",
        "Rayos X",
        "Facturación",
        "Administración",
        "Sistemas"
    ]
    for area in areas_default:
        cursor.execute("INSERT OR IGNORE INTO areas (nombre) VALUES (?)", (area,))

    # Usuarios de prueba (clave para todos: 123456)
    cursor.execute("SELECT COUNT(*) FROM usuarios")
    if cursor.fetchone()[0] == 0:
        usuarios_demo = [
            ("Técnico", "de Sistemas", "CC", "1090000001", "soporte@saluddesk.com", generate_password_hash("123456"), "soporte", 6),
            ("Laura", "Gómez", "CC", "1090000002", "laura@saluddesk.com", generate_password_hash("123456"), "solicitante", 1),
            ("Carlos", "Pérez", "CC", "1090000003", "carlos@saluddesk.com", generate_password_hash("123456"), "solicitante", 2),
        ]
        cursor.executemany("""
            INSERT INTO usuarios (
                nombres, apellidos, tipo_documento, numero_documento,
                correo, password_hash, rol, area_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, usuarios_demo)

    # Tickets de ejemplo
    cursor.execute("SELECT COUNT(*) FROM tickets")
    if cursor.fetchone()[0] == 0:
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
        tickets_demo = [
            ("Impresora no imprime recibos", "La impresora térmica de recepción muestra luz roja.", 2, 1, "Alta", "Pendiente", ahora, None),
            ("Lentitud en equipo de lectura", "El computador de la sala 2 tarda mucho en abrir imágenes.", 3, 2, "Media", "En revisión", ahora, None),
        ]
        cursor.executemany("""
            INSERT INTO tickets (
                titulo, descripcion, usuario_id, area_id,
                prioridad, estado, fecha_creacion, fecha_cierre
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, tickets_demo)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Base de datos '{DB_NAME}' inicializada correctamente.")
