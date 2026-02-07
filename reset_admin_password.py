from app.config.database import execute_query
import bcrypt

# Nueva contraseña
new_password = "admin123"

# Hashear la nueva contraseña
salt = bcrypt.gensalt()
hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), salt)

print(f"Nueva contraseña hasheada: {hashed_password.decode('utf-8')}")

# Actualizar en la base de datos
update_query = """
UPDATE usuarios 
SET contraseña = %s 
WHERE correo_electronico = %s
"""

try:
    result = execute_query(update_query, (hashed_password.decode('utf-8'), "admin@plataforma.com"))
    print("Contraseña actualizada exitosamente")
    
    # Verificar que se actualizó
    check_query = "SELECT correo_electronico, contraseña FROM usuarios WHERE correo_electronico = %s"
    check_result = execute_query(check_query, ("admin@plataforma.com",))
    print(f"Nueva contraseña en BD: {check_result[0]['contraseña'][:50]}...")
    
    # Probar la nueva contraseña
    stored_hash = check_result[0]['contraseña'].encode('utf-8')
    is_valid = bcrypt.checkpw(new_password.encode('utf-8'), stored_hash)
    print(f"Verificación de contraseña: {'✓' if is_valid else '✗'}")
    
except Exception as e:
    print(f"Error: {e}")