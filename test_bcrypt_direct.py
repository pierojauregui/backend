import bcrypt

# Hash de Cesar desde la base de datos
cesar_hash = "$2b$12$DiQEm.JslUC0KqTGcykSt.FQgQiJd5o8zut10I3aSE4Sr99H9e0Z6"
password = "123456"

print(f"Hash de Cesar: {cesar_hash}")
print(f"Contraseña a verificar: {password}")

# Convertir a bytes
password_bytes = password.encode('utf-8')
hash_bytes = cesar_hash.encode('utf-8')

print(f"Password bytes: {password_bytes}")
print(f"Hash bytes: {hash_bytes}")

# Verificar con bcrypt directamente
try:
    is_valid = bcrypt.checkpw(password_bytes, hash_bytes)
    print(f"Verificación con bcrypt directo: {is_valid}")
except Exception as e:
    print(f"Error con bcrypt: {e}")

# Probar también con passlib pero con manejo de errores
try:
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    is_valid_passlib = pwd_context.verify(password, cesar_hash)
    print(f"Verificación con passlib: {is_valid_passlib}")
except Exception as e:
    print(f"Error con passlib: {e}")