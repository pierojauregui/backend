"""
Script para probar el endpoint de cursos del profesor
"""
import requests
import json

BASE_URL = "http://localhost:8000/api"
PROFESOR_ID = 6  # ID del profesor Cesar Roca Portilla

def obtener_token():
    """Obtiene un token de autenticación válido"""
    login_data = {
        "correo_electronico": "cesar@gmail.com",
        "contrasena": "123456"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/login", json=login_data)
        if response.status_code == 200:
            data = response.json()
            return data.get("access_token")
        else:
            print(f"Error en login: {response.status_code}")
            print(response.text)
            return None
    except Exception as e:
        print(f"Error al obtener token: {str(e)}")
        return None

def test_endpoint_cursos():
    """Prueba el endpoint de cursos del profesor"""
    print(f"🧪 Probando endpoint: /asignaciones/profesor/{PROFESOR_ID}/cursos")
    
    # Obtener token de autenticación
    token = obtener_token()
    if not token:
        print("❌ No se pudo obtener el token de autenticación")
        return
    
    print("✅ Token obtenido exitosamente")
    
    # Headers con autenticación
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        # Hacer petición al endpoint
        response = requests.get(f"{BASE_URL}/asignaciones/profesor/{PROFESOR_ID}/cursos", headers=headers)
        
        print(f"📡 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Respuesta exitosa")
            print(f"📊 Datos recibidos: {json.dumps(data, indent=2, ensure_ascii=False)}")
            
            if data.get('success'):
                cursos = data.get('data', [])
                print(f"\n📚 Total de cursos encontrados: {len(cursos)}")
                
                for i, curso in enumerate(cursos, 1):
                    print(f"\n  📖 Curso {i}:")
                    print(f"    - ID: {curso.get('curso_id')}")
                    print(f"    - Nombre: {curso.get('curso_nombre')}")
                    print(f"    - Categoría: {curso.get('categoria_nombre')}")
                    print(f"    - Duración: {curso.get('duracion_horas')} horas")
                    print(f"    - Módulos: {curso.get('numero_modulos')}")
                    
                    horarios = curso.get('horarios', [])
                    if horarios:
                        print(f"    - Horarios ({len(horarios)}):")
                        for horario in horarios:
                            print(f"      • {horario.get('dia_semana')}: {horario.get('hora_inicio')}-{horario.get('hora_fin')} ({horario.get('modalidad')})")
                    else:
                        print("    - Sin horarios definidos")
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
    test_endpoint_cursos()