import { useState } from 'react';
import { tfgService } from '../api/tfgService';

const TfgForm = ({ onTfgCreated, onCancel }) => {
  const [formData, setFormData] = useState({
    titulo: '',
    area: '',
    descripcion: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.titulo || !formData.area) return;

    try {
      await tfgService.create(formData);
      onTfgCreated(); // Avisamos al padre para que recargue la lista
    } catch (error) {
      alert("Error al crear TFG: " + error.message);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-xl p-6 w-full max-w-md">
        <h2 className="text-xl font-bold mb-4">Nuevo Trabajo Fin de Grado</h2>
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Título del Proyecto</label>
            <input 
              type="text" 
              className="mt-1 block w-full rounded border-gray-300 shadow-sm p-2 border"
              value={formData.titulo}
              onChange={(e) => setFormData({...formData, titulo: e.target.value})}
              placeholder="Ej: Sistema de Gestión SOA..."
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700">Área / Tecnología</label>
            <input 
              type="text" 
              className="mt-1 block w-full rounded border-gray-300 shadow-sm p-2 border"
              value={formData.area}
              onChange={(e) => setFormData({...formData, area: e.target.value})}
              placeholder="Ej: Ingeniería Web"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700">Descripción</label>
            <textarea 
              className="mt-1 block w-full rounded border-gray-300 shadow-sm p-2 border"
              rows="3"
              value={formData.descripcion}
              onChange={(e) => setFormData({...formData, descripcion: e.target.value})}
            ></textarea>
          </div>

          <div className="flex justify-end gap-2 pt-4">
            <button type="button" onClick={onCancel} className="px-4 py-2 text-gray-600 hover:text-gray-800">
              Cancelar
            </button>
            <button type="submit" className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
              Guardar TFG
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default TfgForm;