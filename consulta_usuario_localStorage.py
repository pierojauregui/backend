import mysql.connector
from dotenv import load_dotenv
import os

# Cargar variables de entorno
load_dotenv()

try:
    # Conectar a la base de datos
    connection = mysql.connector.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        user=os.getenv('DB_USER', 'root'),
        password=os.getenv('DB_PASSWORD', ''),
        database=os.getenv('DB_NAME', 'plataforma_cursos')
    )
    
    cursor = connection.cursor()
    
    print("🔍 Verificando estructura de usuarios y roles...")
    
    # Verificar usuarios con rol de profesor
    cursor.execute("""
        SELECT u.id, u.nombres, u.apellidos, u.correo_electronico, 
               u.rol_usuario_id, r.nombre as rol_nombre
        FROM usuarios u
        LEFT JOIN rol_usuario r ON u.rol_usuario_id = r.id
        WHERE r.nombre = 'Profesor' OR u.rol_usuario_id = 3
        ORDER BY u.id
    """)
    
    profesores = cursor.fetchall()
    
    print("\n📋 Profesores en la base de datos:")
    print("-" * 80)
    for profesor in profesores:
        print(f"ID: {profesor[0]} | Nombre: {profesor[1]} {profesor[2]} | Email: {profesor[3]} | Rol ID: {profesor[4]} | Rol: {profesor[5]}")
    
    print(f"\n📊 Total de profesores: {len(profesores)}")
    
    # Verificar la estructura de la tabla usuarios para entender qué campo usar
    cursor.execute("DESCRIBE usuarios")
    campos_usuario = cursor.fetchall()
    
    print("\n🏗️ Estructura de la tabla usuarios:")
    print("-" * 50)
    for campo in campos_usuario:
        print(f"Campo: {campo[0]} | Tipo: {campo[1]} | Null: {campo[2]} | Key: {campo[3]}")
    
    # Verificar si existe el campo usuario_id o si debemos usar id
    print("\n🔑 Campos de identificación disponibles:")
    campos_id = [campo[0] for campo in campos_usuario if 'id' in campo[0].lower()]
    print(f"Campos con 'id': {campos_id}")
    
    # Verificar asignaciones de profesores
    cursor.execute("""
        SELECT apc.id_profesor, COUNT(*) as total_cursos,
               u.nombres, u.apellidos
        FROM asignaciones_profesor_curso apc
        INNER JOIN usuarios u ON apc.id_profesor = u.id
        WHERE apc.estado = 'activo'
        GROUP BY apc.id_profesor, u.nombres, u.apellidos
        ORDER BY apc.id_profesor
    """)
    
    asignaciones = cursor.fetchall()
    
    print("\n📚 Profesores con cursos asignados:")
    print("-" * 60)
    for asignacion in asignaciones:
        print(f"Profesor ID: {asignacion[0]} | Cursos: {asignacion[1]} | Nombre: {asignacion[2]} {asignacion[3]}")
    
    print(f"\n📊 Total de profesores con asignaciones: {len(asignaciones)}")
    
except mysql.connector.Error as error:
    print(f"Error al conectar con MySQL: {error}")
    
finally:
    if connection.is_connected():
        cursor.close()
        connection.close()