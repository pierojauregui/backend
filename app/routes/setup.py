from fastapi import APIRouter, HTTPException
from app.config.database import get_db_connection
import bcrypt

router = APIRouter()

@router.post("/setup/init-data")
async def init_sample_data():
    """Inicializar datos de prueba en la base de datos"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verificar si ya hay datos
        cursor.execute("SELECT COUNT(*) FROM rol_usuario")
        role_count = cursor.fetchone()[0]
        
        if role_count > 0:
            return {"message": "Los datos de prueba ya existen"}
        
        # Insertar roles
        roles_data = [
            (1, 'SuperAdmin'),
            (2, 'Admin'),
            (3, 'Profesor'),
            (4, 'Estudiante')
        ]
        
        cursor.executemany(
            "INSERT INTO rol_usuario (id, nombre) VALUES (%s, %s)",
            roles_data
        )
        
        # Insertar categorías
        categorias_data = [
            (1, 'Programación'),
            (2, 'Diseño'),
            (3, 'Marketing'),
            (4, 'Idiomas'),
            (5, 'Matemáticas')
        ]
        
        cursor.executemany(
            "INSERT INTO categorias (id, descripcion) VALUES (%s, %s)",
            categorias_data
        )
        
        # Hash de la contraseña "Admin123!"
        password_hash = bcrypt.hashpw("Admin123!".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Insertar usuarios
        usuarios_data = [
            ('Admin', 'Principal', '12345678', '987654321', 'Superior', 'Administración', 'admin@plataforma.com', password_hash, 1),
            ('María', 'García', '87654321', '987654322', 'Superior', 'Educación', 'maria@plataforma.com', password_hash, 2),
            ('Juan', 'Pérez', '11223344', '987654323', 'Superior', 'Tecnología', 'juan@plataforma.com', password_hash, 3),
            ('Ana', 'López', '44332211', '987654324', 'Universitario', 'Estudiante', 'ana@plataforma.com', password_hash, 4),
            ('Carlos', 'Rodríguez', '55667788', '987654325', 'Superior', 'Tecnología', 'carlos@plataforma.com', password_hash, 3)
        ]
        
        cursor.executemany(
            """INSERT INTO usuarios (nombres, apellidos, dni, celular, nivel, area, 
               correo_electronico, contraseña, rol_usuario_id) 
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            usuarios_data
        )
        
        # Insertar cursos
        cursos_data = [
            ('Introducción a Python', 'Aprende los fundamentos de Python desde cero', 299.99, 199.99, 'Curso completo de Python para principiantes', 1, 'Ninguno', 40, 1, '/uploads/python.jpg'),
            ('JavaScript Avanzado', 'Domina JavaScript y sus frameworks modernos', 399.99, 299.99, 'JavaScript ES6+, React, Node.js', 1, 'Conocimientos básicos de programación', 60, 1, '/uploads/javascript.jpg'),
            ('Diseño UX/UI', 'Aprende a diseñar interfaces de usuario atractivas', 349.99, 249.99, 'Principios de diseño, Figma, prototipado', 2, 'Ninguno', 35, 1, '/uploads/design.svg'),
            ('Marketing Digital', 'Estrategias de marketing en el mundo digital', 279.99, 199.99, 'SEO, SEM, redes sociales, email marketing', 3, 'Ninguno', 30, 1, '/uploads/marketing.jpg'),
            ('Inglés Conversacional', 'Mejora tu inglés hablado y escrito', 199.99, 149.99, 'Conversación, gramática, vocabulario', 4, 'Nivel básico de inglés', 50, 1, '/uploads/english.jpg')
        ]
        
        cursor.executemany(
            """INSERT INTO cursos (nombre, descripcion, precio_real, precio_oferta, contenido, 
               categoria_id, requisitos, duracion_horas, publicado, imagen_url) 
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            cursos_data
        )
        
        return {
            "message": "Datos de prueba insertados correctamente",
            "usuarios_creados": len(usuarios_data),
            "cursos_creados": len(cursos_data),
            "roles_creados": len(roles_data),
            "categorias_creadas": len(categorias_data)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al insertar datos: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@router.get("/setup/check-data")
async def check_data():
    """Verificar qué datos existen en la base de datos"""
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Contar registros en cada tabla
        tables = ['rol_usuario', 'usuarios', 'categorias', 'cursos']
        counts = {}
        
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            counts[table] = cursor.fetchone()[0]
        
        return {
            "message": "Estado de la base de datos",
            "counts": counts
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al verificar datos: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()