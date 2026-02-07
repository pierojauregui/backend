from app.config.database import execute_query
import bcrypt

def create_test_data():
    """Crear datos de prueba para la aplicación"""
    
    try:
        # 1. Insertar roles si no existen
        print("Insertando roles...")
        roles = [
            (1, 'SuperAdmin'),
            (2, 'Admin'),
            (3, 'Profesor'),
            (4, 'Alumno')
        ]
        
        for rol_id, nombre in roles:
            # Verificar si el rol ya existe
            check_rol = execute_query("SELECT id FROM rol_usuario WHERE id = %s", (rol_id,))
            if not check_rol:
                execute_query("INSERT INTO rol_usuario (id, nombre) VALUES (%s, %s)", (rol_id, nombre))
                print(f"Rol {nombre} insertado")
            else:
                print(f"Rol {nombre} ya existe")
        
        # 2. Crear contraseña hasheada para usuarios de prueba
        password = "123456"
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
        
        # 3. Insertar alumnos de prueba
        print("Insertando alumnos de prueba...")
        alumnos = [
            ("Juan", "Pérez", "12345678", "987654321", "juan.perez@email.com", hashed_password, 4),
            ("María", "García", "87654321", "123456789", "maria.garcia@email.com", hashed_password, 4),
            ("Carlos", "López", "11223344", "555666777", "carlos.lopez@email.com", hashed_password, 4),
            ("Ana", "Martínez", "44332211", "888999000", "ana.martinez@email.com", hashed_password, 4),
            ("Luis", "Rodríguez", "55667788", "111222333", "luis.rodriguez@email.com", hashed_password, 4)
        ]
        
        for nombres, apellidos, dni, celular, correo, contraseña, rol_id in alumnos:
            # Verificar si el alumno ya existe
            check_alumno = execute_query("SELECT id FROM usuarios WHERE correo_electronico = %s", (correo,))
            if not check_alumno:
                execute_query("""
                    INSERT INTO usuarios (nombres, apellidos, dni, celular, correo_electronico, contraseña, rol_usuario_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (nombres, apellidos, dni, celular, correo, contraseña, rol_id))
                print(f"Alumno {nombres} {apellidos} insertado")
            else:
                print(f"Alumno {correo} ya existe")
        
        # 4. Insertar profesores de prueba
        print("Insertando profesores de prueba...")
        profesores = [
            ("Roberto", "Silva", "99887766", "444555666", "roberto.silva@email.com", hashed_password, 3, "Matemáticas", "Licenciado"),
            ("Elena", "Torres", "66778899", "777888999", "elena.torres@email.com", hashed_password, 3, "Ciencias", "Magíster")
        ]
        
        for nombres, apellidos, dni, celular, correo, contraseña, rol_id, area, nivel in profesores:
            # Verificar si el profesor ya existe
            check_profesor = execute_query("SELECT id FROM usuarios WHERE correo_electronico = %s", (correo,))
            if not check_profesor:
                execute_query("""
                    INSERT INTO usuarios (nombres, apellidos, dni, celular, correo_electronico, contraseña, rol_usuario_id, area, nivel)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (nombres, apellidos, dni, celular, correo, contraseña, rol_id, area, nivel))
                print(f"Profesor {nombres} {apellidos} insertado")
            else:
                print(f"Profesor {correo} ya existe")
        
        # 5. Insertar categorías de cursos
        print("Insertando categorías...")
        categorias = [
            "Programación",
            "Matemáticas",
            "Ciencias",
            "Idiomas",
            "Arte"
        ]
        
        for categoria in categorias:
            check_categoria = execute_query("SELECT id FROM categorias WHERE descripcion = %s", (categoria,))
            if not check_categoria:
                execute_query("INSERT INTO categorias (descripcion) VALUES (%s)", (categoria,))
                print(f"Categoría {categoria} insertada")
            else:
                print(f"Categoría {categoria} ya existe")
        
        # 6. Insertar cursos de prueba
        print("Insertando cursos de prueba...")
        cursos = [
            ("Introducción a Python", "Curso básico de programación en Python", 100.00, 80.00, 1, "Conocimientos básicos de computación", 40, 8, True),
            ("Matemáticas Básicas", "Fundamentos de matemáticas", 80.00, 60.00, 2, "Educación secundaria", 30, 6, True),
            ("Inglés Intermedio", "Curso de inglés nivel intermedio", 120.00, 100.00, 4, "Inglés básico", 50, 10, True)
        ]
        
        for nombre, descripcion, precio_real, precio_oferta, categoria_id, requisitos, duracion_horas, numero_modulos, publicado in cursos:
            check_curso = execute_query("SELECT id FROM cursos WHERE nombre = %s", (nombre,))
            if not check_curso:
                execute_query("""
                    INSERT INTO cursos (nombre, descripcion, precio_real, precio_oferta, categoria_id, requisitos, duracion_horas, numero_modulos, publicado)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (nombre, descripcion, precio_real, precio_oferta, categoria_id, requisitos, duracion_horas, numero_modulos, publicado))
                print(f"Curso {nombre} insertado")
            else:
                print(f"Curso {nombre} ya existe")
        
        print("\n¡Datos de prueba insertados exitosamente!")
        print("Credenciales para alumnos y profesores: contraseña = '123456'")
        
    except Exception as e:
        print(f"Error al insertar datos de prueba: {e}")

if __name__ == "__main__":
    create_test_data()