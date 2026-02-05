"""
CONFIGURACIÓN DE CELERY - Ignacio
Sistema de colas de tareas asíncronas para procesos pesados.
"""

from celery import Celery
from celery.schedules import crontab
import os


# ============= CONFIGURACIÓN DE CELERY =============
# Obtener la URL del broker desde variables de entorno
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

# Crear la aplicación Celery
celery_app = Celery(
    "tfg_tasks",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['tasks'] 
)

# Configuración de Celery
celery_app.conf.update(
    # Configuración del broker
    broker_connection_retry_on_startup=True,
    
    # Serialización
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    
    # Zona horaria
    timezone='Europe/Madrid',
    enable_utc=True,
    
    # Configuración de resultados
    result_expires=3600,  # Los resultados expiran en 1 hora
    
    # Configuración de tareas
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutos máximo por tarea
    task_soft_time_limit=25 * 60,  # 25 minutos soft limit
    
    # Configuración de workers
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    
    # Rutas de tareas
    task_routes={
        'tasks.validar_archivo_async': {'queue': 'validacion'},
        'tasks.generar_informe_async': {'queue': 'informes'},
        'tasks.enviar_notificacion': {'queue': 'notificaciones'},
        'tasks.procesar_archivo_pesado': {'queue': 'procesamiento'},
    }
)

# Tareas programadas 
celery_app.conf.beat_schedule = {
    # Limpiar archivos temporales cada día a las 3 AM
    'limpiar-archivos-temp': {
        'task': 'tasks.limpiar_archivos_temporales',
        'schedule': crontab(hour=3, minute=0),
    },
    # Recordatorios de entregas próximas cada día a las 9 AM
    'recordatorios-entregas': {
        'task': 'tasks.enviar_recordatorios_entregas',
        'schedule': crontab(hour=9, minute=0),
    },
}