import { useState, useEffect } from 'react';
import api from '../api/axiosConfig';

const EvaluationForm = ({ tfgId, onClose }) => {
  const [rubricas, setRubricas] = useState([]);
  const [notas, setNotas] = useState({}); // { rubrica_id: nota }
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    cargarRubrica();
  }, []);

  const cargarRubrica = async () => {
    try {
      // Pedimos la rúbrica de "Ingeniería Informática" (o la carrera del TFG)
      const res = await api.get("/rubricas/Ingeniería Informática");
      setRubricas(res.data);
    } catch (error) {
      alert("Error cargando rúbrica. ¿Has pulsado el botón morado de inicializar?");
    } finally {
      setLoading(false);
    }
  };

  const enviarEvaluacion = async () => {
    // Validar que hay notas
    if (Object.keys(notas).length === 0) {
      alert("Por favor, introduce al menos una nota.");
      return;
    }

    // Convertimos el objeto notas al formato que pide el backend
    const payload = {
      notas: Object.entries(notas).map(([rubricaId, valor]) => ({
        rubrica_id: parseInt(rubricaId),
        nota: parseFloat(valor),
        comentario: "Evaluado desde Frontend"
      }))
    };

    try {
      await api.post(`/tfgs/${tfgId}/evaluar`, payload);
      alert("✅ Evaluación guardada correctamente");
      onClose(); // Cerramos el formulario al terminar
    } catch (error) {
      alert("❌ Error: " + (error.response?.data?.detail || error.message));
    }
  };

  if (loading) return <div className="p-4 text-center">Cargando criterios... ⏳</div>;
  if (rubricas.length === 0) return <div className="p-4 text-red-500 text-center">No hay rúbricas definidas. Pulsa el botón morado del inicio.</div>;

  return (
    <div className="bg-blue-50 p-4 rounded-lg border border-blue-100 mt-4 animate-fadeIn shadow-inner">
      <div className="flex justify-between items-center mb-4 border-b border-blue-200 pb-2">
        <h3 className="font-bold text-lg text-blue-800">📋 Hoja de Evaluación</h3>
        <span className="text-xs bg-blue-200 text-blue-800 px-2 py-1 rounded">Tribunal</span>
      </div>
      
      <div className="space-y-3">
        {rubricas.map((r) => (
          <div key={r.id} className="flex justify-between items-center bg-white p-3 rounded border border-blue-100 shadow-sm">
            <div className="flex-1 mr-4">
              <p className="font-bold text-gray-800 text-sm">{r.criterio}</p>
              <p className="text-xs text-gray-500">{r.descripcion} • Peso: {(r.peso * 100).toFixed(0)}%</p>
            </div>
            <div className="flex items-center gap-2">
              <input 
                type="number" 
                min="0" max="10" step="0.1"
                placeholder="-"
                className="w-16 p-2 border border-gray-300 rounded text-center font-bold text-lg focus:ring-2 focus:ring-blue-500 outline-none"
                onChange={(e) => setNotas({ ...notas, [r.id]: e.target.value })}
              />
              <span className="text-gray-400 text-xs">/10</span>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-6 flex justify-end gap-3 pt-2 border-t border-blue-200">
        <button 
          onClick={onClose} 
          className="px-4 py-2 text-gray-600 hover:text-gray-800 font-medium text-sm"
        >
          Cancelar
        </button>
        <button 
          onClick={enviarEvaluacion}
          className="bg-blue-600 text-white px-6 py-2 rounded shadow hover:bg-blue-700 font-bold transition transform hover:scale-105"
        >
          Enviar Calificación
        </button>
      </div>
    </div>
  );
};

export default EvaluationForm;