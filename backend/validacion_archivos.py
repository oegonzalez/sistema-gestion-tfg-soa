"""
MÓDULO DE VALIDACIÓN DE ARCHIVOS - Ignacio
Sistema de procesamiento, validación y versionado de entregas.
"""

import os
import hashlib
import mimetypes
from typing import Optional, List, Tuple
from datetime import datetime
from pathlib import Path
from fastapi import UploadFile, HTTPException
import magic  # python-magic para detección real de tipos MIME


# ============= CONFIGURACIÓN =============
class ConfigValidacion:
    """Configuración centralizada para validación de archivos."""
    
    # Extensiones permitidas por tipo de entrega
    EXTENSIONES_PERMITIDAS = {
        "documento": [".pdf", ".docx", ".doc", ".odt"],
        "codigo": [".zip", ".tar.gz", ".rar", ".7z"],
        "dataset": [".csv", ".json", ".xlsx", ".db", ".sql"],
        "presentacion": [".pptx", ".ppt", ".odp"],
        "imagen": [".jpg", ".jpeg", ".png", ".svg"],
        "todos": []  # Se llena dinámicamente
    }
    
    # Rellenar "todos" con todas las extensiones
    EXTENSIONES_PERMITIDAS["todos"] = list(set(
        ext for exts in EXTENSIONES_PERMITIDAS.values() for ext in exts
    ))
    
    # Tamaños máximos por tipo (en MB)
    TAMANO_MAXIMO = {
        "documento": 50,      # 50 MB
        "codigo": 200,        # 200 MB
        "dataset": 500,       # 500 MB
        "presentacion": 100,  # 100 MB
        "imagen": 20,         # 20 MB
        "defecto": 100        # 100 MB por defecto
    }
    
    # MIME types peligrosos que SIEMPRE se rechazan
    MIME_BLACKLIST = [
        "application/x-msdownload",  # .exe
        "application/x-executable",
        "application/x-sh",          # Scripts shell
        "application/x-bat",
        "text/x-script.python"       # Scripts Python sueltos
    ]
    
    # Directorio base para almacenamiento
    DIRECTORIO_UPLOADS = Path("/app/uploads")


# ============= VALIDADOR DE ARCHIVOS =============
class ValidadorArchivos:
    """Motor de validación de archivos con múltiples verificaciones."""
    
    @staticmethod
    def validar_extension(
        nombre_archivo: str,
        tipo_entrega: str = "todos"
    ) -> Tuple[bool, str]:
        """
        Valida que la extensión del archivo sea permitida.
        
        Returns:
            (es_valido, mensaje)
        """
        extension = Path(nombre_archivo).suffix.lower()
        
        extensiones_validas = ConfigValidacion.EXTENSIONES_PERMITIDAS.get(
            tipo_entrega,
            ConfigValidacion.EXTENSIONES_PERMITIDAS["todos"]
        )
        
        if extension not in extensiones_validas:
            return False, f"Extensión '{extension}' no permitida para tipo '{tipo_entrega}'. Permitidas: {extensiones_validas}"
        
        return True, "Extensión válida"
    
    
    @staticmethod
    def validar_tamano(
        tamano_bytes: int,
        tipo_entrega: str = "defecto"
    ) -> Tuple[bool, str]:
        """
        Valida que el tamaño del archivo no exceda el límite.
        
        Returns:
            (es_valido, mensaje)
        """
        tamano_mb = tamano_bytes / (1024 * 1024)
        limite_mb = ConfigValidacion.TAMANO_MAXIMO.get(
            tipo_entrega,
            ConfigValidacion.TAMANO_MAXIMO["defecto"]
        )
        
        if tamano_mb > limite_mb:
            return False, f"Archivo demasiado grande ({tamano_mb:.2f} MB). Máximo permitido: {limite_mb} MB"
        
        return True, f"Tamaño válido ({tamano_mb:.2f} MB)"
    
    
    @staticmethod
    def validar_mime_type(contenido: bytes, nombre_archivo: str) -> Tuple[bool, str]:
        """
        Valida el tipo MIME real del archivo (no solo la extensión).
        Previene archivos maliciosos renombrados.
        
        Returns:
            (es_valido, mensaje)
        """
        try:
            # Detectar el tipo MIME real del contenido
            mime = magic.Magic(mime=True)
            tipo_real = mime.from_buffer(contenido[:2048])  # Primeros 2KB
            
            # Verificar blacklist
            if tipo_real in ConfigValidacion.MIME_BLACKLIST:
                return False, f"Tipo de archivo prohibido: {tipo_real}"
            
            # Verificar que el MIME coincida con la extensión
            extension = Path(nombre_archivo).suffix.lower()
            tipo_esperado = mimetypes.types_map.get(extension, "application/octet-stream")
            
            # Permitir algunas discrepancias comunes
            equivalencias = {
                "application/zip": ["application/x-zip-compressed"],
                "application/pdf": ["application/x-pdf"],
            }
            
            tipos_validos = [tipo_esperado] + equivalencias.get(tipo_esperado, [])
            
            if tipo_real not in tipos_validos and tipo_real != "application/octet-stream":
                return False, f"El contenido real ({tipo_real}) no coincide con la extensión ({tipo_esperado})"
            
            return True, f"Tipo MIME válido: {tipo_real}"
            
        except Exception as e:
            # Si falla la detección, permitir pero advertir
            return True, f"No se pudo verificar MIME type: {str(e)}"
    
    
    @staticmethod
    def verificar_integridad(contenido: bytes) -> str:
        """
        Calcula el hash SHA256 del archivo para verificar integridad.
        
        Returns:
            Hash hexadecimal del archivo
        """
        return hashlib.sha256(contenido).hexdigest()
    
    
    @staticmethod
    def escanear_virus_basico(contenido: bytes) -> Tuple[bool, str]:
        """
        Escaneo básico de patrones sospechosos.
        NOTA: Para producción, integrar con ClamAV o similar.
        
        Returns:
            (es_seguro, mensaje)
        """
        # Patrones sospechosos comunes
        patrones_sospechosos = [
            b"<script>",
            b"eval(",
            b"exec(",
            b"system(",
            b"<?php",
        ]
        
        contenido_inicio = contenido[:10000].lower()  # Primeros 10KB
        
        for patron in patrones_sospechosos:
            if patron.lower() in contenido_inicio:
                return False, f"Patrón sospechoso detectado: {patron.decode('utf-8', errors='ignore')}"
        
        return True, "Sin patrones sospechosos detectados"
    
    
    @staticmethod
    async def validar_archivo_completo(
        archivo: UploadFile,
        tipo_entrega: str = "todos"
    ) -> dict:
        """
        Realiza todas las validaciones sobre un archivo.
        
        Returns:
            dict con el formato:
            {
                "valido": bool,
                "errores": [str],
                "advertencias": [str],
                "metadata": {
                    "hash": str,
                    "tamano_mb": float,
                    "mime_type": str
                }
            }
        """
        errores = []
        advertencias = []
        metadata = {}
        
        # 1. Validar extensión
        valido_ext, msg_ext = ValidadorArchivos.validar_extension(
            archivo.filename, tipo_entrega
        )
        if not valido_ext:
            errores.append(msg_ext)
        
        # 2. Leer contenido
        contenido = await archivo.read()
        await archivo.seek(0)  # Resetear para uso posterior
        
        # 3. Validar tamaño
        tamano_bytes = len(contenido)
        valido_tam, msg_tam = ValidadorArchivos.validar_tamano(tamano_bytes, tipo_entrega)
        if not valido_tam:
            errores.append(msg_tam)
        metadata["tamano_mb"] = tamano_bytes / (1024 * 1024)
        
        # 4. Validar MIME type
        valido_mime, msg_mime = ValidadorArchivos.validar_mime_type(contenido, archivo.filename)
        if not valido_mime:
            errores.append(msg_mime)
        else:
            metadata["mime_type"] = msg_mime.split(": ")[-1]
        
        # 5. Calcular hash
        metadata["hash"] = ValidadorArchivos.verificar_integridad(contenido)
        
        # 6. Escaneo básico de virus
        seguro, msg_virus = ValidadorArchivos.escanear_virus_basico(contenido)
        if not seguro:
            errores.append(msg_virus)
        else:
            advertencias.append(msg_virus)
        
        return {
            "valido": len(errores) == 0,
            "errores": errores,
            "advertencias": advertencias,
            "metadata": metadata
        }


# ============= GESTOR DE VERSIONES =============
class GestorVersiones:
    """Manejo del versionado de entregas de TFG."""
    
    @staticmethod
    def obtener_siguiente_version(db, tfg_id: int) -> int:
        """Obtiene el número de versión siguiente para un TFG."""
        from models import Entrega
        
        ultima_entrega = db.query(Entrega)\
            .filter(Entrega.tfg_id == tfg_id)\
            .order_by(Entrega.version.desc())\
            .first()
        
        if ultima_entrega:
            return ultima_entrega.version + 1
        return 1
    
    
    @staticmethod
    def generar_ruta_archivo(
        tfg_id: int,
        version: int,
        nombre_original: str
    ) -> Path:
        """
        Genera la ruta donde se guardará el archivo.
        Formato: /uploads/tfg_{id}/v{version}_{nombre}
        """
        directorio_tfg = ConfigValidacion.DIRECTORIO_UPLOADS / f"tfg_{tfg_id}"
        directorio_tfg.mkdir(parents=True, exist_ok=True)
        
        extension = Path(nombre_original).suffix
        nombre_limpio = Path(nombre_original).stem
        nombre_archivo = f"v{version}_{nombre_limpio}{extension}"
        
        return directorio_tfg / nombre_archivo
    
    
    @staticmethod
    async def guardar_archivo(
        archivo: UploadFile,
        ruta_destino: Path
    ) -> int:
        """
        Guarda físicamente el archivo en disco.
        
        Returns:
            Tamaño en bytes del archivo guardado
        """
        contenido = await archivo.read()
        
        with open(ruta_destino, "wb") as f:
            f.write(contenido)
        
        return len(contenido)
    
    
    @staticmethod
    def listar_versiones(db, tfg_id: int) -> List[dict]:
        """
        Lista todas las versiones de un TFG con sus metadatos.
        
        Returns:
            Lista de diccionarios con información de cada versión
        """
        from models import Entrega
        
        entregas = db.query(Entrega)\
            .filter(Entrega.tfg_id == tfg_id)\
            .order_by(Entrega.version.desc())\
            .all()
        
        return [
            {
                "version": e.version,
                "nombre": e.nombre_original,
                "tipo": e.tipo_archivo,
                "fecha": e.fecha_entrega,
                "ruta": e.ruta_archivo
            }
            for e in entregas
        ]
    
    
    @staticmethod
    def obtener_version(db, tfg_id: int, version: int) -> Optional[Path]:
        """
        Obtiene la ruta física de una versión específica.
        """
        from models import Entrega
        
        entrega = db.query(Entrega)\
            .filter(Entrega.tfg_id == tfg_id, Entrega.version == version)\
            .first()
        
        if entrega and Path(entrega.ruta_archivo).exists():
            return Path(entrega.ruta_archivo)
        
        return None


# ============= EXCEPCIONES PERSONALIZADAS =============
class ArchivoInvalidoError(HTTPException):
    """Excepción para archivos que no pasan la validación."""
    def __init__(self, errores: List[str]):
        mensaje = "Archivo no válido: " + "; ".join(errores)
        super().__init__(status_code=400, detail=mensaje)


class VersionNoEncontradaError(HTTPException):
    """Excepción cuando se solicita una versión que no existe."""
    def __init__(self, tfg_id: int, version: int):
        super().__init__(
            status_code=404,
            detail=f"Versión {version} no encontrada para TFG {tfg_id}"
        )
