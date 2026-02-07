#!/usr/bin/env python3
"""
Script para probar la funcionalidad de calificaciones
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.config.database import execute_query, get_db_connection
import requests
import json

def insertar_datos_prueba():
    """Inserta datos de prueba en las tablas necesarias"""
    try:
        print("🔍 Verificando datos existentes...")
        
        # Verificar si hay usuarios
        usuarios = execute_query("SELECT id, nombres, rol_usuario_id FROM usuarios LIMIT 5")
        print(f"Usuarios encontrados: {len(usuarios)}")
        for u in usuarios:
            print(f"  - ID: {u['id']}, Nombre: {u['nombres']}, Rol: {u['rol_usuario_id']}")
        
        # Verificar si hay cursos
        cursos = execute_query("SELECT id, nombre FROM cursos LIMIT 5")
        print(f"Cursos encontrados: {len(cursos)}")
        for c in cursos:
            print(f"  - ID: {c['id']}, Nombre: {c['nombre']}")
        
        # Verificar si hay inscripciones
        inscripciones = execute_query("SELECT id, id_alumno, id_curso FROM inscripciones_curso LIMIT 5")
        print(f"Inscripciones encontradas: {len(inscripciones)}")
        for i in inscripciones:
            print(f"  - ID: {i['id']}, Alumno: {i['id_alumno']}, Curso: {i['id_curso']}")
        
        if not usuarios or not cursos or not inscripciones:
            print("❌ No hay datos suficientes para crear calificaciones de prueba")
            return False
        
        # Obtener el primer alumno y curso de la inscripción
        alumno_id = inscripciones[0]['id_alumno']
        curso_id = inscripciones[0]['id_curso']
        
        print(f"\n📝 Creando datos de prueba para alumno {alumno_id} en curso {curso_id}...")
        
        # Crear un examen de prueba si no existe
        examenes = execute_query(
            "SELECT id FROM examenes WHERE id_curso = %s LIMIT 1", 
            (curso_id,)
        )
        
        if not examenes:
            print("📋 Creando examen de prueba...")
            # Buscar un profesor para el examen
            profesores = execute_query("SELECT id FROM usuarios WHERE rol_usuario_id = 3 LIMIT 1")
            if not profesores:
                print("❌ No hay profesores disponibles")
                return False
            
            profesor_id = profesores[0]['id']
            examen_id = execute_query("""
                INSERT INTO examenes (id_curso, id_profesor, titulo, descripcion, tipo_examen, 
                                    fecha_inicio, fecha_fin, duracion_minutos, nota_minima_aprobacion, 
                                    estado, created_at) 
                VALUES (%s, %s, %s, %s, %s, NOW(), DATE_ADD(NOW(), INTERVAL 2 HOUR), 60, 10.5, 'activo', NOW())
            """, (curso_id, profesor_id, "Examen de Prueba", "Examen para probar calificaciones", "parcial"))
            print(f"✅ Examen creado con ID: {examen_id}")
        else:
            examen_id = examenes[0]['id']
            print(f"📋 Usando examen existente con ID: {examen_id}")
        
        # Verificar si ya existe una calificación para este alumno y examen
        calificacion_existente = execute_query(
            "SELECT id FROM calificaciones_examen WHERE id_examen = %s AND id_alumno = %s",
            (examen_id, alumno_id)
        )
        
        if calificacion_existente:
            print(f"✅ Ya existe una calificación para este alumno y examen")
            return True
        
        # Insertar calificación de prueba
        print("📊 Insertando calificación de prueba...")
        calificacion_id = execute_query("""
            INSERT INTO calificaciones_examen (id_examen, id_alumno, nota_obtenida, 
                                             fecha_inicio, fecha_fin, tiempo_empleado, 
                                             estado, observaciones, created_at) 
            VALUES (%s, %s, %s, NOW(), NOW(), 45, 'completado', 'Calificación de prueba', NOW())
        """, (examen_id, alumno_id, 15.5))
        
        print(f"✅ Calificación insertada con ID: {calificacion_id}")
        return True
        
    except Exception as e:
        print(f"❌ Error al insertar datos de prueba: {str(e)}")
        return False

def obtener_token_valido():
    """Intenta obtener un token válido haciendo login"""
    print("🔐 Obteniendo token de autenticación...")
    
    # Usar credenciales del usuario alumno existente (ID: 8)
    login_data = {
        "correo_electronico": "pierocarusso12@gmail.com",
        "contrasena": "123456"  # Contraseña por defecto del sistema
    }
    
    try:
        response = requests.post("http://localhost:8000/api/login", json=login_data)
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            if token:
                print(f"✅ Login exitoso con {login_data['correo_electronico']}")
                return token
            else:
                print("❌ No se encontró token en la respuesta")
                print(f"Respuesta: {response.text}")
        else:
            print(f"❌ Error en login: {response.status_code} - {response.text}")
            
            # Intentar con admin como alternativa
            admin_data = {
                "correo_electronico": "admin@plataforma.com", 
                "contrasena": "admin123"  # Contraseña común para admin
            }
            
            print("🔄 Intentando con credenciales de admin...")
            response = requests.post("http://localhost:8000/api/login", json=admin_data)
            
            if response.status_code == 200:
                data = response.json()
                token = data.get("access_token")
                if token:
                    print(f"✅ Login exitoso con admin")
                    return token
            else:
                print(f"❌ Error en login admin: {response.status_code} - {response.text}")
                
    except Exception as e:
        print(f"❌ Error de conexión: {e}")
    
    print("❌ No se pudo obtener un token válido")
    return None

def probar_endpoint():
    """Prueba el endpoint de calificaciones"""
    try:
        print("\n🌐 Probando endpoint de calificaciones...")
        
        # Obtener token válido
        token = obtener_token_valido()
        if not token:
            print("❌ No se pudo obtener un token válido")
            return False
        
        # Obtener datos de prueba
        inscripciones = execute_query("SELECT id_alumno, id_curso FROM inscripciones_curso LIMIT 1")
        if not inscripciones:
            print("❌ No hay inscripciones para probar")
            return False
        
        alumno_id = inscripciones[0]['id_alumno']
        curso_id = inscripciones[0]['id_curso']
        
        url = f"http://localhost:8000/api/calificaciones/alumno/{alumno_id}/curso/{curso_id}"
        print(f"🔗 URL: {url}")
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(url, headers=headers)
        print(f"📊 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Respuesta exitosa:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return True
        else:
            print(f"❌ Error en la respuesta:")
            print(f"Status: {response.status_code}")
            print(f"Contenido: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error al probar endpoint: {str(e)}")
        return False

def main():
    print("🚀 Iniciando pruebas de calificaciones...\n")
    
    # Insertar datos de prueba
    if insertar_datos_prueba():
        print("\n" + "="*50)
        # Probar endpoint
        probar_endpoint()
    
    print("\n🏁 Pruebas completadas.")

if __name__ == "__main__":
    main()