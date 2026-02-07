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
    
    # Ejecutar la consulta
    cursor.execute("SELECT * FROM calificaciones_examen")
    
    # Obtener los nombres de las columnas
    column_names = [desc[0] for desc in cursor.description]
    print("Columnas:", column_names)
    print("-" * 80)
    
    # Obtener y mostrar los resultados
    results = cursor.fetchall()
    
    if results:
        for row in results:
            print(row)
    else:
        print("No hay datos en la tabla calificaciones_examen")
    
    print(f"\nTotal de registros: {len(results)}")
    
except mysql.connector.Error as error:
    print(f"Error al conectar con MySQL: {error}")
    
finally:
    if connection.is_connected():
        cursor.close()
        connection.close()