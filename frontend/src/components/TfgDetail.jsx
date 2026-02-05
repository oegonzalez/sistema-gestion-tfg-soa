import { useState, useEffect } from 'react';
import { tfgService } from '../api/tfgService'; 
import { calendarService } from '../api/calendarService';
import EvaluationForm from './EvaluationForm';
import { isAdmin, getUserInfo } from '../security/auth'; 

const TfgDetail = ({ tfg, onClose }) => {
  const [currentTfg, setCurrentTfg] = useState(tfg);
  const [evaluaciones, setEvaluaciones] = useState([]);
  const [file, setFile] = useState(null);
  const [versiones, setVersiones] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [showEvaluacion, setShowEvaluacion] = useState(false);
  
  const [formatoActa, setFormatoActa] = useState("pdf");

  // --- NUEVOS ESTADOS PARA OBSERVACIONES ---
  const [obsPreliminar, setObsPreliminar] = useState("");
  const [obsIndividual, setObsIndividual] = useState("");
  const [obsActa, setObsActa] = useState("");

  const [showAdminPanel, setShowAdminPanel] = useState(false);
  const [tutorIdInput, setTutorIdInput] = useState("");
  const [tribunalInput, setTribunalInput] = useState({ presidente: "", secretario: "", vocal: "", fecha: "" });

  const esAdmin = isAdmin(); 
  const userInfo = getUserInfo();

  useEffect(() => {
    refreshData();
    if (currentTfg) {
        setTutorIdInput(currentTfg.tutor_id || "");
        setTribunalInput({
            presidente: currentTfg.presidente_id || "",
            secretario: currentTfg.secretario_id || "",
            vocal: currentTfg.vocal_id || "",
            fecha: currentTfg.fecha_defensa ? currentTfg.fecha_defensa.slice(0, 16) : ""
        });
    }
  }, [tfg, currentTfg]);

  const refreshData = async () => {
    try {
      const dataFiles = await tfgService.getVersions(tfg.id);
      setVersiones(dataFiles.versiones || []);
      try {
        const dataEval = await tfgService.getEvaluations(tfg.id);
        setEvaluaciones(dataEval);
      } catch (e) { console.log("Sin evaluaciones"); }
    } catch (error) { console.error(error); }
  };

  const descargarBlob = (blob, nombre) => {
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url; link.download = nombre;
      document.body.appendChild(link); link.click(); link.remove(); window.URL.revokeObjectURL(url);
  };

  // --- FUNCIONES JUSTIFICANTE ---
  const handleDownloadJustificante = async (version) => {
      try {
          const blob = await tfgService.downloadJustificante(currentTfg.id, version);
          descargarBlob(blob, `Justificante_Entrega_v${version}.pdf`);
      } catch(e) { alert("Error descargando justificante."); }
  };

  // --- INFORMES CON OBSERVACIONES ---
  const handleDescargarActa = async () => {
    if (currentTfg.estado !== 'EVALUADO' && !confirm("¿Generar acta provisional?")) return;
    try {
      const blob = await tfgService.downloadActa(currentTfg.id, formatoActa, obsActa);
      descargarBlob(blob, `Acta_Oficial.${formatoActa}`);
    } catch (error) { alert("Error generando Acta."); }
  };

  const handleInformePreliminar = async () => {
    try {
        const blob = await tfgService.downloadInformePreliminar(currentTfg.id, formatoActa, obsPreliminar);
        descargarBlob(blob, `Preliminar.${formatoActa}`);
    } catch(e) { alert("Solo Tutor/Admin."); }
  };

  const handleInformeIndividual = async () => {
    try {
        const blob = await tfgService.downloadInformeIndividual(currentTfg.id, formatoActa, obsIndividual);
        descargarBlob(blob, `Individual.${formatoActa}`);
    } catch(e) { alert("Debes ser tribunal."); }
  };

  // --- FUNCIONES GESTIÓN Y ADMIN ---
  const handleStatusChange = async (nuevoEstado) => {
    try {
      await tfgService.update(currentTfg.id, { estado: nuevoEstado });
      setCurrentTfg({ ...currentTfg, estado: nuevoEstado });
      alert(`✅ Estado cambiado a ${nuevoEstado}`);
    } catch (error) { alert("Error al cambiar estado"); }
  };

  const handleAsignarTutor = async () => {
      if(!tutorIdInput) return alert("Escribe el ID del tutor");
      try {
          await tfgService.assignTutor(currentTfg.id, tutorIdInput);
          alert("✅ Tutor asignado");
          setCurrentTfg({...currentTfg, tutor_id: tutorIdInput, estado: "ASIGNADO"});
      } catch(e) { alert("Error asignando tutor"); }
  };

  // --- FUNCIONES DE CALENDARIO ---
  const verificarDisponibilidad = async () => {
    const { presidente, secretario, vocal, fecha } = tribunalInput;
    if(!presidente || !fecha) return alert("Introduce al menos Presidente y Fecha.");
    try {
        const fin = new Date(new Date(fecha).getTime() + 60*60*1000).toISOString();
        const res = await calendarService.checkAvailability(presidente, secretario, vocal, fecha, fin);
        if (res.disponible) alert("✅ ¡Todos disponibles!");
        else alert(`⚠️ Conflicto detectado:\n${JSON.stringify(res.conflictos)}`);
    } catch (e) { alert("Error verificando disponibilidad"); }
  };

  const sugerirFecha = async () => {
    const { presidente, secretario, vocal } = tribunalInput;
    const parts = [presidente, secretario, vocal].filter(Boolean);
    if(parts.length === 0) return alert("Introduce miembros del tribunal primero");
    try {
        const slots = await calendarService.suggestSlots(parts, new Date().toISOString());
        if(slots.length > 0) {
            if(confirm(`📅 Fecha sugerida: ${new Date(slots[0].inicio).toLocaleString()}. ¿Usar?`)) {
                // Formateamos para el input datetime-local
                setTribunalInput({...tribunalInput, fecha: slots[0].inicio.slice(0,16)});
            }
        } else alert("No se encontraron huecos esta semana.");
    } catch(e) { alert("Error buscando fechas"); }
  };

  const handleAsignarTribunal = async () => {
      if (!tribunalInput.fecha) return alert("Debes seleccionar una fecha");
      try {
          await tfgService.assignTribunal(currentTfg.id, {
              presidente_id: tribunalInput.presidente, secretario_id: tribunalInput.secretario, vocal_id: tribunalInput.vocal, fecha_defensa: tribunalInput.fecha
          });
          try {
            const inicio = new Date(tribunalInput.fecha);
            const fin = new Date(inicio.getTime() + 60 * 60 * 1000); 
            await calendarService.createEvent({
                tipo: 'DEFENSA', titulo: `Defensa TFG: ${currentTfg.titulo}`, descripcion: 'Defensa oficial',
                fecha_inicio: inicio.toISOString(), fecha_fin: fin.toISOString(), ubicacion: 'Sala de Grados',
                tfg_id: currentTfg.id, participantes: [tribunalInput.presidente, tribunalInput.secretario, tribunalInput.vocal]
            });
            alert("✅ Tribunal asignado y Evento creado");
          } catch (calError) { alert("⚠️ Tribunal asignado, pero error en calendario."); }
          setCurrentTfg({...currentTfg, estado: "DEFENSA"});
      } catch(e) { alert("Error asignando tribunal."); }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    try {
      await tfgService.uploadFile(currentTfg.id, file, "documento");
      alert("✅ Archivo subido");
      setFile(null); e.target.reset(); refreshData();
    } catch (error) { alert(`❌ Error: ${error.response?.data?.detail || "Error subiendo"}`); }
    finally { setUploading(false); }
  };

  const descargarArchivo = (version, nombre) => {
    tfgService.downloadVersion(currentTfg.id, version).then((blob) => { descargarBlob(blob, nombre); }).catch(e => alert("Error descargando"));
  };

  const notaMedia = evaluaciones.length > 0 ? (evaluaciones.reduce((acc, curr) => acc + curr.nota, 0) / evaluaciones.length).toFixed(2) : null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-2xl w-full max-w-5xl overflow-hidden max-h-[90vh] overflow-y-auto">
        
        {/* CABECERA */}
        <div className="bg-blue-700 p-4 flex justify-between items-center text-white sticky top-0 z-10 shadow-md">
          <div className="flex items-center gap-3">
             <h2 className="text-xl font-bold truncate">{currentTfg.titulo}</h2>
             {notaMedia && <span className="bg-white text-blue-800 px-3 py-1 rounded-full text-sm font-bold">Nota: {notaMedia} 🌟</span>}
          </div>
          <button onClick={onClose} className="text-white hover:text-gray-300 font-bold text-2xl px-2">&times;</button>
        </div>

        <div className="p-6 grid grid-cols-1 lg:grid-cols-2 gap-8 bg-gray-50">
          
          {/* IZQUIERDA */}
          <div className="space-y-6">
            
            {/* ZONA ADMIN */}
            {esAdmin && (
               <div className="bg-purple-50 p-4 rounded-lg border border-purple-200 shadow-sm">
                   <div className="flex justify-between items-center cursor-pointer" onClick={()=>setShowAdminPanel(!showAdminPanel)}>
                       <h3 className="font-bold text-purple-800">🛠️ Zona Administrativa</h3>
                       <span className="text-xs text-purple-600">{showAdminPanel?'▲ Ocultar':'▼ Desplegar'}</span>
                   </div>
                   {showAdminPanel && (
                       <div className="mt-4 space-y-4 animate-fadeIn">
                           <div className="bg-white p-3 rounded border border-purple-100">
                               <label className="text-xs font-bold text-gray-500 uppercase">Tutor</label>
                               <div className="flex gap-2 mt-1"><input className="border p-1 rounded text-sm w-full" value={tutorIdInput} onChange={e=>setTutorIdInput(e.target.value)} placeholder="ID Tutor"/><button onClick={handleAsignarTutor} className="bg-purple-600 text-white px-2 rounded text-xs">OK</button></div>
                           </div>
                           
                           {/* CONFIGURACIÓN TRIBUNAL (CON BOTONES IA) */}
                           <div className="bg-white p-3 rounded border border-purple-100">
                               <label className="text-xs font-bold text-gray-500 uppercase">Configurar Tribunal</label>
                               <div className="grid gap-2 mt-1">
                                   <input className="border p-1 text-sm" placeholder="Presidente" value={tribunalInput.presidente} onChange={e=>setTribunalInput({...tribunalInput, presidente:e.target.value})}/>
                                   <input className="border p-1 text-sm" placeholder="Secretario" value={tribunalInput.secretario} onChange={e=>setTribunalInput({...tribunalInput, secretario:e.target.value})}/>
                                   <input className="border p-1 text-sm" placeholder="Vocal" value={tribunalInput.vocal} onChange={e=>setTribunalInput({...tribunalInput, vocal:e.target.value})}/>
                                   
                                   {/* FILA FECHA + SUGERIR */}
                                   <div className="flex gap-2">
                                       <input type="datetime-local" className="border p-1 text-sm flex-1" value={tribunalInput.fecha} onChange={e=>setTribunalInput({...tribunalInput, fecha:e.target.value})}/>
                                       <button onClick={sugerirFecha} className="bg-yellow-500 text-white px-2 rounded text-xs whitespace-nowrap">✨ Sugerir</button>
                                   </div>

                                   {/* FILA BOTONES ACCIÓN */}
                                   <div className="flex gap-2 mt-1">
                                       <button onClick={verificarDisponibilidad} className="flex-1 bg-gray-200 text-gray-700 py-1 text-xs rounded hover:bg-gray-300">🔍 Verificar Hueco</button>
                                       <button onClick={handleAsignarTribunal} className="flex-1 bg-purple-600 text-white py-1 text-xs rounded font-bold hover:bg-purple-700">📅 Asignar Definitivo</button>
                                   </div>
                               </div>
                           </div>
                       </div>
                   )}
               </div>
            )}

            {/* GESTIÓN DEL PROYECTO */}
            <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
                <h3 className="font-bold text-gray-800 border-b pb-2 mb-3">📂 Gestión del Proyecto</h3>
                <div className="space-y-3 text-sm">
                    <p><span className="font-semibold">Área:</span> {currentTfg.area}</p>
                    <p><span className="font-semibold">Tutor ID:</span> {currentTfg.tutor_id || <span className="text-gray-400">Sin asignar</span>}</p>
                    
                    <div className="flex items-center gap-2">
                      <span className="font-semibold">Estado Actual:</span>
                      <select 
                        value={currentTfg.estado || "PROPUESTA"}
                        onChange={(e) => handleStatusChange(e.target.value)}
                        className={`font-bold py-1 px-3 rounded border cursor-pointer outline-none transition
                          ${currentTfg.estado === 'EVALUADO' ? 'bg-green-100 text-green-800 border-green-300' : 
                            currentTfg.estado === 'ASIGNADO' ? 'bg-yellow-100 text-yellow-800 border-yellow-300' : 'bg-gray-100'}`}
                      >
                        <option value="PROPUESTA">PROPUESTA</option>
                        <option value="ASIGNADO">ASIGNADO</option>
                        <option value="PENDIENTE_DEFENSA">PENDIENTE DEFENSA</option>
                        <option value="EVALUADO">✅ EVALUADO</option>
                      </select>
                    </div>
                </div>
            </div>

            {/* DOCUMENTACIÓN E INFORMES */}
            <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
                <h3 className="font-bold text-gray-800 mb-3 border-b pb-2">📄 Documentación Oficial</h3>
                <div className="space-y-4">
                    
                    {/* Informe Preliminar */}
                    <div className="bg-blue-50 p-3 rounded border border-blue-100">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs font-bold text-blue-800">Informe Preliminar (Tutor)</span>
                            <button onClick={handleInformePreliminar} className="bg-blue-600 text-white px-2 py-1 text-xs rounded hover:bg-blue-700">⬇ Descargar</button>
                        </div>
                        <textarea placeholder="Observaciones..." className="w-full text-xs p-2 border rounded h-16 resize-none" value={obsPreliminar} onChange={(e) => setObsPreliminar(e.target.value)}/>
                    </div>

                    {/* Informe Individual */}
                    <div className="bg-purple-50 p-3 rounded border border-purple-100">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs font-bold text-purple-800">Mi Informe Individual</span>
                            <button onClick={handleInformeIndividual} className="bg-purple-600 text-white px-2 py-1 text-xs rounded hover:bg-purple-700">⬇ Descargar</button>
                        </div>
                        <textarea placeholder="Comentarios privados..." className="w-full text-xs p-2 border rounded h-16 resize-none" value={obsIndividual} onChange={(e) => setObsIndividual(e.target.value)}/>
                    </div>

                    {/* Acta Consolidada */}
                    <div className="bg-red-50 p-3 rounded border border-red-100">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs font-bold text-red-800">Acta Oficial Consolidada</span>
                            <button onClick={handleDescargarActa} className="bg-red-600 text-white px-2 py-1 text-xs rounded hover:bg-red-700">⬇ Descargar</button>
                        </div>
                        <textarea placeholder="Observaciones finales..." className="w-full text-xs p-2 border rounded h-16 resize-none" value={obsActa} onChange={(e) => setObsActa(e.target.value)}/>
                    </div>

                    <div className="flex justify-end text-xs text-gray-500 gap-2">
                        <span>Formato:</span>
                        <select value={formatoActa} onChange={(e)=>setFormatoActa(e.target.value)} className="border rounded bg-gray-50">
                            <option value="pdf">PDF</option>
                            <option value="html">HTML</option>
                        </select>
                    </div>
                </div>
            </div>

            {/* CALIFICACIONES */}
            <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
               <div className="flex justify-between items-center mb-4 border-b pb-2">
                 <h3 className="font-bold text-gray-800">📊 Calificaciones</h3>
                 <button onClick={() => setShowEvaluacion(!showEvaluacion)} className="text-xs bg-indigo-600 text-white px-3 py-1 rounded hover:bg-indigo-700 transition">
                   {showEvaluacion ? "Cancelar" : "+ Nueva Nota"}
                 </button>
               </div>
               {showEvaluacion && <div className="mb-4 bg-indigo-50 p-3 rounded"><EvaluationForm tfgId={currentTfg.id} onClose={() => { setShowEvaluacion(false); refreshData(); }} /></div>}
               {evaluaciones.length === 0 ? <p className="text-gray-400 text-sm text-center">Sin notas.</p> : (
                 <table className="w-full text-sm text-left">
                   <thead className="bg-gray-100 text-gray-600"><tr><th className="p-2">Criterio</th><th className="p-2">Nota</th><th className="p-2">Comentario</th></tr></thead>
                   <tbody className="divide-y">
                     {evaluaciones.map((eva, idx) => (
                       <tr key={idx}><td className="p-2">#{eva.rubrica_id}</td><td className="p-2 font-bold">{eva.nota}</td><td className="p-2 italic truncate">{eva.comentario}</td></tr>
                     ))}
                   </tbody>
                 </table>
               )}
            </div>

          </div>

          {/* DERECHA (ENTREGAS + JUSTIFICANTE) */}
          <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200 h-fit">
            <h3 className="font-bold text-gray-800 mb-4 border-b pb-2">📦 Entregas</h3>
            <form onSubmit={handleUpload} className="mb-4 bg-gray-50 p-3 rounded border border-dashed border-gray-300">
              <input type="file" onChange={(e) => setFile(e.target.files[0])} className="w-full text-xs mb-2" />
              <button type="submit" disabled={!file || uploading} className="w-full bg-blue-600 text-white py-1 rounded text-xs font-bold">
                {uploading ? "Subiendo..." : "Subir Archivo"}
              </button>
            </form>
            
            <div className="max-h-80 overflow-y-auto space-y-2">
              {versiones.map((v) => (
                <div key={v.version} className="p-2 border rounded hover:bg-gray-50 flex justify-between items-center">
                  <div className="truncate pr-2 w-2/3">
                    <p className="text-sm font-medium text-gray-700 truncate">{v.nombre}</p>
                    <p className="text-xs text-gray-400">v{v.version} • {new Date(v.fecha).toLocaleDateString()}</p>
                  </div>
                  <div className="flex gap-1">
                      <button onClick={() => descargarArchivo(v.version, v.nombre)} className="bg-gray-200 text-gray-600 p-1.5 rounded hover:bg-gray-300" title="Descargar Archivo">⬇</button>
                      <button onClick={() => handleDownloadJustificante(v.version)} className="bg-yellow-100 text-yellow-700 p-1.5 rounded hover:bg-yellow-200 border border-yellow-300" title="Justificante">📜</button>
                  </div>
                </div>
              ))}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};

export default TfgDetail;