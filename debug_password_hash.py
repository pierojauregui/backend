import sys
sys.path.append('.')
from app.config.database import execute_query

# Obtener información de todos los usuarios para ver los hashes
query = 'SELECT id, correo_electronico, contraseña FROM usuarios'
result = execute_query(query, ())

if result:
    for user in result:
        hash_value = user['contraseña']
        print(f"Usuario: {user['correo_electronico']}")
        print(f"ID: {user['id']}")
        print(f"Hash: {hash_value}")
        print(f"Longitud del hash: {len(hash_value)} bytes")
        print(f"Tipo de hash: {type(hash_value)}")
        print("---")
else:
    print('No se encontraron usuarios')