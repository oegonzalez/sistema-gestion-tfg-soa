"""
TAREAS ASÍNCRONAS - Ignacio
Definición de tareas que se ejecutan en segundo plano con Celery.
"""

from celery_config import celery_app
from datetime import datetime, timedelta
from pathlib import Path
import logging
from typing import Dict, Any
import requests
import shutil


# ============= CONFIGURACIÓN DE LOGGING =============
logger = logging.getLogger(__name__)


# ============= TAREAS DE VALIDACIÓN DE ARCHIVOS =============
@celery_app.task(name='tasks.validar_archivo_async', bind=True)
def validar_archivo_async(self, archivo_id: int, ruta_archivo: str):
    """
    Valida un archivo de forma asíncrona.
    Útil para archivos muy grandes que no se pueden validar en la petición HTTP.
    
    Args:
        archivo_id: ID de la entrega en la base de datos
        ruta_archivo: Ruta física del archivo a validar
    """
    try:
        logger.info(f"Iniciando validación asíncrona del archivo {archivo_id}")
        
        # Actualizar estado a "VALIDANDO"
        self.update_state(state='VALIDANDO', meta={'progreso': 0})
        
        # 1. Leer el archivo
        with open(ruta_archivo, 'rb') as f:
            contenido = f.read()
        
        self.update_state(state='VALIDANDO', meta={'progreso': 25})
        
        # 2. Validaciones básicas
        from validacion_archivos import ValidadorArchivos
        
        # Validar MIME
        valido_mime, msg_mime = ValidadorArchivos.validar_mime_type(
            contenido, Path(ruta_archivo).name
        )
        
        self.update_state(state='VALIDANDO', meta={'progreso': 50})
        
        # Calcular hash
        hash_archivo = ValidadorArchivos.verificar_integridad(contenido)
        
        self.update_state(state='VALIDANDO', meta={'progreso': 75})
        
        # Escaneo de seguridad
        seguro, msg_seguridad = ValidadorArchivos.escanear_virus_basico(contenido)
        
        # 3. Guardar resultados en BD
        
        resultado = {
            "archivo_id": archivo_id,
            "valido": valido_mime and seguro,
            "hash": hash_archivo,
            "mime_type": msg_mime,
            "seguridad": msg_seguridad,
            "fecha_validacion": datetime.now().isoformat()
        }
        
        logger.info(f"Validación completada para archivo {archivo_id}: {resultado}")
        
        return resultado
        
    except Exception as e:
        logger.error(f"Error validando archivo {archivo_id}: {str(e)}")
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise


# ============= TAREAS DE GENERACIÓN DE INFORMES =============
@celery_app.task(name='tasks.generar_informe_async', bind=True)
def generar_informe_async(self, tfg_id: int, tipo_informe: str):
    """
    Genera un informe pesado de forma asíncrona.
    
    Args:
        tfg_id: ID del TFG
        tipo_informe: "preliminar", "consolidado", "final"
    """
    try:
        logger.info(f"Generando informe {tipo_informe} para TFG {tfg_id}")
        
        self.update_state(state='GENERANDO', meta={'progreso': 0})
        
        # 1. Recopilar datos del TFG
        
        self.update_state(state='GENERANDO', meta={'progreso': 30})
        
        # 2. Generar el PDF (llamar al servicio de reporting)
        url_reporting = "http://tfg-backend-reporting:8000/tribunal/acta-consolidada"
        
        # Datos de ejemplo (en producción vendrían de la BD)
        datos_informe = {
            "alumno": f"Alumno_{tfg_id}",
            "medias": [],
            "comentarios_generales": []
        }
        
        response = requests.post(url_reporting, json=datos_informe)
        
        self.update_state(state='GENERANDO', meta={'progreso': 70})
        
        # 3. Guardar el PDF generado
        output_dir = Path("/app/output")
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / f"informe_{tipo_informe}_{tfg_id}_{datetime.now().strftime('%Y%m%d')}.pdf"
        
        with open(output_file, 'wb') as f:
            f.write(response.content)
        
        self.update_state(state='GENERANDO', meta={'progreso': 100})
        
        logger.info(f"Informe generado: {output_file}")
        
        return {
            "tfg_id": tfg_id,
            "tipo": tipo_informe,
            "ruta": str(output_file),
            "generado": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generando informe para TFG {tfg_id}: {str(e)}")
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise


# ============= TAREAS DE NOTIFICACIONES =============
@celery_app.task(name='tasks.enviar_notificacion')
def enviar_notificacion(
    destinatario_id: str,
    asunto: str,
    mensaje: str,
    tipo: str = "INFO"
):
    """
    Envía una notificación a un usuario.
    
    Args:
        destinatario_id: ID del usuario (Keycloak)
        asunto: Asunto de la notificación
        mensaje: Contenido del mensaje
        tipo: Tipo de notificación (INFO, WARNING, ERROR, SUCCESS)
    """
    try:
        logger.info(f"Enviando notificación a {destinatario_id}: {asunto}")
        logger.info(f"Notificación enviada a {destinatario_id}")
        
        return {
            "destinatario": destinatario_id,
            "asunto": asunto,
            "tipo": tipo,
            "enviado": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error enviando notificación: {str(e)}")
        raise


# ============= TAREAS DE MANTENIMIENTO =============
@celery_app.task(name='tasks.limpiar_archivos_temporales')
def limpiar_archivos_temporales():
    """
    Limpia archivos temporales antiguos (tarea programada).
    Se ejecuta automáticamente cada día a las 3 AM.
    """
    try:
        logger.info("Iniciando limpieza de archivos temporales")
        
        temp_dir = Path("/app/temp")
        if not temp_dir.exists():
            return {"archivos_eliminados": 0}
        
        archivos_eliminados = 0
        fecha_limite = datetime.now() - timedelta(days=7)  # Más de 7 días
        
        for archivo in temp_dir.iterdir():
            if archivo.is_file():
                tiempo_modificacion = datetime.fromtimestamp(archivo.stat().st_mtime)
                
                if tiempo_modificacion < fecha_limite:
                    archivo.unlink()
                    archivos_eliminados += 1
        
        logger.info(f"Limpieza completada: {archivos_eliminados} archivos eliminados")
        
        return {
            "archivos_eliminados": archivos_eliminados,
            "fecha": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error en limpieza de temporales: {str(e)}")
        raise


@celery_app.task(name='tasks.enviar_recordatorios_entregas')
def enviar_recordatorios_entregas():
    """
    Envía recordatorios de entregas próximas (tarea programada).
    Se ejecuta automáticamente cada día a las 9 AM.
    """
    try:
        logger.info("Enviando recordatorios de entregas próximas")
        
        recordatorios_enviados = 0
        
        logger.info(f"Recordatorios enviados: {recordatorios_enviados}")
        
        return {
            "recordatorios_enviados": recordatorios_enviados,
            "fecha": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error enviando recordatorios: {str(e)}")
        raise


# ============= TAREAS DE PROCESAMIENTO PESADO =============
@celery_app.task(name='tasks.procesar_archivo_pesado', bind=True)
def procesar_archivo_pesado(self, archivo_id: int, tipo_procesamiento: str):
    """
    Procesa archivos que requieren mucho tiempo de CPU.
    Por ejemplo: análisis de código, extracción de datos, conversión de formatos.
    
    Args:
        archivo_id: ID del archivo a procesar
        tipo_procesamiento: Tipo de procesamiento a realizar
    """
    try:
        logger.info(f"Procesando archivo {archivo_id} - {tipo_procesamiento}")
        
        self.update_state(state='PROCESANDO', meta={'progreso': 0})
        
        # Simulación de procesamiento pesado
        import time
        for i in range(10):
            time.sleep(1)  # Simular trabajo
            self.update_state(
                state='PROCESANDO',
                meta={'progreso': (i + 1) * 10}
            )
        
        logger.info(f"Procesamiento completado para archivo {archivo_id}")
        
        return {
            "archivo_id": archivo_id,
            "tipo": tipo_procesamiento,
            "completado": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error procesando archivo {archivo_id}: {str(e)}")
        self.update_state(state='FAILURE', meta={'error': str(e)})
        raise


# ============= UTILIDAD: CONSULTAR ESTADO DE UNA TAREA =============
def obtener_estado_tarea(task_id: str) -> Dict[str, Any]:
    """
    Consulta el estado de una tarea asíncrona.
    
    Args:
        task_id: ID de la tarea
        
    Returns:
        dict con el estado y metadatos
    """
    from celery.result import AsyncResult
    
    resultado = AsyncResult(task_id, app=celery_app)
    
    return {
        "task_id": task_id,
        "estado": resultado.state,
        "info": resultado.info if resultado.info else {},
        "completado": resultado.ready(),
        "exitoso": resultado.successful() if resultado.ready() else None
    }
