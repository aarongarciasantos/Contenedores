-- Base de datos de Wiki Anime.
-- Las claves ajenas relacionan publicaciones y comentarios con sus autores.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_usuario TEXT NOT NULL COLLATE NOCASE UNIQUE,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    contrasena TEXT NOT NULL,
    fecha_registro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    foto_perfil TEXT
);

CREATE TABLE IF NOT EXISTS publicaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    titulo TEXT NOT NULL,
    contenido TEXT NOT NULL,
    categoria TEXT NOT NULL DEFAULT 'General',
    fecha_creacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_modificacion TEXT,
    imagen TEXT,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS comentarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    publicacion_id INTEGER NOT NULL,
    usuario_id INTEGER NOT NULL,
    contenido TEXT NOT NULL,
    fecha_creacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (publicacion_id) REFERENCES publicaciones(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
);

-- La colección de personajes original también queda guardada por usuario.
CREATE TABLE IF NOT EXISTS personajes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    nombre TEXT NOT NULL COLLATE NOCASE,
    anime TEXT NOT NULL COLLATE NOCASE,
    descripcion TEXT NOT NULL,
    habilidades TEXT NOT NULL,
    imagen TEXT,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    UNIQUE (usuario_id, nombre, anime)
);

CREATE INDEX IF NOT EXISTS indice_publicaciones_fecha
ON publicaciones(fecha_creacion DESC);

CREATE INDEX IF NOT EXISTS indice_publicaciones_categoria
ON publicaciones(categoria);

CREATE INDEX IF NOT EXISTS indice_comentarios_publicacion
ON comentarios(publicacion_id, fecha_creacion);


-- Archivos que se adjuntan a las publicaciones del foro.
CREATE TABLE IF NOT EXISTS archivos_publicacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    publicacion_id INTEGER NOT NULL,
    nombre_original TEXT NOT NULL,
    ruta TEXT NOT NULL,
    fecha_subida TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (publicacion_id) REFERENCES publicaciones(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS indice_archivos_publicacion
ON archivos_publicacion(publicacion_id);

-- Likes de las publicaciones. Cada usuario puede dar un like por hilo.
CREATE TABLE IF NOT EXISTS likes_publicaciones (
    publicacion_id INTEGER NOT NULL,
    usuario_id INTEGER NOT NULL,
    fecha_like TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (publicacion_id, usuario_id),
    FOREIGN KEY (publicacion_id) REFERENCES publicaciones(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS indice_likes_usuario
ON likes_publicaciones(usuario_id);

