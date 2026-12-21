# SaludDesk TI 🏥💻

**SaludDesk TI** es un sistema web de gestión de tickets y soporte técnico interno diseñado para instituciones de salud en Colombia. Permite centralizar el reporte de incidencias tecnológicas, gestionar usuarios por áreas y controlar el acceso mediante roles (**Soporte TI** vs. **Solicitante**).

---

## 🚀 Características Principales

### 🔐 Autenticación y Seguridad

* Inicio de sesión y registro con contraseñas encriptadas (`werkzeug.security`).
* Control de acceso basado en roles (**`soporte`** y **`solicitante`**).
* Validación de tipos de documento de Colombia: **CC** (Cédula de Ciudadanía), **CE** (Cédula de Extranjería), **PA** (Pasaporte) y **PPT** (Permiso por Protección Temporal).
* **Gestión de Perfil:** edición de datos personales (nombres, apellidos y documento) y cambio directo de contraseña con validación de clave actual.
* **Recuperación de Contraseña Inteligente (2 pasos):**
  * **Solicitante:** requiere indicar el motivo del cambio y queda pendiente de aprobación por el área de Soporte TI.
  * **Soporte TI:** puede restablecer su contraseña directamente para evitar bloqueos administrativos.

### 🎫 Gestión de Tickets

* Creación de incidencias con título, descripción, prioridad (**Baja**, **Media**, **Alta**) y asignación automática de solicitante y área (con opción para reportar en nombre de otro empleado).
* Seguimiento de estados: **Pendiente → En revisión → Resuelto**.
* **Notas técnicas:** únicamente el personal de Soporte TI puede actualizar estados y registrar observaciones de resolución.
* Filtros por estado y prioridad desde el panel principal.

### 📊 Panel Administrativo y Reportes (Exclusivo Soporte TI)

* Vista de **Usuarios registrados** con información de área y rol.
* Bandeja de **Solicitudes de cambio de contraseña** con opciones para aprobar o rechazar.
* **Reportes y Estadísticas** con gráficas interactivas (`Chart.js`):
  * Distribución de tickets por estado (*Pendiente*, *En revisión*, *Resuelto*).
  * Áreas que más solicitan soporte (ordenadas de mayor a menor).
  * Ranking de usuarios con más solicitudes registradas.

---

## 🛠️ Tecnologías Utilizadas

* **Backend:** Python 3, Flask
* **Base de Datos:** SQLite3
* **Frontend:** HTML5, Bootstrap 5, Bootstrap Icons, Chart.js
* **Seguridad:** Werkzeug (hash de contraseñas), manejo de sesiones

---

## 📁 Estructura del Proyecto

```text
SaludDesk/
├── app.py                  # Rutas, lógica de negocio y control de roles
├── database.py             # Esquema de la base de datos e inicialización
├── saluddesk.db            # Base de datos SQLite (generada al ejecutar database.py)
├── .gitignore              # Archivos excluidos del repositorio
└── templates/
    ├── base.html           # Plantilla base y barra de navegación
    ├── login.html          # Inicio de sesión
    ├── registro.html       # Registro de nuevos solicitantes
    ├── olvide_password.html# Recuperación de contraseña (2 pasos)
    ├── index.html          # Panel principal de tickets y filtros
    ├── nuevo_ticket.html   # Formulario de reporte de fallas
    ├── detalle_ticket.html # Detalle, estado y notas técnicas
    ├── perfil.html         # Edición de perfil y cambio de contraseña
    ├── usuarios.html       # Listado de usuarios (solo soporte)
    ├── solicitudes_password.html # Aprobación de claves (solo soporte)
    └── reportes.html       # Gráficas y estadísticas (solo soporte)
```

---

## ⚙️ Instalación y Ejecución Local

1. **Clona este repositorio:**

   ```bash
   git clone https://github.com/TU_USUARIO/SaludDesk.git
   cd SaludDesk
   ```

2. **Instala las dependencias:**

   ```bash
   pip install flask werkzeug
   ```

3. **Inicializa la base de datos:**

   ```bash
   python database.py
   ```

4. **Ejecuta la aplicación:**

   ```bash
   python app.py
   ```

5. **Abre tu navegador en:**

   ```text
   http://127.0.0.1:5000
   ```

---

## 👤 Usuarios de Prueba

Al ejecutar `database.py` por primera vez se crean los siguientes usuarios con la contraseña :

| Rol | Correo | Área | Contraseña |
| :--- | :--- | :--- | :--- |
| **Soporte TI** | `soporte@saluddesk.com` | Sistemas | soporte26 |
| **Solicitante** | `laura@saluddesk.com` | Recepción | laura2026 |
| **Solicitante** | `carlos@saluddesk.com` | Ecografía | carlos2026 |

---

## 🔒 Notas de Seguridad para Producción

* Se recomienda configurar `app.secret_key` mediante variables de entorno.
* No subas el archivo `saluddesk.db` a repositorios públicos (añádelo a tu `.gitignore`).

---

## 📄 Licencia

Este proyecto fue desarrollado con fines de portafolio y demostración técnica.
