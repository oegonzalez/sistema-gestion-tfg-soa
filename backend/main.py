from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import engine, get_db # Importamos la dependencia de la BBDD
import models # <--- Importamos el archivo que acabas de crear
import schemas # <--- Importamos los esquemas nuevos
from typing import List 
import security # <--- Importamos nuestro módulo nuevo
from typing import Optional 
from sqlalchemy import or_
import requests
import hashlib
import os

from datetime import datetime
from fastapi import File, UploadFile
from fastapi.responses import FileResponse, Response
from pathlib import Path

import calendario
import validacion_archivos
import tasks
import schemas_adicionales

from calendario import Evento, ValidadorCalendario, parsear_participantes, serializar_participantes
from validacion_archivos import ValidadorArchivos, GestorVersiones, ArchivoInvalidoError
from celery.result import AsyncResult

# Crear las tablas automáticamente al iniciar
models.Base.metadata.create_all(bind=engine)
# Crear tabla de eventos del calendario
calendario.Evento.__table__.create(bind=engine, checkfirst=True)

# Creamos la aplicación
app = FastAPI(
    title="Gestión de TFG - Backend",
    description="API para la gestión de Trabajos de Fin de Grado",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Endpoint de prueba (Ruta raíz)
@app.get("/")
def read_root():
    try:
        # Intenta hacer una conexión simple
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"mensaje": "¡Conexión exitosa a la Base de Datos PostgreSQL!"}
    except Exception as e:
        return {"error": f"No se pudo conectar a la base de datos: {str(e)}"}

# Endpoint de estado
@app.get("/health")
def health_check():
    return {"status": "ok", "service": "backend-tfg"}

# Crear un nuevo TFG
@app.post("/tfgs/", response_model=schemas.TFGResponse)
def crear_tfg(
    tfg: schemas.TFGCreate, 
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["estudiante", "tutor"]))
):
    print(f"Usuario logueado: {current_user['username']}")

    nuevo_tfg = models.TFG(
        titulo=tfg.titulo,
        descripcion=tfg.descripcion,
        area=tfg.area,
        
        carrera=tfg.carrera if hasattr(tfg, "carrera") and tfg.carrera else "Ingeniería Informática",

        alumno_id=current_user['id']
    )
    
    db.add(nuevo_tfg)
    db.commit()
    db.refresh(nuevo_tfg)
    return nuevo_tfg

# Obtener todos los TFGs
@app.get("/tfgs/", response_model=List[schemas.TFGResponse])
def leer_tfgs(
    skip: int = 0, 
    limit: int = 100, 
    area: Optional[str] = None,
    carrera: Optional[str] = None,   # Filtro carrera
    estado: Optional[str] = None,    # Filtro estado
    alumno_id: Optional[str] = None,
    tutor_id: Optional[str] = None,
    tribunal_id: Optional[str] = None, # Filtro tribunal (cualquier rol)
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tutor", "estudiante", "tribunal"]))
):
    query = db.query(models.TFG)

    # Filtros básicos
    if area: query = query.filter(models.TFG.area == area)
    if carrera: query = query.filter(models.TFG.carrera == carrera)
    if estado: query = query.filter(models.TFG.estado == estado)
    if alumno_id: query = query.filter(models.TFG.alumno_id == alumno_id)
    if tutor_id: query = query.filter(models.TFG.tutor_id == tutor_id)

    # Filtro AVANZADO de Tribunal (Busca si el usuario es presi, secre o vocal)
    if tribunal_id:
        query = query.filter(
            or_(
                models.TFG.presidente_id == tribunal_id,
                models.TFG.secretario_id == tribunal_id,
                models.TFG.vocal_id == tribunal_id
            )
        )

    return query.offset(skip).limit(limit).all()

# 1. Asignar un Tutor a un TFG
# REQUISITO: Solo 'admin_presidente' (o tal vez 'tutor') puede asignar tutores.
@app.patch("/tfgs/{tfg_id}/asignar-tutor")
def asignar_tutor(
    tfg_id: int, 
    datos: schemas.AsignarTutor, 
    db: Session = Depends(get_db),
    # ACTUALIZADO: Usamos tus roles reales
    current_user: dict = Depends(security.RoleChecker(["admin_presidente"])) 
):
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg:
        raise HTTPException(status_code=404, detail="TFG no encontrado")
        
    tfg.tutor_id = datos.tutor_id
    tfg.estado = "ASIGNADO" 
    db.commit()
    db.refresh(tfg)
    return {"mensaje": "Tutor asignado correctamente", "tfg": tfg}

# 2. Asignar Tribunal y Fecha
# REQUISITO: Solo 'admin_presidente' puede montar tribunales.
@app.patch("/tfgs/{tfg_id}/asignar-tribunal")
def asignar_tribunal(
    tfg_id: int, 
    datos: schemas.AsignarTribunal, 
    db: Session = Depends(get_db),
    # ACTUALIZADO: Usamos tus roles reales
    current_user: dict = Depends(security.RoleChecker(["admin_presidente"]))
):
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg:
        raise HTTPException(status_code=404, detail="TFG no encontrado")
        
    tfg.presidente_id = datos.presidente_id
    tfg.secretario_id = datos.secretario_id
    tfg.vocal_id = datos.vocal_id
    if datos.fecha_defensa:
        tfg.fecha_defensa = datos.fecha_defensa
        
    tfg.estado = "DEFENSA"
    db.commit()
    return {"mensaje": "Tribunal asignado para defensa", "fecha": tfg.fecha_defensa}

#Editar tfgs
@app.patch("/tfgs/{tfg_id}", response_model=schemas.TFGResponse)
def actualizar_tfg(
    tfg_id: int,
    datos: schemas.TFGUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["estudiante", "admin_presidente"]))
):
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg:
        raise HTTPException(status_code=404, detail="TFG no encontrado")

    # Seguridad: Solo el dueño o el admin pueden editar
    # Y si es estudiante, solo si está en estado PROPUESTA (no puede cambiarlo si ya está asignado)
    es_admin = "admin_presidente" in current_user['roles']
    es_dueno = tfg.alumno_id == current_user['id']

    if not es_admin and not es_dueno:
         raise HTTPException(status_code=403, detail="No tienes permiso para editar este TFG")

    if es_dueno and not es_admin and tfg.estado != "PROPUESTA":
         raise HTTPException(status_code=400, detail="No puedes editar el TFG una vez asignado. Contacta con tu tutor.")

    # Actualizamos solo los campos que nos envíen
    if datos.titulo: tfg.titulo = datos.titulo
    if datos.descripcion: tfg.descripcion = datos.descripcion
    if datos.area: tfg.area = datos.area
    if datos.carrera: tfg.carrera = datos.carrera
    if datos.palabras_clave: tfg.palabras_clave = datos.palabras_clave
    if datos.estado: tfg.estado = datos.estado

    db.commit()
    db.refresh(tfg)
    return tfg


@app.get("/tfgs/{tfg_id}/evaluaciones", response_model=List[schemas.NotaItem])
def obtener_evaluaciones(
    tfg_id: int, 
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.get_current_user) # Solo usuarios logueados
):
    # 1. Comprobamos que el TFG existe
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg:
        raise HTTPException(status_code=404, detail="TFG no encontrado")
    
    # 2. Buscamos todas las evaluaciones asociadas a ese TFG
    evaluaciones = db.query(models.Evaluacion).filter(models.Evaluacion.tfg_id == tfg_id).all()
    
    # 3. Si no hay, devolvemos lista vacía (no error)
    return evaluaciones

# Sirve para Eliminar un TFG
@app.delete("/tfgs/{tfg_id}")
def eliminar_tfg(
    tfg_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "estudiante"]))
):
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg:
        raise HTTPException(status_code=404, detail="TFG no encontrado")

    # Seguridad: Admin borra lo que quiera. Estudiante solo si es suyo y está en PROPUESTA.
    es_admin = "admin_presidente" in current_user['roles']
    es_dueno = tfg.alumno_id == current_user['id']

    if not es_admin:
        if not es_dueno:
            raise HTTPException(status_code=403, detail="No es tu TFG")
        if tfg.estado != "PROPUESTA":
             raise HTTPException(status_code=400, detail="No puedes borrar un TFG activo. Pide al admin que lo archive.")

    # --- LIMPIEZA DE DEPENDENCIAS (CASCADE DELETE MANUAL) ---
    
    # 1. Borrar archivos/entregas asociados
    db.query(models.Entrega).filter(models.Entrega.tfg_id == tfg_id).delete()
    
    # 2. Borrar evaluaciones/notas asociadas
    db.query(models.Evaluacion).filter(models.Evaluacion.tfg_id == tfg_id).delete()
    
    # 3. Borrar eventos del calendario asociados a este TFG
    # (Opcional: Si prefieres no borrarlos, quita esta línea)
    db.query(calendario.Evento).filter(calendario.Evento.tfg_id == tfg_id).delete()

    # --------------------------------------------------------

    db.delete(tfg)
    db.commit()
    return {"mensaje": "TFG y todos sus datos asociados eliminados correctamente"}


# --- GESTIÓN DE NOTAS Y RÚBRICAS (Ale) ---

# 1. Crear Criterios de Rúbrica (Solo Admin/Coordinador)
@app.post("/rubricas/", response_model=schemas.RubricaResponse)
def crear_rubrica(
    rubrica: schemas.RubricaCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "coordinador"]))
):
    # --- BLINDAJE ANTI-DUPLICADOS ---
    # Comprobamos si ya existe una rúbrica con ese nombre para esa carrera
    existe = db.query(models.Rubrica).filter(
        models.Rubrica.carrera == rubrica.carrera,
        models.Rubrica.criterio == rubrica.criterio
    ).first()

    if existe:
        # Si ya existe, no hacemos nada y devolvemos la que había.
        # Esto evita que se creen copias infinitas.
        return existe
    # --------------------------------

    nueva_rubrica = models.Rubrica(**rubrica.dict())
    db.add(nueva_rubrica)
    db.commit()
    db.refresh(nueva_rubrica)
    return nueva_rubrica

# 2. Consultar la Rúbrica de una carrera (Para que el tribunal sepa qué evaluar)
@app.get("/rubricas/{carrera}", response_model=List[schemas.RubricaResponse])
def ver_rubrica(carrera: str, db: Session = Depends(get_db)):
    return db.query(models.Rubrica).filter(models.Rubrica.carrera == carrera).all()

# 3. Evaluar TFG (Solo Tribunal asignado)
@app.post("/tfgs/{tfg_id}/evaluar")
def evaluar_tfg(
    tfg_id: int,
    evaluacion: schemas.EvaluacionCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["tribunal", "admin_presidente"]))
):
    # a) Buscar el TFG
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg:
        raise HTTPException(status_code=404, detail="TFG no encontrado")

    # b) Verificar que el usuario es parte del tribunal de ESTE TFG
    es_juez = current_user['id'] in [tfg.presidente_id, tfg.secretario_id, tfg.vocal_id]
    es_admin = "admin_presidente" in current_user['roles']
    
    if not es_juez and not es_admin:
        raise HTTPException(status_code=403, detail="No eres miembro del tribunal de este TFG")

    # c) Guardar las notas
    for item in evaluacion.notas:
        # Verificar si ya existe una nota previa de este juez para este criterio (para actualizarla)
        nota_existente = db.query(models.Evaluacion).filter(
            models.Evaluacion.tfg_id == tfg_id,
            models.Evaluacion.rubrica_id == item.rubrica_id,
            models.Evaluacion.miembro_id == current_user['id']
        ).first()

        if nota_existente:
            nota_existente.nota = item.nota
            nota_existente.comentario = item.comentario
        else:
            nueva_nota = models.Evaluacion(
                tfg_id=tfg_id,
                rubrica_id=item.rubrica_id,
                miembro_id=current_user['id'],
                nota=item.nota,
                comentario=item.comentario
            )
            db.add(nueva_nota)
    
    db.commit()
    return {"mensaje": "Evaluación guardada correctamente"}

# 4. Calcular Nota Final (Media Ponderada)
@app.get("/tfgs/{tfg_id}/nota-final", response_model=schemas.ResultadoTFG)
def calcular_nota_final(tfg_id: int, db: Session = Depends(get_db)):
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg: raise HTTPException(status_code=404, detail="TFG no encontrado")

    # Obtener todas las evaluaciones
    evaluaciones = db.query(models.Evaluacion).filter(models.Evaluacion.tfg_id == tfg_id).all()
    if not evaluaciones:
        return {"tfg_id": tfg_id, "nota_final": 0.0, "estado": "PENDIENTE", "detalles": []}

    # Obtener la rúbrica para saber los pesos
    rubricas = db.query(models.Rubrica).filter(models.Rubrica.carrera == "Ingeniería Informática").all()
    mapa_pesos = {r.id: r.peso for r in rubricas} # Diccionario ID -> Peso

    # Algoritmo de Cálculo:
    # 1. Agrupar notas por criterio (media de los 3 jueces en ese criterio)
    # 2. Multiplicar por el peso del criterio
    
    notas_por_criterio = {} # {rubrica_id: [nota1, nota2, nota3]}
    for ev in evaluaciones:
        if ev.rubrica_id not in notas_por_criterio:
            notas_por_criterio[ev.rubrica_id] = []
        notas_por_criterio[ev.rubrica_id].append(ev.nota)

    nota_final_acumulada = 0.0
    detalles = []

    for r_id, notas in notas_por_criterio.items():
        media_criterio = sum(notas) / len(notas)
        peso = mapa_pesos.get(r_id, 0)
        aporte = media_criterio * peso
        nota_final_acumulada += aporte
        
        detalles.append({
            "rubrica_id": r_id,
            "media_criterio": round(media_criterio, 2),
            "peso": peso,
            "aporte": round(aporte, 2)
        })

    # Si la nota es >= 5, pasamos el TFG a "FINALIZADO" (o EVALUADO)
    if nota_final_acumulada >= 5.0 and tfg.estado == "DEFENSA":
        tfg.estado = "EVALUADO"
        db.commit()

    return {
        "tfg_id": tfg_id,
        "nota_final": round(nota_final_acumulada, 2),
        "estado": tfg.estado,
        "detalles": detalles
    }

import requests # Necesario para hablar con el otro microservicio

    
# =====================================================
# ENDPOINTS DE CALENDARIO
# =====================================================

@app.post("/calendario/eventos/", response_model=schemas_adicionales.EventoResponse)
def crear_evento(
    evento: schemas_adicionales.EventoCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tutor", "tribunal"]))
):
    """
    Crea un nuevo evento en el calendario.
    Valida automáticamente conflictos antes de crear.
    """
    # Validar conflictos de participantes
    participantes_str = serializar_participantes(evento.participantes)
    
    for participante_id in evento.participantes:
        conflictos = ValidadorCalendario.verificar_conflicto_persona(
            db, participante_id, evento.fecha_inicio, evento.fecha_fin
        )
        if conflictos:
            raise HTTPException(
                status_code=409,
                detail=f"Conflicto detectado para {participante_id}: {[c.titulo for c in conflictos]}"
            )
    
    # Si hay ubicación, verificar disponibilidad de sala
    if evento.ubicacion:
        conflictos_sala = ValidadorCalendario.verificar_conflicto_sala(
            db, evento.ubicacion, evento.fecha_inicio, evento.fecha_fin
        )
        if conflictos_sala:
            raise HTTPException(
                status_code=409,
                detail=f"La sala {evento.ubicacion} ya está ocupada: {conflictos_sala[0].titulo}"
            )
    
    # Crear el evento
    nuevo_evento = Evento(
        tipo=evento.tipo,
        titulo=evento.titulo,
        descripcion=evento.descripcion,
        fecha_inicio=evento.fecha_inicio,
        fecha_fin=evento.fecha_fin,
        ubicacion=evento.ubicacion,
        tfg_id=evento.tfg_id,
        participantes=participantes_str,
        creado_por=current_user['id']
    )
    
    db.add(nuevo_evento)
    db.commit()
    db.refresh(nuevo_evento)
    
    return nuevo_evento


@app.get("/calendario/eventos/", response_model=List[schemas_adicionales.EventoResponse])
def listar_eventos(
    tipo: Optional[str] = None,
    participante_id: Optional[str] = None,
    tfg_id: Optional[int] = None,
    fecha_desde: Optional[datetime] = None,
    fecha_hasta: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.get_current_user)
):
    """Lista eventos del calendario con filtros opcionales."""
    query = db.query(Evento)
    
    if tipo:
        query = query.filter(Evento.tipo == tipo.upper())
    
    if participante_id:
        query = query.filter(Evento.participantes.like(f"%{participante_id}%"))
    
    if tfg_id:
        query = query.filter(Evento.tfg_id == tfg_id)
    
    if fecha_desde:
        query = query.filter(Evento.fecha_fin >= fecha_desde)
    
    if fecha_hasta:
        query = query.filter(Evento.fecha_inicio <= fecha_hasta)
    
    query = query.filter(Evento.estado != "CANCELADO")
    query = query.order_by(Evento.fecha_inicio)
    
    return query.all()


@app.post("/calendario/verificar-disponibilidad", response_model=schemas_adicionales.VerificarDisponibilidadResponse)
def verificar_disponibilidad_tribunal(
    request: schemas_adicionales.VerificarDisponibilidadRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente"]))
):
    """Verifica si un tribunal completo está disponible en una fecha."""
    resultado = ValidadorCalendario.verificar_disponibilidad_tribunal(
        db,
        request.presidente_id,
        request.secretario_id,
        request.vocal_id,
        request.fecha_inicio,
        request.fecha_fin
    )
    
    return resultado


@app.post("/calendario/sugerir-fechas", response_model=List[schemas_adicionales.SlotDisponible])
def sugerir_fechas_disponibles(
    request: schemas_adicionales.SugerenciaFechaRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tutor"]))
):
    """Sugiere fechas disponibles para todos los participantes."""
    sugerencias = ValidadorCalendario.sugerir_fechas_disponibles(
        db,
        request.participantes,
        request.fecha_preferida,
        request.duracion_minutos,
        request.dias_busqueda
    )
    
    return sugerencias


@app.patch("/calendario/eventos/{evento_id}", response_model=schemas_adicionales.EventoResponse)
def actualizar_evento(
    evento_id: int,
    datos: schemas_adicionales.EventoUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tutor"]))
):
    """Actualiza un evento existente."""
    evento = db.query(Evento).filter(Evento.id == evento_id).first()
    if not evento:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    
    # Actualizar campos si se proporcionan
    if datos.titulo: evento.titulo = datos.titulo
    if datos.descripcion is not None: evento.descripcion = datos.descripcion
    if datos.ubicacion is not None: evento.ubicacion = datos.ubicacion
    if datos.estado: evento.estado = datos.estado
    
    # Si cambian las fechas, validar conflictos nuevamente
    if datos.fecha_inicio or datos.fecha_fin:
        nuevo_inicio = datos.fecha_inicio or evento.fecha_inicio
        nuevo_fin = datos.fecha_fin or evento.fecha_fin
        
        participantes = parsear_participantes(evento.participantes)
        for participante_id in participantes:
            conflictos = ValidadorCalendario.verificar_conflicto_persona(
                db, participante_id, nuevo_inicio, nuevo_fin, evento_id_excluir=evento_id
            )
            if conflictos:
                raise HTTPException(
                    status_code=409,
                    detail=f"Conflicto al actualizar: {conflictos[0].titulo}"
                )
        
        evento.fecha_inicio = nuevo_inicio
        evento.fecha_fin = nuevo_fin
    
    db.commit()
    db.refresh(evento)
    return evento


@app.delete("/calendario/eventos/{evento_id}")
def cancelar_evento(
    evento_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente"]))
):
    """Cancela (soft delete) un evento."""
    evento = db.query(Evento).filter(Evento.id == evento_id).first()
    if not evento:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    
    evento.estado = "CANCELADO"
    db.commit()
    
    return {"mensaje": "Evento cancelado correctamente"}


# =====================================================
# ENDPOINTS DE ARCHIVOS
# =====================================================

@app.post("/tfgs/{tfg_id}/subir-archivo")
async def subir_archivo(
    tfg_id: int,
    archivo: UploadFile = File(...),
    # Usamos Form() para decirle a FastAPI que busque estos datos en el cuerpo del multipart
    tipo_entrega: str = Form("todos"), 
    comentario: Optional[str] = Form(None),
    # --------------------------
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["estudiante", "tutor"]))
):
    """
    Sube un archivo (entrega) para un TFG.
    Incluye validación automática y versionado.
    """
    # Verificar que el TFG existe
    tfg = db.query(models.TFG).filter(models.TFG.id == tfg_id).first()
    if not tfg:
        raise HTTPException(status_code=404, detail="TFG no encontrado")
    
    # Verificar permisos (solo el alumno o el tutor pueden subir)
    es_alumno = tfg.alumno_id == current_user['id']
    es_tutor = tfg.tutor_id == current_user['id']
    if not (es_alumno or es_tutor):
        raise HTTPException(status_code=403, detail="No tienes permiso para subir archivos a este TFG")
    
    # 1. VALIDAR EL ARCHIVO
    resultado_validacion = await ValidadorArchivos.validar_archivo_completo(archivo, tipo_entrega)
    
    if not resultado_validacion["valido"]:
        raise ArchivoInvalidoError(resultado_validacion["errores"])
    
    # 2. OBTENER SIGUIENTE VERSIÓN
    version = GestorVersiones.obtener_siguiente_version(db, tfg_id)
    
    # 3. GUARDAR EL ARCHIVO FÍSICAMENTE
    ruta_archivo = GestorVersiones.generar_ruta_archivo(tfg_id, version, archivo.filename)
    tamano_bytes = await GestorVersiones.guardar_archivo(archivo, ruta_archivo)
    
    # 4. CREAR REGISTRO EN LA BD
    nueva_entrega = models.Entrega(
        tfg_id=tfg_id,
        ruta_archivo=str(ruta_archivo),
        nombre_original=archivo.filename,
        tipo_archivo=tipo_entrega,
        version=version,
        fecha_entrega=datetime.now() # <--- FORZAMOS LA FECHA para evitar errores de NULL
    )
    
    db.add(nueva_entrega)
    db.commit()
    db.refresh(nueva_entrega)
    
    return {
        "mensaje": "Archivo subido correctamente",
        "entrega_id": nueva_entrega.id,
        "version": version,
        "tamano_mb": round(tamano_bytes / (1024 * 1024), 2),
        "hash": resultado_validacion["metadata"].get("hash", "N/A"),
        "validacion": resultado_validacion
    }


@app.get("/tfgs/{tfg_id}/versiones", response_model=schemas_adicionales.HistorialVersionesResponse)
def listar_versiones_tfg(
    tfg_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.get_current_user)
):
    """Lista todas las versiones (entregas) de un TFG consultando la Base de Datos."""
    # 1. Consultamos la tabla 'entregas' directamente
    entregas = db.query(models.Entrega)\
                 .filter(models.Entrega.tfg_id == tfg_id)\
                 .order_by(models.Entrega.version.desc())\
                 .all()
    
    # 2. Mapeamos los resultados al formato que espera el frontend
    lista_versiones = []
    for e in entregas:
        lista_versiones.append({
            "version": e.version,
            "nombre": e.nombre_original,
            "tipo": e.tipo_archivo,
            "fecha": e.fecha_entrega,
            "ruta": e.ruta_archivo
        })
    
    return {
        "tfg_id": tfg_id,
        "total_versiones": len(lista_versiones),
        "versiones": lista_versiones
    }


@app.get("/tfgs/{tfg_id}/versiones/{version}/descargar")
def descargar_version(
    tfg_id: int,
    version: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["estudiante", "tutor", "tribunal"]))
):
    """Descarga una versión específica buscando la ruta en la Base de Datos."""
    # 1. Buscamos el registro en la BD
    entrega = db.query(models.Entrega).filter(
        models.Entrega.tfg_id == tfg_id, 
        models.Entrega.version == version
    ).first()
    
    if not entrega:
        raise HTTPException(status_code=404, detail=f"Versión {version} no encontrada")
    
    # 2. Servimos el archivo físico
    return FileResponse(
        path=entrega.ruta_archivo,
        filename=entrega.nombre_original,
        media_type='application/octet-stream'
    )


# =====================================================
# ENDPOINTS DE TAREAS ASÍNCRONAS
# =====================================================

@app.post("/async/validar-archivo", response_model=schemas_adicionales.TareaAsyncResponse)
def validar_archivo_async(
    request: schemas_adicionales.IniciarValidacionAsyncRequest,
    current_user: dict = Depends(security.get_current_user)
):
    """Lanza una validación asíncrona de un archivo."""
    # Obtener la ruta del archivo desde la BD
    
    task = tasks.validar_archivo_async.delay(request.archivo_id, "/ruta/al/archivo")
    
    return {
        "task_id": task.id,
        "mensaje": "Validación iniciada",
        "estado_url": f"/async/estado/{task.id}"
    }


@app.post("/async/generar-informe", response_model=schemas_adicionales.TareaAsyncResponse)
def generar_informe_async(
    request: schemas_adicionales.GenerarInformeAsyncRequest,
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tribunal"]))
):
    """Genera un informe de forma asíncrona."""
    task = tasks.generar_informe_async.delay(request.tfg_id, request.tipo_informe)
    
    return {
        "task_id": task.id,
        "mensaje": f"Generación de informe {request.tipo_informe} iniciada",
        "estado_url": f"/async/estado/{task.id}"
    }


@app.get("/async/estado/{task_id}", response_model=schemas_adicionales.EstadoTareaResponse)
def consultar_estado_tarea(task_id: str):
    """Consulta el estado de una tarea asíncrona."""
    from celery.result import AsyncResult
    
    resultado = AsyncResult(task_id, app=tasks.celery_app)
    
    return {
        "task_id": task_id,
        "estado": resultado.state,
        "info": resultado.info if resultado.info else {},
        "completado": resultado.ready(),
        "exitoso": resultado.successful() if resultado.ready() else None
    }


@app.post("/async/notificacion")
def enviar_notificacion(
    notificacion: schemas_adicionales.NotificacionCreate,
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tutor"]))
):
    """Envía una notificación de forma asíncrona."""
    task = tasks.enviar_notificacion.delay(
        notificacion.destinatario_id,
        notificacion.asunto,
        notificacion.mensaje,
        notificacion.tipo
    )
    
    return {
        "mensaje": "Notificación enviada",
        "task_id": task.id
    }


# --- 6. INFORME PRELIMINAR ---
# 5. GENERAR ACTA OFICIAL 
@app.post("/tfgs/{tfg_id}/acta-oficial")
def generar_acta_oficial(
    tfg_id: int, formato: str = Form("pdf"), observaciones: str = Form(""),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tribunal"]))
):
    url = "http://tfg-esb:8090/reporting/tribunal/acta-consolidada"
    payload = {"tfg_id": tfg_id, "observaciones": observaciones, "formato": formato}
    res = requests.post(url, json=payload) 
    
    if res.status_code!=200: raise HTTPException(500, res.text)
    
    media = "text/html" if formato=="html" else "application/pdf"
    # Ajustamos la extensión del archivo descargado
    return Response(content=res.content, media_type=media, headers={"Content-Disposition": f"attachment; filename=Acta.{formato}"})


# --- 6. INFORME PRELIMINAR ---
@app.post("/tfgs/{tfg_id}/informe-preliminar")
def generar_informe_preliminar(
    tfg_id: int, formato: str = Form("pdf"), observaciones: str = Form(""),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tutor"]))
):
    url = "http://tfg-esb:8090/reporting/tutor/informe-preliminar"
    payload = {"tfg_id": tfg_id, "observaciones": observaciones, "formato": formato}
    res = requests.post(url, json=payload)
    
    if res.status_code!=200: raise HTTPException(500, res.text)
    
    media = "text/html" if formato=="html" else "application/pdf"
    return Response(content=res.content, media_type=media, headers={"Content-Disposition": f"attachment; filename=Preliminar.{formato}"})


# --- 7. INFORME INDIVIDUAL ---
@app.post("/tfgs/{tfg_id}/informe-individual")
def generar_informe_individual(
    tfg_id: int, formato: str = Form("pdf"), observaciones: str = Form(""),
    current_user: dict = Depends(security.RoleChecker(["admin_presidente", "tribunal"]))
):
    url = "http://tfg-esb:8090/reporting/tribunal/informe-individual"
    payload = {
        "tfg_id": tfg_id, 
        "miembro_id": current_user['id'], 
        "observaciones": observaciones, 
        "formato": formato
    }
    res = requests.post(url, json=payload)
    
    if res.status_code!=200: raise HTTPException(500, res.text)
    
    media = "text/html" if formato=="html" else "application/pdf"
    return Response(content=res.content, media_type=media, headers={"Content-Disposition": f"attachment; filename=Individual.{formato}"})

@app.get("/tfgs/{tfg_id}/entregas/{version}/justificante")
def descargar_justificante(
    tfg_id: int, version: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(security.RoleChecker(["estudiante", "tutor", "admin_presidente"]))
):
    # 1. Buscar el archivo en la BD
    entrega = db.query(models.Entrega).filter(
        models.Entrega.tfg_id == tfg_id, models.Entrega.version == version
    ).first()
    
    if not entrega: raise HTTPException(404, "Entrega no encontrada")
    
    # 2. Calcular Hash y Tamaño del archivo real
    try:
        ruta_abs = entrega.ruta_archivo # Asegúrate de que sea ruta absoluta
        tamano_bytes = os.path.getsize(ruta_abs)
        tamano_str = f"{round(tamano_bytes / 1024, 2)} KB"
        
        sha256_hash = hashlib.sha256()
        with open(ruta_abs, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        hash_hex = sha256_hash.hexdigest()
        
    except Exception as e:
        raise HTTPException(500, f"Error leyendo archivo físico: {str(e)}")

    # 3. Llamar al Reporting
    url = "http://tfg-esb:8090/reporting/estudiante/justificante-entrega"
    payload = {
        "alumno": current_user['id'], # O el nombre del alumno dueño del TFG
        "nombre_archivo_subido": entrega.nombre_original,
        "tamano_archivo": tamano_str,
        "hash_verificacion": hash_hex
    }
    
    response = requests.post(url, json=payload) # Enviamos JSON
    
    if response.status_code != 200: raise HTTPException(500, "Error generando justificante")
    
    return Response(content=response.content, media_type="application/pdf", 
                    headers={"Content-Disposition": f"attachment; filename=Justificante_v{version}.pdf"})