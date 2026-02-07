import mysql.connector
from app.config.database import get_db_connection
import bcrypt

def verificar_credenciales():
    """Verifica las credenciales de los usuarios en la base de datos"""
    print("Verificando credenciales de usuarios...")
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        
        # Obtener todos los usuarios
        cursor.execute("SELECT id, nombres, apellidos, correo_electronico, contraseña FROM usuarios")
        usuarios = cursor.fetchall()
        
        print(f"\n📋 Usuarios encontrados: {len(usuarios)}")
        for usuario in usuarios:
            print(f"  - ID: {usuario['id']}, Nombre: {usuario['nombres']} {usuario['apellidos']}")
            print(f"    Email: {usuario['correo_electronico']}")
            print(f"    Hash: {usuario['contraseña'][:50]}...")
            
            # Probar contraseñas comunes
            contraseñas_comunes = ["123456", "password", "admin123", "12345678"]
            
            for contraseña in contraseñas_comunes:
                try:
                    if bcrypt.checkpw(contraseña.encode('utf-8'), usuario['contraseña'].encode('utf-8')):
                        print(f"    ✅ Contraseña encontrada: '{contraseña}'")
                        break
                except Exception as e:
                    continue
            else:
                print(f"No se encontró contraseña común")
            print()
        
        cursor.close()
        connection.close()
        
    except Exception as e:
        print(f"Error al verificar credenciales: {e}")

if __name__ == "__main__":
    verificar_credenciales()