@echo off
echo Verificando estructura de tablas...
"C:\xampp\mysql\bin\mysql.exe" -u root -p -e "USE plataforma_cursos; SHOW COLUMNS FROM mensajes_personalizados;"
echo.
echo Verificando tabla mensajes_vistos...
"C:\xampp\mysql\bin\mysql.exe" -u root -p -e "USE plataforma_cursos; SHOW TABLES LIKE 'mensajes_vistos';"
pause