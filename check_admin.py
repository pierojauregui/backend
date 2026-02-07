from app.config.database import execute_query
from app.routes.auth import verify_password

# Obtener datos del admin
result = execute_query("SELECT correo_electronico, contraseña FROM usuarios WHERE correo_electronico = %s", ("admin@plataforma.com",))
print("Admin data:", result)

if result:
    admin = result[0]
    print(f"Email: {admin['correo_electronico']}")
    print(f"Password hash: {admin['contraseña'][:50]}...")
    
    # Probar diferentes contraseñas
    passwords_to_test = ["admin123", "123456", "admin", "password"]
    
    for pwd in passwords_to_test:
        is_valid = verify_password(pwd, admin['contraseña'])
        print(f"Password '{pwd}': {'✓' if is_valid else '✗'}")