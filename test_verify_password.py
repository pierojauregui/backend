import sys
sys.path.append('.')
from app.routes.auth import verify_password
from app.config.database import execute_query

# Obtener el hash de la contraseña de Cesar desde la base de datos
query = 'SELECT contraseña FROM usuarios WHERE correo_electronico = %s'
result = execute_query(query, ('cesar@gmail.com',))

if result:
    stored_hash = result[0]['contraseña']
    print(f'Hash almacenado: {stored_hash}')
    
    # Probar la verificación con la función del backend
    is_valid = verify_password('123456', stored_hash)
    print(f'Verificación con verify_password: {is_valid}')
else:
    print('Usuario no encontrado')