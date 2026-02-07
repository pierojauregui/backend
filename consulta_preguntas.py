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
    
    # Obtener el examen_id de la calificación
    cursor.execute("SELECT id_examen FROM calificaciones_examen WHERE id = 1")
    examen_result = cursor.fetchone()
    
    if examen_result:
        examen_id = examen_result[0]
        print(f"Examen ID: {examen_id}")
        print("-" * 80)
        
        # Obtener las preguntas del examen
        cursor.execute("""
            SELECT id, tipo_pregunta, pregunta, opciones, respuesta_correcta, puntos
            FROM preguntas_examen 
            WHERE id_examen = %s
            ORDER BY orden
        """, (examen_id,))
        
        preguntas = cursor.fetchall()
        
        if preguntas:
            print("PREGUNTAS DEL EXAMEN:")
            print("-" * 80)
            for pregunta in preguntas:
                print(f"ID: {pregunta[0]}")
                print(f"Tipo: {pregunta[1]}")
                print(f"Pregunta: {pregunta[2]}")
                print(f"Opciones: {pregunta[3]}")
                print(f"Respuesta correcta: {pregunta[4]}")
                print(f"Puntos: {pregunta[5]}")
                print("-" * 40)
            
            # Obtener las respuestas del alumno
            cursor.execute("""
                SELECT id_pregunta, respuesta, puntos_obtenidos, es_correcta
                FROM respuestas_examen 
                WHERE id_examen = %s AND id_alumno = 8
                ORDER BY id_pregunta
            """, (examen_id,))
            
            respuestas = cursor.fetchall()
            
            if respuestas:
                print("\nRESPUESTAS DEL ALUMNO:")
                print("-" * 80)
                for respuesta in respuestas:
                    print(f"Pregunta ID: {respuesta[0]}")
                    print(f"Respuesta: {respuesta[1]}")
                    print(f"Puntos obtenidos: {respuesta[2]}")
                    print(f"Es correcta: {respuesta[3]}")
                    print("-" * 40)
            else:
                print("\nNo hay respuestas registradas para este alumno")
        else:
            print("No hay preguntas para este examen")
    else:
        print("No se encontró el examen")
    
except mysql.connector.Error as error:
    print(f"Error al conectar con MySQL: {error}")
    
finally:
    if connection.is_connected():
        cursor.close()
        connection.close()