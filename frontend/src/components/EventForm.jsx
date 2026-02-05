import { useState } from 'react';
import { calendarService } from '../api/calendarService';

const EventForm = ({ onEventCreated, onCancel }) => {
  const [formData, setFormData] = useState({
    titulo: '',
    tipo: 'REUNION', // Valor por defecto
    fecha_inicio: '',
    fecha_fin: '',
    descripcion: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      // Llamamos al backend (que validará si hay conflictos de sala/hora)
      await calendarService.createEvent(formData);
      alert("✅ Evento creado en la agenda");
      onEventCreated();
    } catch (error) {
      alert("❌ Error: " + (error.response?.data?.detail || error.message));
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-xl p-6 w-full max-w-md">
        <h2 className="text-xl font-bold mb-4">Agendar Nuevo Evento 📅</h2>
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Título</label>
            <input 
              required
              type="text" 
              className="mt-1 block w-full rounded border-gray-300 shadow-sm p-2 border"
              value={formData.titulo}
              onChange={(e) => setFormData({...formData, titulo: e.target.value})}
              placeholder="Ej: Defensa TFG Oswaldo"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">Tipo</label>
              <select 
                className="mt-1 block w-full rounded border-gray-300 shadow-sm p-2 border"
                value={formData.tipo}
                onChange={(e) => setFormData({...formData, tipo: e.target.value})}
              >
                <option value="REUNION">Reunión</option>
                <option value="DEFENSA">Defensa</option>
                <option value="ENTREGA">Entrega</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">Inicio</label>
              <input 
                required
                type="datetime-local" 
                className="mt-1 block w-full rounded border-gray-300 shadow-sm p-2 border text-sm"
                value={formData.fecha_inicio}
                onChange={(e) => setFormData({...formData, fecha_inicio: e.target.value})}
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Fin</label>
              <input 
                required
                type="datetime-local" 
                className="mt-1 block w-full rounded border-gray-300 shadow-sm p-2 border text-sm"
                value={formData.fecha_fin}
                onChange={(e) => setFormData({...formData, fecha_fin: e.target.value})}
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-4">
            <button type="button" onClick={onCancel} className="px-4 py-2 text-gray-600 hover:text-gray-800">
              Cancelar
            </button>
            <button type="submit" className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
              Guardar Evento
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default EventForm;