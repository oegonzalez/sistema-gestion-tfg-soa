Guía Maestra: Despliegue de Backend y Seguridad
Responsable: Jorge Módulos: Infraestructura (Docker), Seguridad (Keycloak), Core Backend (FastAPI).

Esta guía permite a cualquier miembro del equipo levantar el entorno de desarrollo desde cero, replicando exactamente la configuración de seguridad y base de datos.

El entorno se levanta automáticamente con el docker compose excepto la creación de usuarios
Para crear usuarios tienes que tener todos los contenedores de docker running

1. Entra en http://localhost:8080/admin (admin/admin  usuario/contraseña).

2. Ve a Users -> Add user -> alejandro.

3. Pestaña Credentials -> Set password 1234 (Temporary: Off).

4. Pestaña Role mapping -> Assign role estudiante y tutor (para probar ambas cosas).