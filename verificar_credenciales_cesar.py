"""
Script para verificar las credenciales del usuario cesar@gmail.com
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
        print(f"❌ Error al conectar a la base de datos: {e}")
        return None

def verificar_usuario():
    """Verifica si el usuario cesar@gmail.com existe y sus credenciales"""
    connection = conectar_db()
    if not connection:
        return
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        # Buscar el usuario
        query = """
        SELECT u.*, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE u.correo_electronico = %s
        """
        
        cursor.execute(query, ('cesar@gmail.com',))
        usuario = cursor.fetchone()
        
        if usuario:
            print("✅ Usuario encontrado:")
            print(f"   ID: {usuario['id']}")
            print(f"   Nombre: {usuario['nombres']} {usuario['apellidos']}")
            print(f"   Email: {usuario['correo_electronico']}")
            print(f"   Rol: {usuario['rol_nombre']} (ID: {usuario['rol_usuario_id']})")
            print(f"   Contraseña hash: {usuario['contraseña'][:50]}...")
            
            # Verificar si la contraseña "123456" coincide
            password_to_check = "123456"
            stored_hash = usuario['contraseña']
            
            try:
                # Verificar si es un hash de bcrypt
                if stored_hash.startswith('$2b$') or stored_hash.startswith('$2a$'):
                    is_valid = bcrypt.checkpw(password_to_check.encode('utf-8'), stored_hash.encode('utf-8'))
                    print(f"   Verificación de contraseña '123456': {'✅ VÁLIDA' if is_valid else '❌ INVÁLIDA'}")
                else:
                    print(f"   ⚠️  La contraseña no parece estar hasheada con bcrypt")
                    print(f"   Contraseña almacenada: {stored_hash}")
                    if stored_hash == password_to_check:
                        print("   ✅ Contraseña coincide (texto plano)")
                    else:
                        print("   ❌ Contraseña no coincide")
                        
            except Exception as e:
                print(f"   ❌ Error al verificar contraseña: {e}")
                
        else:
            print("❌ Usuario cesar@gmail.com NO encontrado en la base de datos")
            
            # Mostrar todos los usuarios para debug
            print("\n📋 Usuarios existentes en la base de datos:")
            cursor.execute("SELECT id, nombres, apellidos, correo_electronico FROM usuarios LIMIT 10")
            usuarios = cursor.fetchall()
            
            if usuarios:
                for u in usuarios:
                    print(f"   ID: {u['id']} - {u['nombres']} {u['apellidos']} - {u['correo_electronico']}")
            else:
                print("   No hay usuarios en la base de datos")
                
    except Error as e:
        print(f"❌ Error en la consulta: {e}")
        
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("\n🔌 Conexión cerrada")

if __name__ == "__main__":
    print("🔍 Verificando credenciales del usuario cesar@gmail.com...")
    print("=" * 60)
    verificar_usuario()