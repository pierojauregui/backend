import requests
import json

# Primero hacer login para obtener un token válido
login_data = {
    "correo_electronico": "admin@plataforma.com",
    "contrasena": "admin123"
}

try:
    # Login
    login_response = requests.post(
        "http://localhost:8000/api/login",
        json=login_data
    )
    
    print(f"Login Status: {login_response.status_code}")
    
    if login_response.status_code == 200:
        login_result = login_response.json()
        token = login_result.get("access_token")
        print(f"Token obtenido: {token[:50]}...")
        
        # Datos de prueba para crear una asignación
        test_data = {
            "id_profesor": 3,  # ID del profesor (Juan Pérez)
    "id_curso": 2,  # Cambiar a curso ID 2 para evitar duplicados
            "horarios": [
                {
                    "dia_semana": 1,  # Lunes
                    "hora_inicio": "08:00",
                    "hora_fin": "10:00"
                }
            ],
            "fecha_inicio": "2024-01-15",
            "fecha_fin": "2024-06-15",
            "observaciones": "Asignación de prueba"
        }
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        }
        
        # Crear asignación
        response = requests.post(
            "http://localhost:8000/api/asignaciones",
            json=test_data,
            headers=headers
        )
        
        print(f"Create Asignacion Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 422:
            print("Error de validación - revisando detalles:")
            error_detail = response.json()
            print(json.dumps(error_detail, indent=2))
    else:
        print(f"Error en login: {login_response.text}")
        
except Exception as e:
    print(f"Error: {e}")