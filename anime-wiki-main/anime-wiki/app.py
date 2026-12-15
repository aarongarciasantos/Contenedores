import os
import sqlite3

from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from uuid import uuid4

from models import Personaje


# Configuración

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "wiki-anime-clave-cambiar-en-produccion")

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_INSTANCE = os.path.join(CARPETA, "instance")
os.makedirs(CARPETA_INSTANCE, exist_ok=True)
BASE_DATOS = os.path.join(CARPETA_INSTANCE, "wiki_anime.db")
CARPETA_IMAGENES = os.path.join(CARPETA, "static", "uploads")
CARPETA_PERFILES = os.path.join(CARPETA_IMAGENES, "perfiles")
CARPETA_ARCHIVOS = os.path.join(CARPETA_INSTANCE, "archivos_publicaciones")
os.makedirs(CARPETA_IMAGENES, exist_ok=True)
os.makedirs(CARPETA_PERFILES, exist_ok=True)
os.makedirs(CARPETA_ARCHIVOS, exist_ok=True)
EXTENSIONES_IMAGEN = {"png", "jpg", "jpeg", "gif", "webp"}
EXTENSIONES_ARCHIVOS = {"png", "jpg", "jpeg", "gif", "webp", "pdf", "txt", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "zip", "rar"}

MAX_PERSONAJES = 5
CATEGORIAS = ["General", "Series", "Personajes", "Recomendaciones", "Teorías"]


# Personajes que vienen en la wiki

TRIGGER = [
    {"slug": "ryuko", "imagen": "img/studio_trigger/ryuko.png", "nombre": "Ryuko Matoi", "anime": "Kill la Kill",
     "descripcion": "Una estudiante que busca al responsable de la muerte de su padre.",
     "habilidades": "Senketsu y espada de media tijera"},
    {"slug": "satsuki", "imagen": "img/studio_trigger/satsuki.png", "nombre": "Satsuki Kiryuin", "anime": "Kill la Kill",
     "descripcion": "La presidenta del consejo de la Academia Honnouji.",
     "habilidades": "Espada Bakuzan y Junketsu"},
    {"slug": "akko", "imagen": "img/studio_trigger/akko.png", "nombre": "Akko Kagari", "anime": "Little Witch Academia",
     "descripcion": "Una chica que quiere convertirse en una gran bruja.",
     "habilidades": "Magia y bastón Shiny Rod"},
    {"slug": "lio", "imagen": "img/studio_trigger/lio.jpg", "nombre": "Lio Fotia", "anime": "Promare",
     "descripcion": "El líder de un grupo de personas que tienen poderes de fuego.",
     "habilidades": "Control del fuego"},
    {"slug": "michiru", "imagen": "img/studio_trigger/michiru.png", "nombre": "Michiru Kagemori", "anime": "BNA",
     "descripcion": "Una chica que puede transformarse en un animal.",
     "habilidades": "Transformación y fuerza"},
]

DAI_GURREN = [
    {"slug": "simon", "imagen": "img/dai_gurren/simon.png", "nombre": "Simon", "anime": "Tengen Toppa Gurren Lagann",
     "descripcion": "Un chico que encuentra el robot Lagann y se une a la lucha.",
     "habilidades": "Pilotar Lagann y poder espiral"},
    {"slug": "kamina", "imagen": "img/dai_gurren/kamina.png", "nombre": "Kamina", "anime": "Tengen Toppa Gurren Lagann",
     "descripcion": "Es uno de los fundadores del Equipo Gurren y anima al grupo.",
     "habilidades": "Lucha con espada y pilotaje"},
    {"slug": "yoko", "imagen": "img/dai_gurren/yoko.png", "nombre": "Yoko Littner", "anime": "Tengen Toppa Gurren Lagann",
     "descripcion": "Una luchadora que ayuda a Simon y Kamina.",
     "habilidades": "Buena puntería y manejo de rifle"},
    {"slug": "nia", "imagen": "img/dai_gurren/nia.png", "nombre": "Nia Teppelin", "anime": "Tengen Toppa Gurren Lagann",
     "descripcion": "Una chica que conoce a Simon y se une al grupo.",
     "habilidades": "Ayudar y apoyar a sus compañeros"},
    {"slug": "viral", "imagen": "img/dai_gurren/viral.png", "nombre": "Viral", "anime": "Tengen Toppa Gurren Lagann",
     "descripcion": "Un guerrero que al principio es enemigo del Equipo Gurren.",
     "habilidades": "Lucha y pilotaje de robots"},
    {"slug": "kittan", "imagen": "img/dai_gurren/kittan.png", "nombre": "Kittan Bachika", "anime": "Tengen Toppa Gurren Lagann",
     "descripcion": "El líder de los Hermanos Negros.",
     "habilidades": "Manejo de armas y pilotaje"},
    {"slug": "leeron", "imagen": "img/dai_gurren/leeron.gif", "nombre": "Leeron", "anime": "Tengen Toppa Gurren Lagann",
     "descripcion": "Es el mecánico y el técnico del grupo.",
     "habilidades": "Reparar robots y máquinas"},
]

CATALOGOS = {
    "trigger": TRIGGER,
    "dai-gurren": DAI_GURREN
}


# Base de datos

def conectar_bd():
    """Conecta con la base de datos."""
    conexion = sqlite3.connect(BASE_DATOS)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def inicializar_bd():
    """Crea las tablas si todavía no están creadas."""
    ruta_sql = os.path.join(CARPETA, "schema.sql")
    with open(ruta_sql, "r", encoding="utf-8") as archivo:
        script = archivo.read()

    conexion = conectar_bd()
    try:
        conexion.executescript(script)

        # Si la base de datos ya existía, añadimos las columnas nuevas.
        columnas_usuarios = conexion.execute("PRAGMA table_info(usuarios)").fetchall()
        if not any(columna["name"] == "foto_perfil" for columna in columnas_usuarios):
            conexion.execute("ALTER TABLE usuarios ADD COLUMN foto_perfil TEXT")

        columnas_publicaciones = conexion.execute(
            "PRAGMA table_info(publicaciones)"
        ).fetchall()
        if not any(columna["name"] == "imagen" for columna in columnas_publicaciones):
            conexion.execute("ALTER TABLE publicaciones ADD COLUMN imagen TEXT")

        columnas_personajes = conexion.execute(
            "PRAGMA table_info(personajes)"
        ).fetchall()
        nombres_columnas_personajes = {columna["name"] for columna in columnas_personajes}
        if "imagen" not in nombres_columnas_personajes:
            conexion.execute("ALTER TABLE personajes ADD COLUMN imagen TEXT")
        if "es_catalogo" not in nombres_columnas_personajes:
            conexion.execute(
                "ALTER TABLE personajes ADD COLUMN es_catalogo INTEGER NOT NULL DEFAULT 0"
            )

        # Los personajes que ya se habían añadido desde el catálogo se reconocen
        # por la ruta de su imagen original. Así conservan su origen tras actualizar.
        for grupo_catalogo in CATALOGOS.values():
            for personaje_catalogo in grupo_catalogo:
                conexion.execute(
                    """UPDATE personajes SET es_catalogo = 1
                       WHERE imagen = ? AND nombre = ? AND anime = ?""",
                    (personaje_catalogo["imagen"], personaje_catalogo["nombre"],
                     personaje_catalogo["anime"])
                )

        conexion.commit()
    finally:
        conexion.close()


# Al iniciar la aplicación se prepara la base de datos.
inicializar_bd()


# Funciones para las imágenes que se suben al foro

def guardar_imagen(archivo, subcarpeta=None):
    """Guarda una imagen subida y devuelve su ruta dentro de static."""
    if archivo is None or archivo.filename == "":
        return None

    nombre = secure_filename(archivo.filename)
    if "." not in nombre:
        raise ValueError("El archivo no parece una imagen válida.")

    extension = nombre.rsplit(".", 1)[1].lower()
    if extension not in EXTENSIONES_IMAGEN:
        raise ValueError("Solo puedes subir imágenes PNG, JPG, JPEG, GIF o WEBP.")

    carpeta_destino = CARPETA_IMAGENES
    parte_ruta = "uploads"
    if subcarpeta:
        carpeta_destino = os.path.join(CARPETA_IMAGENES, subcarpeta)
        parte_ruta += "/" + subcarpeta
    os.makedirs(carpeta_destino, exist_ok=True)

    nombre_final = uuid4().hex + "_" + nombre
    archivo.save(os.path.join(carpeta_destino, nombre_final))
    return parte_ruta + "/" + nombre_final


def borrar_imagen(nombre):
    """Borra una imagen subida. No borra imágenes que vienen con el catálogo."""
    if not nombre or not nombre.startswith("uploads/"):
        return

    nombre_archivo = nombre.replace("uploads/", "", 1)
    ruta = os.path.abspath(os.path.join(CARPETA_IMAGENES, nombre_archivo))
    carpeta_base = os.path.abspath(CARPETA_IMAGENES) + os.sep
    if not ruta.startswith(carpeta_base):
        return
    if os.path.isfile(ruta):
        try:
            os.remove(ruta)
        except OSError:
            pass


def guardar_archivo_publicacion(archivo):
    """Guarda un archivo adjunto y devuelve sus datos para la base de datos."""
    if archivo is None or archivo.filename == "":
        return None

    nombre_original = secure_filename(archivo.filename)
    if not nombre_original or "." not in nombre_original:
        raise ValueError("El archivo adjunto no tiene un nombre válido.")

    extension = nombre_original.rsplit(".", 1)[1].lower()
    if extension not in EXTENSIONES_ARCHIVOS:
        raise ValueError("Tipo de archivo no permitido. Usa imágenes, PDF, DOCX, XLSX, PPTX, TXT o ZIP.")

    nombre_guardado = uuid4().hex + "_" + nombre_original
    archivo.save(os.path.join(CARPETA_ARCHIVOS, nombre_guardado))
    return {
        "nombre_original": nombre_original,
        "ruta": "archivos_publicaciones/" + nombre_guardado
    }


def borrar_archivo_publicacion(ruta_archivo):
    """Borra un archivo adjunto que está dentro de la carpeta de publicaciones."""
    if not ruta_archivo or not ruta_archivo.startswith("archivos_publicaciones/"):
        return

    nombre_archivo = os.path.basename(ruta_archivo)
    ruta = os.path.join(CARPETA_ARCHIVOS, nombre_archivo)
    if os.path.isfile(ruta):
        try:
            os.remove(ruta)
        except OSError:
            pass


# Funciones que se usan varias veces


def leer_personajes(usuario_id):
    """Busca los personajes guardados por el usuario."""
    conexion = conectar_bd()
    try:
        return conexion.execute(
            "SELECT * FROM personajes WHERE usuario_id = ? ORDER BY id DESC",
            (usuario_id,)
        ).fetchall()
    finally:
        conexion.close()


def datos_formulario_personaje():
    return {
        "nombre": request.form.get("nombre", "").strip(),
        "anime": request.form.get("anime", "").strip(),
        "descripcion": request.form.get("descripcion", "").strip(),
        "habilidades": request.form.get("habilidades", "").strip(),
    }


def mostrar_formulario_personaje(datos=None, titulo="Añadir personaje"):
    if datos is None:
        datos = {}

    return render_template(
        "formulario.html",
        personaje=datos,
        titulo=titulo
    )


def buscar_personaje(usuario_id, personaje_id):
    conexion = conectar_bd()
    try:
        return conexion.execute(
            "SELECT * FROM personajes WHERE id = ? AND usuario_id = ?",
            (personaje_id, usuario_id)
        ).fetchone()
    finally:
        conexion.close()


def validar_publicacion(titulo, contenido, categoria):
    if len(titulo) < 5 or len(titulo) > 100:
        raise ValueError("El título debe tener entre 5 y 100 caracteres.")
    if len(contenido) < 10 or len(contenido) > 5000:
        raise ValueError("El texto debe tener entre 10 y 5000 caracteres.")
    if categoria not in CATEGORIAS:
        raise ValueError("Selecciona una categoría válida.")


# Registro y login

@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "GET":
        return render_template("registro.html")

    nombre_usuario = request.form.get("nombre_usuario", "").strip()
    email = request.form.get("email", "").strip().lower()
    contrasena = request.form.get("contrasena", "")
    repetir = request.form.get("repetir_contrasena", "")
    foto_guardada = None

    try:
        if len(nombre_usuario) < 3 or len(nombre_usuario) > 30 or not all(letra.isalnum() or letra in "_.-" for letra in nombre_usuario):
            raise ValueError("El nombre de usuario debe tener entre 3 y 30 caracteres y solo puede contener letras, números, punto, guion o guion bajo.")
        if len(email) > 120 or "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Escribe un correo electrónico válido.")
        if len(contrasena) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres.")
        if contrasena != repetir:
            raise ValueError("Las contraseñas no coinciden.")

        # La foto es opcional: si no se elige, el perfil muestra la inicial del usuario.
        foto_guardada = guardar_imagen(request.files.get("foto_perfil"), "perfiles")

        conexion = conectar_bd()
        try:
            conexion.execute(
                "INSERT INTO usuarios (nombre_usuario, email, contrasena, foto_perfil) VALUES (?, ?, ?, ?)",
                (nombre_usuario, email, generate_password_hash(contrasena), foto_guardada)
            )
            conexion.commit()
        finally:
            conexion.close()

        flash("Cuenta creada correctamente. Ya puedes iniciar sesión.", "success")
        return redirect(url_for("login"))

    except ValueError as error:
        if foto_guardada:
            borrar_imagen(foto_guardada)
        flash(str(error), "error")
    except sqlite3.IntegrityError:
        if foto_guardada:
            borrar_imagen(foto_guardada)
        flash("Ese nombre de usuario o correo ya está registrado.", "error")
    except sqlite3.Error:
        if foto_guardada:
            borrar_imagen(foto_guardada)
        flash("No se ha podido guardar el usuario en la base de datos.", "error")

    return render_template("registro.html", nombre_usuario=nombre_usuario, email=email), 400

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    # Aceptamos varios nombres por si la plantilla es de una versión anterior.
    identificador = (
        request.form.get("identificador")
        or request.form.get("nombre_usuario")
        or request.form.get("email")
        or request.form.get("usuario")
        or ""
    ).strip()
    contrasena = request.form.get("contrasena") or request.form.get("password") or ""

    if not identificador or not contrasena:
        flash("Escribe tu usuario o correo y tu contraseña.", "error")
        return render_template("login.html", identificador=identificador), 400

    conexion = conectar_bd()
    try:
        usuario = conexion.execute(
            """SELECT * FROM usuarios
               WHERE nombre_usuario = ? COLLATE NOCASE
                  OR email = ? COLLATE NOCASE""",
            (identificador, identificador)
        ).fetchone()

        contrasena_correcta = False
        if usuario is not None:
            # Comprobamos la contraseña guardada como hash.
            try:
                contrasena_correcta = check_password_hash(usuario["contrasena"], contrasena)
            except (ValueError, TypeError):
                contrasena_correcta = False

            # Compatibilidad con cuentas antiguas que pudieran tener la contraseña
            # guardada sin hash. Si coincide, la convertimos a hash al iniciar sesión.
            if not contrasena_correcta and usuario["contrasena"] == contrasena:
                conexion.execute(
                    "UPDATE usuarios SET contrasena = ? WHERE id = ?",
                    (generate_password_hash(contrasena), usuario["id"])
                )
                conexion.commit()
                contrasena_correcta = True

    except sqlite3.Error:
        flash("No se ha podido consultar la base de datos.", "error")
        return render_template("login.html", identificador=identificador), 500
    finally:
        conexion.close()

    if usuario is None or not contrasena_correcta:
        flash("El usuario o la contraseña no son correctos.", "error")
        return render_template("login.html", identificador=identificador), 400

    # Empezamos una sesión nueva.
    session.clear()
    session["usuario_id"] = usuario["id"]
    session["nombre_usuario"] = usuario["nombre_usuario"]
    session["foto_perfil"] = usuario["foto_perfil"]
    flash("Has iniciado sesión correctamente.", "success")
    return redirect(url_for("inicio"))


@app.route("/logout", methods=["POST"])
def logout():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    session.clear()
    flash("Has cerrado sesión.", "success")
    return redirect(url_for("login"))


# Publicaciones y comentarios

@app.route("/")
def inicio():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    consulta = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "")

    sql = """SELECT publicaciones.*, usuarios.nombre_usuario AS autor,
                    usuarios.foto_perfil AS autor_foto,
                    (SELECT COUNT(*) FROM archivos_publicacion
                     WHERE archivos_publicacion.publicacion_id = publicaciones.id) AS numero_archivos,
                    (SELECT COUNT(*) FROM likes_publicaciones
                     WHERE likes_publicaciones.publicacion_id = publicaciones.id) AS numero_likes,
                    (SELECT COUNT(*) FROM likes_publicaciones
                     WHERE likes_publicaciones.publicacion_id = publicaciones.id
                       AND likes_publicaciones.usuario_id = ?) AS usuario_dio_like
             FROM publicaciones
             JOIN usuarios ON publicaciones.usuario_id = usuarios.id"""
    condiciones = []
    parametros = [session["usuario_id"]]

    if categoria in CATEGORIAS:
        condiciones.append("publicaciones.categoria = ?")
        parametros.append(categoria)

    if consulta:
        condiciones.append(
            "(publicaciones.titulo LIKE ? OR publicaciones.contenido LIKE ? OR usuarios.nombre_usuario LIKE ?)"
        )
        texto = "%" + consulta + "%"
        parametros.extend([texto, texto, texto])

    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)

    sql += " ORDER BY publicaciones.fecha_creacion DESC"

    conexion = conectar_bd()
    try:
        publicaciones = conexion.execute(sql, parametros).fetchall()
    except sqlite3.Error:
        flash("No se ha podido cargar el feed.", "error")
        publicaciones = []
    finally:
        conexion.close()

    return render_template(
        "index.html",
        publicaciones=publicaciones,
        consulta=consulta,
        categoria=categoria,
        categorias=CATEGORIAS
    )


@app.route("/publicaciones/nueva", methods=["GET", "POST"])
def nueva_publicacion():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    if request.method == "GET":
        return render_template(
            "publicacion_formulario.html",
            titulo_pagina="Crear publicación",
            publicacion={},
            categorias=CATEGORIAS
        )

    titulo = request.form.get("titulo", "").strip()
    contenido = request.form.get("contenido", "").strip()
    categoria = request.form.get("categoria", "General")
    imagen_guardada = None
    archivos_guardados = []

    try:
        validar_publicacion(titulo, contenido, categoria)
        archivos_subidos = [archivo for archivo in request.files.getlist("archivos") if archivo and archivo.filename]
        imagen_guardada = guardar_imagen(request.files.get("imagen"))
        for archivo in archivos_subidos:
            archivos_guardados.append(guardar_archivo_publicacion(archivo))

        conexion = conectar_bd()
        try:
            cursor = conexion.execute(
                """INSERT INTO publicaciones (usuario_id, titulo, contenido, categoria, imagen)
                   VALUES (?, ?, ?, ?, ?)""",
                (session["usuario_id"], titulo, contenido, categoria, imagen_guardada)
            )
            publicacion_id = cursor.lastrowid
            for archivo_guardado in archivos_guardados:
                conexion.execute(
                    """INSERT INTO archivos_publicacion (publicacion_id, nombre_original, ruta)
                       VALUES (?, ?, ?)""",
                    (publicacion_id, archivo_guardado["nombre_original"], archivo_guardado["ruta"])
                )
            conexion.commit()
        finally:
            conexion.close()

        flash("Publicación creada.", "success")
        return redirect(url_for("detalle_publicacion", publicacion_id=publicacion_id))

    except ValueError as error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        for archivo_guardado in archivos_guardados:
            borrar_archivo_publicacion(archivo_guardado["ruta"])
        flash(str(error), "error")
    except sqlite3.Error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        for archivo_guardado in archivos_guardados:
            borrar_archivo_publicacion(archivo_guardado["ruta"])
        flash("No se ha podido guardar la publicación.", "error")

    return render_template(
        "publicacion_formulario.html",
        titulo_pagina="Crear publicación",
        publicacion={"titulo": titulo, "contenido": contenido, "categoria": categoria},
        categorias=CATEGORIAS
    ), 400


@app.route("/publicaciones/<int:publicacion_id>")
def detalle_publicacion(publicacion_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    conexion = conectar_bd()
    try:
        publicacion = conexion.execute(
            """SELECT publicaciones.*, usuarios.nombre_usuario AS autor,
                      usuarios.foto_perfil AS autor_foto,
                      (SELECT COUNT(*) FROM likes_publicaciones
                       WHERE likes_publicaciones.publicacion_id = publicaciones.id) AS numero_likes,
                      (SELECT COUNT(*) FROM likes_publicaciones
                       WHERE likes_publicaciones.publicacion_id = publicaciones.id
                         AND likes_publicaciones.usuario_id = ?) AS usuario_dio_like
               FROM publicaciones
               JOIN usuarios ON publicaciones.usuario_id = usuarios.id
               WHERE publicaciones.id = ?""",
            (session["usuario_id"], publicacion_id)
        ).fetchone()

        if publicacion is None:
            abort(404)

        comentarios = conexion.execute(
            """SELECT comentarios.*, usuarios.nombre_usuario AS autor,
                      usuarios.foto_perfil AS autor_foto
               FROM comentarios
               JOIN usuarios ON comentarios.usuario_id = usuarios.id
               WHERE comentarios.publicacion_id = ?
               ORDER BY comentarios.fecha_creacion ASC""",
            (publicacion_id,)
        ).fetchall()

        archivos = conexion.execute(
            "SELECT * FROM archivos_publicacion WHERE publicacion_id = ? ORDER BY id",
            (publicacion_id,)
        ).fetchall()
    except sqlite3.Error:
        flash("No se ha podido cargar la publicación.", "error")
        return redirect(url_for("inicio"))
    finally:
        conexion.close()

    return render_template(
        "publicacion_detalle.html",
        publicacion=publicacion,
        comentarios=comentarios,
        archivos=archivos
    )


@app.route("/publicaciones/archivo/<int:archivo_id>")
def descargar_archivo_publicacion(archivo_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para descargar archivos.", "error")
        return redirect(url_for("login"))

    conexion = conectar_bd()
    try:
        archivo = conexion.execute(
            "SELECT ruta, nombre_original FROM archivos_publicacion WHERE id = ?",
            (archivo_id,)
        ).fetchone()
    finally:
        conexion.close()

    if archivo is None:
        abort(404)

    nombre_guardado = os.path.basename(archivo["ruta"])
    return send_from_directory(
        CARPETA_ARCHIVOS,
        nombre_guardado,
        as_attachment=True,
        download_name=archivo["nombre_original"]
    )


@app.route("/publicaciones/<int:publicacion_id>/like", methods=["POST"])
def cambiar_like(publicacion_id):
    """Añade o quita el like del usuario conectado a una publicación."""
    if "usuario_id" not in session:
        flash("Inicia sesión para dar me gusta.", "error")
        return redirect(url_for("login"))

    conexion = conectar_bd()
    try:
        publicacion = conexion.execute(
            "SELECT id, usuario_id FROM publicaciones WHERE id = ?", (publicacion_id,)
        ).fetchone()

        if publicacion is None:
            abort(404)

        # El autor no puede dar ni quitar me gusta en su propia publicación.
        if publicacion["usuario_id"] == session["usuario_id"]:
            flash("No puedes dar me gusta a tu propia publicación.", "error")
        else:
            like_existente = conexion.execute(
                """SELECT publicacion_id FROM likes_publicaciones
                   WHERE publicacion_id = ? AND usuario_id = ?""",
                (publicacion_id, session["usuario_id"])
            ).fetchone()

            if like_existente:
                conexion.execute(
                    "DELETE FROM likes_publicaciones WHERE publicacion_id = ? AND usuario_id = ?",
                    (publicacion_id, session["usuario_id"])
                )
                flash("Has quitado tu me gusta.", "success")
            else:
                conexion.execute(
                    "INSERT INTO likes_publicaciones (publicacion_id, usuario_id) VALUES (?, ?)",
                    (publicacion_id, session["usuario_id"])
                )
                flash("Te gusta esta publicación.", "success")

            conexion.commit()
    except sqlite3.Error:
        conexion.rollback()
        flash("No se ha podido guardar tu me gusta.", "error")
    finally:
        conexion.close()

    destino = request.form.get("volver_a", "detalle")
    if destino == "inicio":
        return redirect(url_for("inicio"))
    return redirect(url_for("detalle_publicacion", publicacion_id=publicacion_id))


@app.route("/publicaciones/<int:publicacion_id>/comentar", methods=["POST"])
def anadir_comentario(publicacion_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    contenido = request.form.get("contenido", "").strip()

    if len(contenido) < 2 or len(contenido) > 1000:
        flash("El comentario debe tener entre 2 y 1000 caracteres.", "error")
        return redirect(url_for("detalle_publicacion", publicacion_id=publicacion_id))

    conexion = conectar_bd()
    try:
        existe = conexion.execute(
            "SELECT id FROM publicaciones WHERE id = ?", (publicacion_id,)
        ).fetchone()
        if existe is None:
            abort(404)

        conexion.execute(
            """INSERT INTO comentarios (publicacion_id, usuario_id, contenido)
               VALUES (?, ?, ?)""",
            (publicacion_id, session["usuario_id"], contenido)
        )
        conexion.commit()
        flash("Comentario añadido.", "success")
    except sqlite3.Error:
        flash("No se ha podido guardar el comentario.", "error")
    finally:
        conexion.close()

    return redirect(url_for("detalle_publicacion", publicacion_id=publicacion_id))


@app.route("/publicaciones/<int:publicacion_id>/editar", methods=["GET", "POST"])
def editar_publicacion(publicacion_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    conexion = conectar_bd()
    try:
        publicacion = conexion.execute(
            "SELECT * FROM publicaciones WHERE id = ? AND usuario_id = ?",
            (publicacion_id, session["usuario_id"])
        ).fetchone()
        archivos_existentes = conexion.execute(
            "SELECT * FROM archivos_publicacion WHERE publicacion_id = ? ORDER BY id",
            (publicacion_id,)
        ).fetchall()
    finally:
        conexion.close()

    if publicacion is None:
        abort(404)

    if request.method == "GET":
        return render_template(
            "publicacion_formulario.html",
            titulo_pagina="Editar publicación",
            publicacion=dict(publicacion),
            categorias=CATEGORIAS,
            archivos=archivos_existentes
        )

    titulo = request.form.get("titulo", "").strip()
    contenido = request.form.get("contenido", "").strip()
    categoria = request.form.get("categoria", "General")
    imagen_actual = publicacion["imagen"]
    imagen_nueva = None
    imagen_guardada = None
    archivos_guardados = []
    archivos_a_quitar = []
    quitar_imagen = request.form.get("quitar_imagen") == "si"

    try:
        validar_publicacion(titulo, contenido, categoria)

        archivos_actuales = list(archivos_existentes)
        ids_quitar = set()
        for valor in request.form.getlist("quitar_archivos"):
            try:
                ids_quitar.add(int(valor))
            except ValueError:
                continue
        archivos_a_quitar = [a for a in archivos_actuales if a["id"] in ids_quitar]
        archivos_subidos = [a for a in request.files.getlist("archivos") if a and a.filename]
        archivo = request.files.get("imagen")
        if archivo and archivo.filename:
            imagen_guardada = guardar_imagen(archivo)
            imagen_nueva = imagen_guardada
        elif quitar_imagen:
            imagen_nueva = None
        else:
            imagen_nueva = imagen_actual

        for archivo_subido in archivos_subidos:
            archivos_guardados.append(guardar_archivo_publicacion(archivo_subido))

        conexion = conectar_bd()
        try:
            conexion.execute(
                """UPDATE publicaciones
                   SET titulo = ?, contenido = ?, categoria = ?, imagen = ?,
                       fecha_modificacion = CURRENT_TIMESTAMP
                   WHERE id = ? AND usuario_id = ?""",
                (titulo, contenido, categoria, imagen_nueva, publicacion_id, session["usuario_id"])
            )
            for archivo_quitado in archivos_a_quitar:
                conexion.execute("DELETE FROM archivos_publicacion WHERE id = ? AND publicacion_id = ?",
                                 (archivo_quitado["id"], publicacion_id))
            for archivo_guardado in archivos_guardados:
                conexion.execute(
                    """INSERT INTO archivos_publicacion (publicacion_id, nombre_original, ruta)
                       VALUES (?, ?, ?)""",
                    (publicacion_id, archivo_guardado["nombre_original"], archivo_guardado["ruta"])
                )
            conexion.commit()
        finally:
            conexion.close()

        for archivo_quitado in archivos_a_quitar:
            borrar_archivo_publicacion(archivo_quitado["ruta"])
        if imagen_actual and imagen_actual != imagen_nueva:
            borrar_imagen(imagen_actual)

        flash("Publicación actualizada.", "success")
        return redirect(url_for("detalle_publicacion", publicacion_id=publicacion_id))
    except ValueError as error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        for archivo_guardado in archivos_guardados:
            borrar_archivo_publicacion(archivo_guardado["ruta"])
        flash(str(error), "error")
    except sqlite3.Error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        for archivo_guardado in archivos_guardados:
            borrar_archivo_publicacion(archivo_guardado["ruta"])
        flash("No se ha podido actualizar la publicación.", "error")

    return render_template(
        "publicacion_formulario.html",
        titulo_pagina="Editar publicación",
        publicacion={"titulo": titulo, "contenido": contenido, "categoria": categoria, "imagen": imagen_actual},
        categorias=CATEGORIAS,
        archivos=archivos_existentes
    ), 400


@app.route("/publicaciones/<int:publicacion_id>/preparar-eliminar", methods=["POST"])
def preparar_eliminar_publicacion(publicacion_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    conexion = conectar_bd()
    try:
        publicacion = conexion.execute(
            "SELECT id, titulo FROM publicaciones WHERE id = ? AND usuario_id = ?",
            (publicacion_id, session["usuario_id"])
        ).fetchone()
    finally:
        conexion.close()

    if publicacion is None:
        abort(404)

    # Guardamos qué publicación se quiere borrar para el segundo paso.
    session["eliminacion_pendiente"] = {"tipo": "publicacion", "id": publicacion_id}
    return render_template(
        "confirmar_eliminacion.html",
        tipo="publicación",
        nombre=publicacion["titulo"],
        url_confirmar=url_for("eliminar_publicacion", publicacion_id=publicacion_id),
        url_cancelar=url_for("cancelar_eliminacion")
    )


@app.route("/publicaciones/<int:publicacion_id>/eliminar", methods=["POST"])
def eliminar_publicacion(publicacion_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    pendiente = session.get("eliminacion_pendiente", {})
    confirmacion = request.form.get("confirmacion", "").strip().upper()
    if pendiente != {"tipo": "publicacion", "id": publicacion_id} or confirmacion != "ELIMINAR":
        flash("No se ha confirmado el borrado. Vuelve a intentarlo.", "error")
        return redirect(url_for("detalle_publicacion", publicacion_id=publicacion_id))

    conexion = conectar_bd()
    try:
        publicacion = conexion.execute(
            "SELECT imagen FROM publicaciones WHERE id = ? AND usuario_id = ?",
            (publicacion_id, session["usuario_id"])
        ).fetchone()
        if publicacion is None:
            abort(404)

        archivos_publicacion = conexion.execute(
            "SELECT ruta FROM archivos_publicacion WHERE publicacion_id = ?",
            (publicacion_id,)
        ).fetchall()

        conexion.execute(
            "DELETE FROM publicaciones WHERE id = ? AND usuario_id = ?",
            (publicacion_id, session["usuario_id"])
        )
        conexion.commit()
        borrar_imagen(publicacion["imagen"])
        for archivo in archivos_publicacion:
            borrar_archivo_publicacion(archivo["ruta"])
        session.pop("eliminacion_pendiente", None)
        flash("Publicación eliminada.", "success")
    except sqlite3.Error:
        flash("No se ha podido eliminar la publicación.", "error")
    finally:
        conexion.close()

    return redirect(url_for("inicio"))


@app.route("/eliminacion/cancelar", methods=["POST"])
def cancelar_eliminacion():
    session.pop("eliminacion_pendiente", None)
    flash("No se ha eliminado nada.", "success")
    return redirect(url_for("inicio"))


# Perfil

@app.route("/perfil", methods=["GET", "POST"])
def perfil():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    conexion = conectar_bd()
    try:
        usuario = conexion.execute(
            "SELECT id, nombre_usuario, email, fecha_registro, contrasena, foto_perfil FROM usuarios WHERE id = ?",
            (session["usuario_id"],)
        ).fetchone()

        # Buscamos las publicaciones que ha creado este usuario.
        mis_hilos = conexion.execute(
            """SELECT publicaciones.*,
                      (SELECT COUNT(*) FROM comentarios
                       WHERE comentarios.publicacion_id = publicaciones.id) AS numero_comentarios,
                      (SELECT COUNT(*) FROM archivos_publicacion
                       WHERE archivos_publicacion.publicacion_id = publicaciones.id) AS numero_archivos,
                      (SELECT COUNT(*) FROM likes_publicaciones
                       WHERE likes_publicaciones.publicacion_id = publicaciones.id) AS numero_likes
               FROM publicaciones
               WHERE publicaciones.usuario_id = ?
               ORDER BY publicaciones.fecha_creacion DESC""",
            (session["usuario_id"],)
        ).fetchall()

        # Buscamos también los hilos a los que el usuario ha dado me gusta.
        mis_likes = conexion.execute(
            """SELECT publicaciones.*,
                      usuarios.nombre_usuario AS autor,
                      usuarios.foto_perfil AS autor_foto,
                      likes_publicaciones.fecha_like AS fecha_like,
                      (SELECT COUNT(*) FROM comentarios
                       WHERE comentarios.publicacion_id = publicaciones.id) AS numero_comentarios,
                      (SELECT COUNT(*) FROM archivos_publicacion
                       WHERE archivos_publicacion.publicacion_id = publicaciones.id) AS numero_archivos,
                      (SELECT COUNT(*) FROM likes_publicaciones
                       WHERE likes_publicaciones.publicacion_id = publicaciones.id) AS numero_likes
               FROM likes_publicaciones
               JOIN publicaciones ON publicaciones.id = likes_publicaciones.publicacion_id
               JOIN usuarios ON usuarios.id = publicaciones.usuario_id
               WHERE likes_publicaciones.usuario_id = ?
               ORDER BY likes_publicaciones.fecha_like DESC""",
            (session["usuario_id"],)
        ).fetchall()
    finally:
        conexion.close()

    if usuario is None:
        session.clear()
        flash("La cuenta ya no existe. Inicia sesión de nuevo.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        accion = request.form.get("accion", "contrasena")

        if accion == "cambiar_foto":
            foto_guardada = None
            try:
                archivo = request.files.get("foto_perfil")
                if archivo is None or not archivo.filename:
                    raise ValueError("Selecciona una imagen para tu perfil.")
                foto_guardada = guardar_imagen(archivo, "perfiles")

                conexion = conectar_bd()
                try:
                    conexion.execute(
                        "UPDATE usuarios SET foto_perfil = ? WHERE id = ?",
                        (foto_guardada, session["usuario_id"])
                    )
                    conexion.commit()
                finally:
                    conexion.close()

                borrar_imagen(usuario["foto_perfil"])
                session["foto_perfil"] = foto_guardada
                flash("Foto de perfil actualizada.", "success")
            except ValueError as error:
                if foto_guardada:
                    borrar_imagen(foto_guardada)
                flash(str(error), "error")
            except sqlite3.Error:
                if foto_guardada:
                    borrar_imagen(foto_guardada)
                flash("No se ha podido guardar la foto de perfil.", "error")
            return redirect(url_for("perfil"))

        if accion == "quitar_foto":
            try:
                conexion = conectar_bd()
                try:
                    conexion.execute(
                        "UPDATE usuarios SET foto_perfil = NULL WHERE id = ?",
                        (session["usuario_id"],)
                    )
                    conexion.commit()
                finally:
                    conexion.close()
                borrar_imagen(usuario["foto_perfil"])
                session.pop("foto_perfil", None)
                flash("Foto de perfil eliminada.", "success")
            except sqlite3.Error:
                flash("No se ha podido quitar la foto de perfil.", "error")
            return redirect(url_for("perfil"))

        actual = request.form.get("contrasena_actual", "")
        nueva = request.form.get("contrasena_nueva", "")
        repetir = request.form.get("repetir_contrasena", "")

        if not check_password_hash(usuario["contrasena"], actual):
            flash("La contraseña actual no es correcta.", "error")
        elif len(nueva) < 8:
            flash("La nueva contraseña debe tener al menos 8 caracteres.", "error")
        elif nueva != repetir:
            flash("Las nuevas contraseñas no coinciden.", "error")
        else:
            conexion = conectar_bd()
            try:
                conexion.execute(
                    "UPDATE usuarios SET contrasena = ? WHERE id = ?",
                    (generate_password_hash(nueva), session["usuario_id"])
                )
                conexion.commit()
                flash("Contraseña actualizada correctamente.", "success")
            except sqlite3.Error:
                flash("No se ha podido cambiar la contraseña.", "error")
            finally:
                conexion.close()
        return redirect(url_for("perfil"))

    return render_template(
        "perfil.html",
        usuario=usuario,
        mis_hilos=mis_hilos,
        mis_likes=mis_likes
    )


# Personajes

@app.route("/catalogo")
def catalogo():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    return render_template("catalogo.html", trigger=TRIGGER, dai_gurren=DAI_GURREN)


@app.route("/buscar")
def buscar():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    nombre = request.args.get("q", "").strip()
    lista = []

    for grupo in CATALOGOS:
        for personaje in CATALOGOS[grupo]:
            if nombre.lower() in personaje["nombre"].lower():
                lista.append(personaje)

    return render_template("buscar.html", resultados=lista, consulta=nombre)


@app.route("/personajes")
def lista_personajes():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    try:
        personajes = leer_personajes(session["usuario_id"])
    except sqlite3.Error:
        flash("No se ha podido cargar tu colección.", "error")
        personajes = []

    return render_template("personajes.html", personajes=personajes)


@app.route("/personajes/nuevo", methods=["GET", "POST"])
def nuevo_personaje():
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    if request.method == "GET":
        return mostrar_formulario_personaje()

    datos = datos_formulario_personaje()
    imagen_guardada = None

    try:
        nuevo = Personaje(
            datos["nombre"], datos["anime"],
            datos["descripcion"], datos["habilidades"]
        )
        imagen_guardada = guardar_imagen(request.files.get("imagen"))

        conexion = conectar_bd()
        try:
            total = conexion.execute(
                "SELECT COUNT(*) FROM personajes WHERE usuario_id = ?",
                (session["usuario_id"],)
            ).fetchone()[0]

            if total >= MAX_PERSONAJES:
                raise ValueError("Solo puedes guardar cinco personajes.")

            ficha = nuevo.to_dict()
            conexion.execute(
                """INSERT INTO personajes
                   (usuario_id, nombre, anime, descripcion, habilidades, imagen)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (session["usuario_id"], ficha["nombre"], ficha["anime"],
                 ficha["descripcion"], ficha["habilidades"], imagen_guardada)
            )
            conexion.commit()
        finally:
            conexion.close()

        flash("Personaje añadido.", "success")
        return redirect(url_for("lista_personajes"))

    except ValueError as error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        flash(str(error), "error")
    except sqlite3.IntegrityError:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        flash("Ese personaje ya está guardado en tu colección.", "error")
    except sqlite3.Error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        flash("No se ha podido guardar el personaje.", "error")

    return mostrar_formulario_personaje(datos), 400


@app.route("/catalogo/<grupo>/<slug>/anadir", methods=["POST"])
def anadir_catalogo(grupo, slug):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    if grupo not in CATALOGOS:
        abort(404)

    elegido = None
    for personaje in CATALOGOS[grupo]:
        if personaje["slug"] == slug:
            elegido = personaje
            break

    if elegido is None:
        abort(404)

    conexion = conectar_bd()
    try:
        total = conexion.execute(
            "SELECT COUNT(*) FROM personajes WHERE usuario_id = ?",
            (session["usuario_id"],)
        ).fetchone()[0]

        if total >= MAX_PERSONAJES:
            flash("Tu colección ya tiene cinco personajes.", "error")
        else:
            conexion.execute(
                """INSERT INTO personajes
                   (usuario_id, nombre, anime, descripcion, habilidades, imagen, es_catalogo)
                   VALUES (?, ?, ?, ?, ?, ?, 1)""",
                (session["usuario_id"], elegido["nombre"], elegido["anime"],
                 elegido["descripcion"], elegido["habilidades"], elegido["imagen"])
            )
            conexion.commit()
            flash("Personaje añadido a tu colección.", "success")
    except sqlite3.IntegrityError:
        flash("Ese personaje ya está guardado.", "error")
    except sqlite3.Error:
        flash("No se ha podido añadir el personaje.", "error")
    finally:
        conexion.close()

    return redirect(url_for("catalogo"))


@app.route("/personajes/<int:personaje_id>")
def detalle_personaje(personaje_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    personaje = buscar_personaje(session["usuario_id"], personaje_id)
    if personaje is None:
        abort(404)
    return render_template("detalle.html", personaje=personaje)


@app.route("/personajes/<int:personaje_id>/editar", methods=["GET", "POST"])
def editar_personaje(personaje_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    personaje = buscar_personaje(session["usuario_id"], personaje_id)
    if personaje is None:
        abort(404)

    if request.method == "GET":
        return mostrar_formulario_personaje(dict(personaje), "Editar personaje")

    datos = datos_formulario_personaje()
    imagen_actual = personaje["imagen"]
    imagen_nueva = imagen_actual
    imagen_guardada = None
    quitar_imagen = request.form.get("quitar_imagen") == "si"

    try:
        actualizado = Personaje(
            datos["nombre"], datos["anime"],
            datos["descripcion"], datos["habilidades"]
        )
        ficha = actualizado.to_dict()

        archivo = request.files.get("imagen")
        if archivo and archivo.filename:
            imagen_guardada = guardar_imagen(archivo)
            imagen_nueva = imagen_guardada
        elif quitar_imagen:
            imagen_nueva = None

        conexion = conectar_bd()
        try:
            conexion.execute(
                """UPDATE personajes
                   SET nombre = ?, anime = ?, descripcion = ?, habilidades = ?, imagen = ?
                   WHERE id = ? AND usuario_id = ?""",
                (ficha["nombre"], ficha["anime"], ficha["descripcion"],
                 ficha["habilidades"], imagen_nueva, personaje_id, session["usuario_id"])
            )
            conexion.commit()
        finally:
            conexion.close()

        if imagen_actual and imagen_actual != imagen_nueva:
            borrar_imagen(imagen_actual)

        flash("Personaje cambiado.", "success")
        return redirect(url_for("detalle_personaje", personaje_id=personaje_id))

    except ValueError as error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        flash(str(error), "error")
    except sqlite3.IntegrityError:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        flash("Ya tienes ese personaje guardado.", "error")
    except sqlite3.Error:
        if imagen_guardada:
            borrar_imagen(imagen_guardada)
        flash("No se ha podido actualizar el personaje.", "error")

    datos["imagen"] = imagen_actual
    datos["id"] = personaje_id
    datos["es_catalogo"] = personaje["es_catalogo"]
    return mostrar_formulario_personaje(datos, "Editar personaje"), 400


@app.route("/personajes/<int:personaje_id>/preparar-eliminar", methods=["POST"])
def preparar_eliminar_personaje(personaje_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    personaje = buscar_personaje(session["usuario_id"], personaje_id)
    if personaje is None:
        abort(404)

    # Los personajes del catálogo solo se quitan de la colección personal.
    # Los personajes creados por el usuario pasan por una doble confirmación.
    if personaje["es_catalogo"]:
        conexion = conectar_bd()
        try:
            conexion.execute(
                "DELETE FROM personajes WHERE id = ? AND usuario_id = ?",
                (personaje_id, session["usuario_id"])
            )
            conexion.commit()
            borrar_imagen(personaje["imagen"])
            session.pop("eliminacion_pendiente", None)
            flash(
                "Personaje quitado de tu colección. Sigue disponible en el catálogo.",
                "success"
            )
        except sqlite3.Error:
            flash("No se ha podido quitar el personaje de tu colección.", "error")
        finally:
            conexion.close()
        return redirect(url_for("lista_personajes"))

    session["eliminacion_pendiente"] = {"tipo": "personaje", "id": personaje_id}
    return render_template(
        "confirmar_eliminacion.html",
        tipo="personaje",
        nombre=personaje["nombre"],
        url_confirmar=url_for("eliminar_personaje", personaje_id=personaje_id),
        url_cancelar=url_for("cancelar_eliminacion")
    )


@app.route("/personajes/<int:personaje_id>/eliminar", methods=["POST"])
def eliminar_personaje(personaje_id):
    if "usuario_id" not in session:
        flash("Inicia sesión para entrar en esta página.", "error")
        return redirect(url_for("login"))

    pendiente = session.get("eliminacion_pendiente", {})
    confirmacion = request.form.get("confirmacion", "").strip().upper()
    if pendiente != {"tipo": "personaje", "id": personaje_id} or confirmacion != "ELIMINAR":
        flash("No se ha confirmado el borrado. Vuelve a intentarlo.", "error")
        return redirect(url_for("detalle_personaje", personaje_id=personaje_id))

    conexion = conectar_bd()
    try:
        personaje = conexion.execute(
            "SELECT imagen, es_catalogo FROM personajes WHERE id = ? AND usuario_id = ?",
            (personaje_id, session["usuario_id"])
        ).fetchone()
        if personaje is None:
            abort(404)

        conexion.execute(
            "DELETE FROM personajes WHERE id = ? AND usuario_id = ?",
            (personaje_id, session["usuario_id"])
        )
        conexion.commit()
        # borrar_imagen solo elimina archivos de uploads; nunca borra imágenes
        # incluidas en los recursos estáticos del catálogo.
        borrar_imagen(personaje["imagen"])
        session.pop("eliminacion_pendiente", None)
        flash("Personaje eliminado definitivamente.", "success")
    except sqlite3.Error:
        flash("No se ha podido eliminar el personaje.", "error")
    finally:
        conexion.close()

    return redirect(url_for("lista_personajes"))


# Errores

@app.errorhandler(413)
def archivo_demasiado_grande(error):
    flash("El servidor no ha podido recibir todos los archivos. Prueba a enviarlos en varios mensajes.", "error")
    return redirect(request.referrer or url_for("inicio"))


@app.errorhandler(404)
def pagina_no_encontrada(error):
    return render_template("404.html"), 404


@app.errorhandler(sqlite3.Error)
def error_base_datos(error):
    # No mostramos el error interno de la base de datos al usuario.
    app.logger.exception("Se ha producido un error en la base de datos")
    return render_template(
        "500.html",
        mensaje="Ha ocurrido un problema al consultar o guardar los datos. Inténtalo de nuevo."
    ), 500


@app.errorhandler(500)
def error_servidor(error):
    return render_template(
        "500.html",
        mensaje="Ha ocurrido un error inesperado. Vuelve a intentarlo."
    ), 500

if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
        host="0.0.0.0",
        port=5000,
    )
