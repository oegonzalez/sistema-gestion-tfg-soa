import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from jinja2 import Template

# --- FUNCIONES AUXILIARES ---

def get_rutas(nombre_archivo):
    """
    Calcula la ruta absoluta para guardar el PDF en la carpeta 'output'
    independientemente de desde dónde se ejecute el script.
    """
    # 1. Localiza dónde está este archivo codigo.py
    ruta_script = os.path.dirname(os.path.abspath(__file__))
    # 2. Sube un nivel
    ruta_base = os.path.dirname(ruta_script)
    # 3. Define la carpeta output
    ruta_output = os.path.join(ruta_base, "output")
    
    # 4. Crea la carpeta si no existe
    if not os.path.exists(ruta_output):
        os.makedirs(ruta_output)
        
    return os.path.join(ruta_output, nombre_archivo)

def estilo_tabla_base():
    """Devuelve un estilo de tabla gris y profesional común para todos los informes"""
    return TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),       # Encabezado gris
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),  # Texto blanco encabezado
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),              # Centrar todo
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),                 # Alinear primera columna a la izq
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),    # Fuente negrita encabezado
        ('GRID', (0, 0), (-1, -1), 1, colors.black),        # Rejilla negra
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),             # Espacio en encabezado
    ])

# --- 1. INFORME PRELIMINAR (TUTOR) ---
def crear_informe_preliminar(nombre_archivo, datos):
    ruta_pdf = get_rutas(nombre_archivo)
    pdf = SimpleDocTemplate(ruta_pdf, pagesize=A4)
    contenido = []
    estilos = getSampleStyleSheet()

    # Título
    contenido.append(Paragraph("<b>INFORME PRELIMINAR DEL TUTOR</b>", estilos['Title']))
    contenido.append(Spacer(1, 20))

    # Información
    texto = f"""
    <b>Tutor:</b> {datos['tutor']}<br/>
    <b>Alumno:</b> {datos['alumno']}<br/>
    <b>Fecha:</b> {datetime.now().strftime("%d/%m/%Y")}<br/>
    <b>Decisión:</b> {datos['decision']} (Visto Bueno)<br/><br/>
    <b>Observaciones del Tutor:</b><br/>
    {datos['observaciones']}
    """
    contenido.append(Paragraph(texto, estilos['Normal']))
    
    # Firma
    contenido.append(Spacer(1, 60))
    contenido.append(Paragraph("__________________________<br/>Firma del Tutor", estilos['Normal']))

    # Generar
    try:
        pdf.build(contenido)
        print(f"Informe Preliminar generado: {ruta_pdf}")
        return ruta_pdf
    except Exception as e:
        print(f"Error: {e}")

# --- 2. INFORME INDIVIDUAL (MIEMBRO TRIBUNAL) ---
def crear_informe_individual(nombre_archivo, datos):
    ruta_pdf = get_rutas(nombre_archivo)
    pdf = SimpleDocTemplate(ruta_pdf, pagesize=A4)
    contenido = []
    estilos = getSampleStyleSheet()

    contenido.append(Paragraph(f"<b>EVALUACIÓN INDIVIDUAL - TFG</b>", estilos['Title']))
    contenido.append(Spacer(1, 10))
    
    info = f"<b>Miembro del Tribunal:</b> {datos['miembro_tribunal']}<br/><b>Alumno Evaluado:</b> {datos['alumno']}"
    contenido.append(Paragraph(info, estilos['Normal']))
    contenido.append(Spacer(1, 20))

    # Tabla de evaluación
    data_tabla = [['Criterio Evaluado', 'Comentario', 'Nota']]
    for item in datos['evaluacion']:
        comentario = item.get('comentario', '-') or '-'
        data_tabla.append([item['criterio'], comentario, str(item['nota'])])

    t = Table(data_tabla, colWidths=[150, 230, 60])
    t.setStyle(estilo_tabla_base())
    contenido.append(t)
    
    # --- OBSERVACIONES ADICIONALES ---
    if datos.get('observaciones'):
        contenido.append(Spacer(1, 20))
        contenido.append(Paragraph("<b>Observaciones Adicionales del Evaluador:</b>", estilos['Heading4']))
        contenido.append(Paragraph(datos['observaciones'], estilos['Normal']))
    # ----------------------------------------

    contenido.append(Spacer(1, 40))
    contenido.append(Paragraph("__________________________<br/>Firma del Miembro del Tribunal", estilos['Normal']))

    try:
        pdf.build(contenido)
        return ruta_pdf
    except Exception as e: print(f"Error: {e}")

# --- 3. ACTA CONSOLIDADA ---
def crear_acta_consolidada(nombre_archivo, datos):
    ruta_pdf = get_rutas(nombre_archivo)
    pdf = SimpleDocTemplate(ruta_pdf, pagesize=A4)
    contenido = []
    estilos = getSampleStyleSheet()

    contenido.append(Paragraph("<b>ACTA FINAL DE CALIFICACIÓN</b>", estilos['Title']))
    contenido.append(Spacer(1, 10))
    contenido.append(Paragraph(f"<b>Alumno:</b> {datos['alumno']}", estilos['Normal']))
    contenido.append(Spacer(1, 20))
    
    # Tabla
    data_tabla = [['Criterio (Rubrica Global)', 'Peso', 'Nota Media']]
    nota_final = 0
    for item in datos['medias']:
        nota_ponderada = item['nota_media'] * (item['peso'] / 100)
        nota_final += nota_ponderada
        data_tabla.append([item['criterio'], f"{item['peso']}%", f"{item['nota_media']:.2f}"])
    
    data_tabla.append(['', 'NOTA FINAL ACTA:', f"{nota_final:.2f}"])
    t = Table(data_tabla, colWidths=[250, 80, 100])
    estilo = estilo_tabla_base()
    estilo.add('FONTNAME', (-1, -1), (-1, -1), 'Helvetica-Bold')
    estilo.add('BACKGROUND', (-1, -1), (-1, -1), colors.lightgrey)
    t.setStyle(estilo)
    contenido.append(t)
    contenido.append(Spacer(1, 20))

    # --- ZONA DE COMENTARIOS MEJORADA ---
    contenido.append(Paragraph("<b>Comentarios y Observaciones Finales:</b>", estilos['Heading2']))
    
    # Comentarios automáticos (generados por sistema)
    if 'comentarios_generales' in datos and datos['comentarios_generales']:
        for com in datos['comentarios_generales']:
            contenido.append(Paragraph(f"• {com}", estilos['Normal']))
    
    # Observaciones manuales (escritas por el usuario)
    if datos.get('observaciones'):
        contenido.append(Spacer(1, 10))
        contenido.append(Paragraph(f"<b>Nota del Presidente:</b> {datos['observaciones']}", estilos['Normal']))
    # ------------------------------------

    contenido.append(Spacer(1, 40))
    contenido.append(Paragraph("__________________________<br/>Firma del Presidente del Tribunal", estilos['Normal']))

    try:
        pdf.build(contenido)
        return ruta_pdf
    except Exception as e: print(f"Error: {e}")

# --- 4. JUSTIFICANTE DE ENTREGA ---
def crear_justificante_entrega(nombre_archivo, datos):
    ruta_pdf = get_rutas(nombre_archivo)
    pdf = SimpleDocTemplate(ruta_pdf, pagesize=A4)
    contenido = []
    estilos = getSampleStyleSheet()

    titulo = Paragraph("JUSTIFICANTE DE ENTREGA DIGITAL", estilos['Title'])
    contenido.append(titulo)
    contenido.append(Spacer(1, 30))

    fecha_actual = datetime.now().strftime("%d/%m/%Y a las %H:%M:%S")
    
    texto_certificacion = f"""
    Se certifica la recepción del siguiente material en la plataforma del TFG:
    <br/><br/>
    <b>Estudiante:</b> {datos['alumno']}<br/>
    <b>Archivo recibido:</b> {datos['nombre_archivo_subido']}<br/>
    <b>Tamaño:</b> {datos['tamano_archivo']}<br/>
    <b>Sello de tiempo:</b> {fecha_actual}<br/>
    <br/>
    """
    p = Paragraph(texto_certificacion, estilos['Normal'])

    # Hash de seguridad
    codigo_hash = f"HASH SHA-256: {datos['hash_verificacion']}"
    p_hash = Paragraph(f"<font color='blue' size=8>{codigo_hash}</font>", estilos['Normal'])

    # Marco decorativo
    data_borde = [[p], [p_hash]]
    tabla_borde = Table(data_borde, colWidths=[400])
    estilo_borde = TableStyle([
        ('BOX', (0, 0), (-1, -1), 2, colors.darkblue),
        ('BACKGROUND', (0, 0), (-1, -1), colors.aliceblue),
        ('PADDING', (0, 0), (-1, -1), 15),
    ])
    tabla_borde.setStyle(estilo_borde)
    
    contenido.append(tabla_borde)
    contenido.append(Spacer(1, 20))
    contenido.append(Paragraph("Conserve este resguardo como prueba de entrega.", estilos['Italic']))

    try:
        pdf.build(contenido)
        print(f"Justificante generado: {ruta_pdf}")
        return ruta_pdf
    except Exception as e:
        print(f"Error: {e}")

def exportar_acta_html(nombre_archivo, datos):
    # 1. Definimos la Plantilla HTML 
    plantilla_html = """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Acta {{ alumno }}</title>
        <style>
            body { font-family: Arial, sans-serif; padding: 40px; }
            h1 { color: #2c3e50; text-align: center; border-bottom: 2px solid #2c3e50; }
            .info { background: #f9f9f9; padding: 15px; border-radius: 5px; margin-bottom: 20px; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
            th { background-color: #2c3e50; color: white; }
            .nota-final { font-weight: bold; font-size: 1.2em; background-color: #ecf0f1; }
            .firmas { margin-top: 60px; text-align: center; }
        </style>
    </head>
    <body>
        <h1>ACTA DE CALIFICACIÓN TFG</h1>
        
        <div class="info">
            <p><strong>Alumno:</strong> {{ alumno }}</p>
            <p><strong>Fecha:</strong> {{ fecha }}</p>
        </div>

        <table>
            <thead>
                <tr>
                    <th>Criterio</th>
                    <th>Peso</th>
                    <th>Nota Media</th>
                </tr>
            </thead>
            <tbody>
                {% for item in medias %}
                <tr>
                    <td>{{ item.criterio }}</td>
                    <td>{{ item.peso }}%</td>
                    <td>{{ item.nota_media }}</td>
                </tr>
                {% endfor %}
                <tr class="nota-final">
                    <td colspan="2" style="text-align: right;">NOTA FINAL:</td>
                    <td>{{ nota_total }}</td>
                </tr>
            </tbody>
        </table>

        <h3>Comentarios del Tribunal:</h3>
        <ul>
        {% for com in comentarios_generales %}
            <li>{{ com }}</li>
        {% endfor %}
        </ul>

        <div class="firmas">
            <p>__________________________</p>
            <p>Firma del Presidente del Tribunal</p>
        </div>
    </body>
    </html>
    """

    # 2. Calculamos la nota final 
    nota_total = 0
    for item in datos['medias']:
        nota_total += item['nota_media'] * (item['peso'] / 100)

    # 3. "Cocinamos" el HTML mezclando datos y plantilla
    template = Template(plantilla_html)
    html_renderizado = template.render(
        alumno=datos['alumno'],
        medias=datos['medias'],
        comentarios_generales=datos.get('comentarios_generales', []),
        nota_total=f"{nota_total:.2f}",
        fecha=datetime.now().strftime("%d/%m/%Y")
    )

    # 4. Guardamos el archivo .html
    ruta_archivo = get_rutas(nombre_archivo) # Usamos función auxiliar
    with open(ruta_archivo, "w", encoding="utf-8") as f:
        f.write(html_renderizado)
    
    print(f"HTML generado: {ruta_archivo}")
    return ruta_archivo

def exportar_preliminar_html(nombre_archivo, datos):
    plantilla_html = """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Preliminar {{ alumno }}</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; padding: 40px; background-color: #f4f4f4; }
            .container { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 0 10px rgba(0,0,0,0.1); max-width: 800px; margin: auto; }
            h1 { color: #2980b9; border-bottom: 2px solid #2980b9; padding-bottom: 10px; }
            .dato-fila { margin-bottom: 10px; font-size: 1.1em; }
            .label { font-weight: bold; color: #555; width: 150px; display: inline-block; }
            .caja-decision { 
                background-color: #e8f8f5; border-left: 5px solid #2ecc71; 
                padding: 15px; margin: 20px 0; font-size: 1.2em; color: #27ae60; font-weight: bold; 
            }
            .observaciones { background-color: #f9f9f9; padding: 15px; border: 1px solid #ddd; border-radius: 4px; }
            .firma { margin-top: 50px; text-align: right; border-top: 1px solid #ccc; width: 200px; float: right; padding-top: 10px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>INFORME PRELIMINAR DEL TUTOR</h1>
            
            <div class="dato-fila"><span class="label">Alumno:</span> {{ alumno }}</div>
            <div class="dato-fila"><span class="label">Tutor:</span> {{ tutor }}</div>
            <div class="dato-fila"><span class="label">Fecha:</span> {{ fecha }}</div>

            <div class="caja-decision">
                DECISIÓN: {{ decision }}
            </div>

            <h3>Observaciones y Comentarios:</h3>
            <div class="observaciones">
                {{ observaciones }}
            </div>

            <br style="clear:both;"/>
            <div class="firma">
                Firma del Tutor
            </div>
        </div>
    </body>
    </html>
    """
    
    template = Template(plantilla_html)
    html_renderizado = template.render(
        alumno=datos['alumno'],
        tutor=datos['tutor'],
        decision=datos['decision'],
        observaciones=datos['observaciones'],
        fecha=datetime.now().strftime("%d/%m/%Y")
    )

    ruta_archivo = get_rutas(nombre_archivo)
    with open(ruta_archivo, "w", encoding="utf-8") as f:
        f.write(html_renderizado)
    print(f"HTML Preliminar generado: {ruta_archivo}")
    return ruta_archivo

# --- 7. EXPORTAR INDIVIDUAL A HTML ---
def exportar_individual_html(nombre_archivo, datos):
    plantilla_html = """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Individual {{ alumno }}</title>
        <style>
            body { font-family: Arial, sans-serif; padding: 40px; }
            h1 { color: #8e44ad; text-align: center; }
            .header { background-color: #fdf2e9; padding: 15px; border-left: 4px solid #d35400; margin-bottom: 20px; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th { background-color: #8e44ad; color: white; padding: 10px; text-align: left; }
            td { border: 1px solid #ddd; padding: 10px; }
            tr:nth-child(even) { background-color: #f2f2f2; }
            .nota { font-weight: bold; color: #d35400; text-align: center; }
        </style>
    </head>
    <body>
        <h1>EVALUACIÓN INDIVIDUAL</h1>
        
        <div class="header">
            <p><strong>Miembro del Tribunal:</strong> {{ miembro_tribunal }}</p>
            <p><strong>Alumno Evaluado:</strong> {{ alumno }}</p>
        </div>

        <table>
            <thead>
                <tr>
                    <th>Criterio</th>
                    <th>Comentario</th>
                    <th style="text-align:center">Nota</th>
                </tr>
            </thead>
            <tbody>
                {% for item in evaluacion %}
                <tr>
                    <td>{{ item.criterio }}</td>
                    <td>{{ item.comentario }}</td>
                    <td class="nota">{{ item.nota }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        
        <p style="margin-top: 40px; font-style: italic;">Documento generado automáticamente por el sistema de gestión de TFG.</p>
    </body>
    </html>
    """

    template = Template(plantilla_html)
    html_renderizado = template.render(
        alumno=datos['alumno'],
        miembro_tribunal=datos['miembro_tribunal'],
        evaluacion=datos['evaluacion']
    )

    ruta_archivo = get_rutas(nombre_archivo)
    with open(ruta_archivo, "w", encoding="utf-8") as f:
        f.write(html_renderizado)
    print(f"HTML Individual generado: {ruta_archivo}")
    return ruta_archivo