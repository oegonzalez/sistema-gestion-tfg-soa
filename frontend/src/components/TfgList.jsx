import { useEffect, useState } from 'react';
import { tfgService } from '../api/tfgService';
import TfgForm from './TfgForm';      // Formulario para CREAR
import TfgDetail from './TfgDetail';  // Modal para VER DETALLES Y SUBIR ARCHIVOS

const TfgList = () => {
  const [tfgs, setTfgs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Estado para controlar la ventanita de CREAR
  const [showForm, setShowForm] = useState(false); 

  // Estado para controlar qué TFG se está VIENDO (para el modal de detalles)
  const [selectedTfg, setSelectedTfg] = useState(null);

  // Al cargar el componente, pedimos los datos
  useEffect(() => {
    cargarTfgs();
  }, []);

  const cargarTfgs = async () => {
    try {
      const data = await tfgService.getAll();
      setTfgs(data);
    } catch (err) {
      setError("Error al cargar los TFGs. ¿El backend está encendido?");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="text-center p-4">Cargando catálogo... ⏳</div>;
  if (error) return <div className="text-red-500 text-center p-4">{error}</div>;

  return (
    <div className="mt-6">
      
      {/* CABECERA CON BOTÓN DE CREAR */}
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-bold text-gray-800">Catálogo de Proyectos 📚</h2>
        <button 
          onClick={() => setShowForm(true)}
          className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 transition flex items-center gap-2 shadow-sm"
        >
          + Nuevo TFG
        </button>
      </div>

      {/* MODAL 1: FORMULARIO DE CREAR (Renderizado Condicional) */}
      {showForm && (
        <TfgForm 
          onCancel={() => setShowForm(false)} 
          onTfgCreated={() => {
            setShowForm(false);
            cargarTfgs(); // Recargar la lista automáticamente al guardar
          }} 
        />
      )}
      
      {/* MODAL 2: DETALLES Y ARCHIVOS (Renderizado Condicional) */}
      {selectedTfg && (
        <TfgDetail 
          tfg={selectedTfg} 
          onClose={() => {
            setSelectedTfg(null); 
            cargarTfgs(); // <--- IMPORTANTE: Recarga la lista al cerrar el modal
          }} 
        />
      )}

      {/* TABLA DE DATOS */}
      {tfgs.length === 0 ? (
        <p className="text-gray-500 italic bg-gray-50 p-6 rounded border border-dashed border-gray-300 text-center">
          No hay TFGs disponibles todavía. ¡Sé el primero en crear uno!
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full bg-white border border-gray-200 shadow-sm rounded-lg overflow-hidden">
            <thead className="bg-blue-600 text-white">
              <tr>
                <th className="py-2 px-4 text-left">Título</th>
                <th className="py-2 px-4 text-left">Área</th>
                <th className="py-2 px-4 text-center">Estado</th>
                <th className="py-2 px-4 text-center">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {tfgs.map((tfg) => (
                <tr key={tfg.id} className="hover:bg-gray-50 transition">
                  <td className="py-3 px-4 font-medium text-gray-800">{tfg.titulo}</td>
                  <td className="py-3 px-4 text-gray-600">{tfg.area}</td>
                  
                  {/* --- ZONA DE ESTADO MEJORADA CON COLORES --- */}
                  <td className="py-3 px-4 text-center">
                    <span className={`px-3 py-1 rounded-full text-xs font-bold border
                      ${tfg.estado === 'DISPONIBLE' ? 'bg-green-100 text-green-800 border-green-200' : 
                        tfg.estado === 'ASIGNADO' ? 'bg-yellow-100 text-yellow-800 border-yellow-200' : 
                        tfg.estado === 'PENDIENTE_DEFENSA' ? 'bg-orange-100 text-orange-800 border-orange-200' :
                        tfg.estado === 'EVALUADO' ? 'bg-purple-100 text-purple-800 border-purple-200' :
                        'bg-gray-100 text-gray-800 border-gray-200'}`}>
                      {tfg.estado || 'PROPUESTA'}
                    </span>
                  </td>

                  <td className="py-3 px-4 text-center space-x-2">
                    <button 
                      onClick={() => setSelectedTfg(tfg)}
                      className="text-blue-500 hover:text-blue-700 text-sm font-medium hover:underline"
                    >
                      Ver detalle
                    </button>
                    <button 
                      onClick={async (e) => {
                        e.stopPropagation(); 
                        if (confirm('¿Seguro que quieres borrar este TFG?')) {
                          try {
                            await tfgService.remove(tfg.id);
                            cargarTfgs(); 
                          } catch (error) {
                            alert("No puedes borrar este TFG (Quizás no es tuyo o ya está asignado).");
                          }
                        }
                      }}
                      className="text-red-400 hover:text-red-600 text-sm"
                      title="Eliminar TFG"
                    >
                      🗑️
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default TfgList;