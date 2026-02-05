# 🎓 Sistema de Gestión de TFG (Arquitectura SOA)

Este proyecto es una plataforma web para la gestión integral de Trabajos de Fin de Grado (TFG), diseñada bajo una **arquitectura orientada a servicios (SOA)** y microservicios. Permite la interacción entre alumnos, tutores, miembros del tribunal y administradores.

## 🚀 Arquitectura del Sistema

El sistema está contenerizado con **Docker** y compuesto por los siguientes servicios:

1.  **Frontend (React + Vite):** Interfaz de usuario moderna y responsiva.
2.  **ESB Gateway (Java Spring Boot + Apache Camel):** Bus de servicios empresarial que actúa como puerta de enlace única, enrutando peticiones y gestionando la comunicación entre servicios.
3.  **Backend Core (Python FastAPI):** Núcleo de la lógica de negocio. Gestiona usuarios, roles, base de datos, calendario, versiones de archivos y evaluaciones.
4.  **Backend Reporting (Python FastAPI + ReportLab):** Microservicio dedicado exclusivamente a la generación de documentación oficial (Actas, Informes, Justificantes) en PDF y HTML.
5.  **Message Broker (Redis + Celery):** Gestión de tareas asíncronas (envío de notificaciones simuladas, validación de archivos en segundo plano).
6.  **Base de Datos (PostgreSQL):** Persistencia de datos relacional.

## 📋 Requisitos Previos

Para ejecutar el proyecto, solo necesitas tener instalado:

* **Docker Desktop** (con Docker Compose).
* **Git**.

No es necesario instalar Python, Java, Node.js ni PostgreSQL localmente, ya que todo se ejecuta dentro de contenedores.

## 🛠️ Instalación y Despliegue Rápido

Sigue estos pasos para levantar todo el ecosistema:

1.  **Clonar el repositorio:**
    ```bash
    git clone <URL_DE_TU_REPOSITORIO>
    cd Trabajo-SOA
    ```

2.  **Construir y levantar los contenedores:**
    Este comando descargará las imágenes, compilará el código Java y Python, y levantará los servicios.
    ```bash
    docker-compose up --build -d
    ```

3.  **Verificar que todo está corriendo:**
    ```bash
    docker-compose ps
    ```
    Deberías ver los servicios: `frontend`, `esb`, `backend-core`, `backend-reporting`, `db`, `redis`, `celery-worker`.

## 🌐 Accesos y Puertos

Una vez levantado, puedes acceder a los servicios a través de las siguientes URLs:

| Servicio | URL | Descripción |
| :--- | :--- | :--- |
| **Frontend (Web)** | `http://localhost:5173` | **Punto de entrada principal para el usuario.** |
| **ESB Gateway** | `http://localhost:8090` | Puerta de enlace de la API (Java). |
| **Core API Docs** | `http://localhost:8000/docs` | Documentación Swagger del Backend Core. |
| **Reporting API** | `http://localhost:8001/docs` | Documentación Swagger del Reporting (si está expuesto). |

> **Nota:** El Frontend se comunica exclusivamente con el **ESB (Puerto 8090)**, el cual redirige internamente al Core o al Reporting según corresponda.

## 👤 Usuarios de Prueba (Roles)

El sistema cuenta con un sistema de roles (RBAC). Puedes utilizar los siguientes usuarios para probar los diferentes flujos (asegúrate de registrarlos o que estén en el seed de la BBDD):

* **Administrador / Presidente:** Acceso total, gestión de tribunales y asignación de tutores.
* **Tutor:** Supervisión de alumnos, descarga de informes preliminares y subida de archivos.
* **Alumno:** Subida de entregas, visualización de estado y descarga de justificantes.
* **Tribunal (Secretario/Vocal):** Evaluación mediante rúbricas y descarga de informes individuales.

## ✨ Funcionalidades Principales implementadas

* **Gestión de Entregas:** Control de versiones automático (v1, v2...) con hash SHA-256 para integridad.
* **Evaluación por Rúbricas:** Calificación dinámica con criterios ponderados y cálculo automático de nota final.
* **Documentación Oficial:** Generación de PDFs al vuelo (Acta consolidada, Informe Preliminar, Justificante de entrega con sello de tiempo).
* **Calendario Inteligente:** Detección de conflictos de agenda para la defensa y sugerencia de fechas con IA (algorítmica).
* **Tareas Asíncronas:** Procesamiento en segundo plano utilizando colas de mensajes (Celery).

## ⚠️ Solución de Problemas Comunes

**1. Los cambios en el código no se reflejan:**
Docker a veces cachea las capas antiguas. Fuerza una reconstrucción:
```bash
docker-compose build --no-cache
docker-compose up -d
