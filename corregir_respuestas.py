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
    
    print("🔧 Corrigiendo respuestas correctas...")
    
    # Corregir pregunta 6: "5+5" - la respuesta correcta debería ser índice 0 ("10")
    cursor.execute("""
        UPDATE preguntas_examen 
        SET respuesta_correcta = '0' 
        WHERE id = 6 AND pregunta LIKE '%5 + 5%'
    """)
    
    # Corregir pregunta 7: "Independencia del Perú" - la respuesta correcta debería ser índice 0 ("1821")
    cursor.execute("""
        UPDATE preguntas_examen 
        SET respuesta_correcta = '0' 
        WHERE id = 7 AND pregunta LIKE '%INDEPENDENCIA DEL PERU%'
    """)
    
    # Confirmar cambios
    connection.commit()
    
    print("✅ Respuestas correctas actualizadas")
    
    # Verificar los cambios
    cursor.execute("""
        SELECT id, pregunta, opciones, respuesta_correcta 
        FROM preguntas_examen 
        WHERE id IN (6, 7)
    """)
    
    preguntas = cursor.fetchall()
    
    print("\n📋 Preguntas actualizadas:")
    print("-" * 80)
    for pregunta in preguntas:
        print(f"ID: {pregunta[0]}")
        print(f"Pregunta: {pregunta[1]}")
        print(f"Opciones: {pregunta[2]}")
        print(f"Respuesta correcta (índice): {pregunta[3]}")
        print("-" * 40)
    
    # Ahora recalcular la calificación del alumno
    print("\n🔄 Recalculando calificación del alumno...")
    
    # Actualizar las respuestas como correctas
    cursor.execute("""
        UPDATE respuestas_examen 
        SET es_correcta = 1, puntos_obtenidos = 1.0
        WHERE id_examen = 2 AND id_alumno = 8 AND id_pregunta IN (6, 7)
    """)
    
    # Actualizar la calificación final
    cursor.execute("""
        UPDATE calificaciones_examen 
        SET 
            nota_obtenida = 20.0,
            puntos_obtenidos = 2.0,
            porcentaje = 100.0,
            aprobado = 1
        WHERE id = 1
    """)
    
    connection.commit()
    
    print("✅ Calificación del alumno actualizada")
    
    # Verificar la calificación actualizada
    cursor.execute("SELECT * FROM calificaciones_examen WHERE id = 1")
    calificacion = cursor.fetchone()
    
    print("\n📊 Calificación actualizada:")
    print(f"Nota obtenida: {calificacion[4]}/20")
    print(f"Puntos obtenidos: {calificacion[6]}/{calificacion[5]}")
    print(f"Porcentaje: {calificacion[7]}%")
    print(f"Aprobado: {'Sí' if calificacion[8] else 'No'}")
    
except mysql.connector.Error as error:
    print(f"Error al conectar con MySQL: {error}")
    
finally:
    if connection.is_connected():
        cursor.close()
        connection.close()