import requests
import json

# Datos de login
login_data = {
    "correo_electronico": "admin@plataforma.com",
    "contrasena": "admin123"
}

# Hacer login
login_response = requests.post("http://localhost:8000/api/login", json=login_data)
print(f"Login Status: {login_response.status_code}")

if login_response.status_code == 200:
    token = login_response.json()["access_token"]
    print(f"Token obtenido: {token[:50]}...")
    
    # Headers con token
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Datos exactos que probablemente está enviando el frontend
    test_data = {
        "id_profesor": 7,  # Ivan Espinales Cruz
        "id_curso": 3,     # Curso diferente
        "fecha_inicio": "2024-01-15",
        "fecha_fin": "2024-06-15", 
        "observaciones": "Asignación desde frontend",
        "horarios": [
            {
                "dia_semana": "Lunes",
                "hora_inicio": "08:00:00",
                "hora_fin": "10:00:00"
            },
            {
                "dia_semana": "Martes", 
                "hora_inicio": "08:00:00",
                "hora_fin": "10:00:00"
            }
        ]
    }
    
    print(f"Enviando datos: {json.dumps(test_data, indent=2)}")
    
    # Hacer request
    response = requests.post("http://localhost:8000/api/asignaciones", json=test_data, headers=headers)
    print(f"Create Asignacion Status: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code != 200:
        try:
            error_detail = response.json()
            print(f"Error detail: {json.dumps(error_detail, indent=2)}")
        except:
            print("No se pudo parsear la respuesta como JSON")
else:
    print(f"Error en login: {login_response.text}")