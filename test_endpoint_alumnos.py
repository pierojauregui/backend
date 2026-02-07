"""
Script para probar el nuevo endpoint de alumnos asociados a un profesor
"""
import requests
import json

# Configuración
BASE_URL = "http://localhost:8000/api"
PROFESOR_ID = 6  # ID del profesor Cesar Roca Portilla

def obtener_token():
    """Obtiene un token de autenticación válido"""
    print("🔐 Obteniendo token de autenticación...")
    
    # Credenciales del profesor Cesar Roca Portilla
    login_data = {
        "correo_electronico": "cesar@gmail.com",
        "contrasena": "123456"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/login", json=login_data)
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            if token:
                print(f"✅ Login exitoso para {login_data['correo_electronico']}")
                return token
            else:
                print("❌ No se encontró token en la respuesta")
                return None
        else:
            print(f"❌ Error en login: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error al obtener token: {str(e)}")
        return None

def test_endpoint():
    """Prueba el endpoint de alumnos asociados a un profesor"""
    
    print("🔍 Probando endpoint de alumnos asociados a un profesor...")
    print(f"URL: {BASE_URL}/profesores/{PROFESOR_ID}/alumnos")
    
    # Obtener token de autenticación
    token = obtener_token()
    if not token:
        print("❌ No se pudo obtener token de autenticación")
        return
    
    try:
        # Configurar headers con el token
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        # Hacer la petición al endpoint
        response = requests.get(f"{BASE_URL}/profesores/{PROFESOR_ID}/alumnos", headers=headers)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Respuesta exitosa:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            if data.get('success'):
                alumnos = data.get('data', {}).get('alumnos', [])
                print(f"\n📊 Resumen:")
                print(f"- Total de alumnos: {len(alumnos)}")
                
                for i, alumno in enumerate(alumnos, 1):
                    print(f"\n👤 Alumno {i}:")
                    print(f"  - Nombre: {alumno.get('nombres')} {alumno.get('apellidos')}")
                    print(f"  - Email: {alumno.get('correo')}")
                    print(f"  - DNI: {alumno.get('dni')}")
                    print(f"  - Cursos inscritos: {len(alumno.get('cursos', []))}")
                    
                    for j, curso in enumerate(alumno.get('cursos', []), 1):
                        print(f"    📚 Curso {j}: {curso.get('curso_nombre')}")
                        print(f"       - Progreso: {curso.get('progreso_porcentaje', 0)}%")
                        print(f"       - Estado: {curso.get('estado_inscripcion')}")
                        print(f"       - Fecha inscripción: {curso.get('fecha_inscripcion')}")
            else:
                print("❌ La respuesta indica que no fue exitosa")
                
        elif response.status_code == 404:
            print("❌ Profesor no encontrado")
            print(response.text)
        else:
            print(f"❌ Error en la petición: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Error de conexión. Asegúrate de que el servidor esté ejecutándose en http://localhost:8000")
    except Exception as e:
        print(f"❌ Error inesperado: {str(e)}")

if __name__ == "__main__":
    test_endpoint()