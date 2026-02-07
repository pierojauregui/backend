"""
Script para verificar las credenciales del profesor en la base de datos
"""
import mysql.connector
from mysql.connector import Error
import bcrypt

def conectar_db():
    """Conecta a la base de datos"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='plataforma_cursos',
            user='root',
            password=''
        )
        return connection
    except Error as e:
        print(f"Error al conectar a la base de datos: {e}")
        return None

def verificar_profesor():
    """Verifica las credenciales del profesor"""
    connection = conectar_db()
    if not connection:
        return
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        # Obtener información del profesor con ID 6
        query = """
        SELECT u.*, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.id = 6
        """
        
        cursor.execute(query)
        profesor = cursor.fetchone()
        
        if profesor:
            print("👤 Información del profesor:")
            print(f"  - ID: {profesor['id']}")
            print(f"  - Nombre: {profesor['nombres']} {profesor['apellidos']}")
            print(f"  - Email: {profesor['correo_electronico']}")
            print(f"  - Rol: {profesor['rol_nombre']}")
            print(f"  - Contraseña hash: {profesor['contraseña'][:50]}...")
            
            # Verificar si la contraseña "123456" coincide
            password_to_check = "123456"
            stored_hash = profesor['contraseña']
            
            # Verificar con bcrypt
            if stored_hash.startswith('$2b$'):
                is_valid = bcrypt.checkpw(password_to_check.encode('utf-8'), stored_hash.encode('utf-8'))
                print(f"\n🔐 Verificación de contraseña '123456': {'✅ Válida' if is_valid else '❌ Inválida'}")
            else:
                print(f"\n🔐 Hash no parece ser bcrypt: {stored_hash[:20]}...")
                # Verificar si es texto plano
                if stored_hash == password_to_check:
                    print("✅ Contraseña en texto plano coincide")
                else:
                    print("❌ Contraseña no coincide")
        else:
            print("❌ Profesor con ID 6 no encontrado")
            
        # Listar todos los profesores disponibles
        print("\n📋 Todos los profesores en la base de datos:")
        query_all = """
        SELECT u.id, u.nombres, u.apellidos, u.correo_electronico, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE r.nombre = 'Profesor' OR u.rol_usuario_id = 3
        ORDER BY u.id
        """
        
        cursor.execute(query_all)
        profesores = cursor.fetchall()
        
        for prof in profesores:
            print(f"  - ID {prof['id']}: {prof['nombres']} {prof['apellidos']} ({prof['correo_electronico']})")
            
    except Error as e:
        print(f"Error en la consulta: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    verificar_profesor()