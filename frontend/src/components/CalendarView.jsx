import { useEffect, useState } from 'react';
import { calendarService } from '../api/calendarService';
import EventForm from './EventForm'; // <--- Importamos el formulario

const CalendarView = () => {
  const [eventos, setEventos] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Estado para mostrar/ocultar el modal
  const [showForm, setShowForm] = useState(false);

  useEffect(() => {
    cargarEventos();
  }, []);

  const cargarEventos = async () => {
    try {
      const data = await calendarService.getEvents();
      setEventos(data);
    } catch (error) {
      console.error("Error cargando calendario:", error);
    } finally {
      setLoading(false);
    }
  };

  const formatearFecha = (fechaString) => {
    const fecha = new Date(fechaString);
    return new Intl.DateTimeFormat('es-ES', {
      weekday: 'short', day: 'numeric', month: 'short', 
      hour: '2-digit', minute: '2-digit'
    }).format(fecha);
  };

  const getColorTipo = (tipo) => {
    switch(tipo) {
      case 'DEFENSA': return 'bg-red-100 text-red-800 border-red-200';
      case 'ENTREGA': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'REUNION': return 'bg-blue-100 text-blue-800 border-blue-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  if (loading) return <div className="text-center p-8">Cargando agenda... 📅</div>;

  return (
    <div className="mt-6">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-800">Agenda Académica 📅</h2>
        <button 
          onClick={() => setShowForm(true)} // <--- AHORA SÍ HACE ALGO
          className="bg-blue-600 text-white px-4 py-2 rounded shadow hover:bg-blue-700 transition"
        >
          + Nuevo Evento
        </button>
      </div>

      {/* MODAL DE CREACIÓN */}
      {showForm && (
        <EventForm 
          onCancel={() => setShowForm(false)}
          onEventCreated={() => {
            setShowForm(false);
            cargarEventos();
          }}
        />
      )}

      {eventos.length === 0 ? (
        <div className="text-center p-8 bg-gray-50 rounded-lg border border-dashed border-gray-300">
          <p className="text-gray-500">No hay eventos programados. ¡Crea el primero!</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {eventos.map((evento) => (
            <div key={evento.id} className={`p-4 rounded-lg border-l-4 shadow-sm bg-white relative group ${getColorTipo(evento.tipo).replace('bg-', 'border-')}`}>
              <button
                    onClick={async () => {
                    if(confirm("¿Cancelar este evento del calendario?")) {
                        try {
                        await calendarService.cancelEvent(evento.id);
                        cargarEventos(); // Recargar calendario
                        } catch(err) {
                        alert("Error: Solo el Admin/Presidente puede cancelar eventos.");
                        }
                    }
                    }}
                    className="absolute top-2 right-2 text-gray-400 hover:text-red-500 opacity-0 group-hover:opacity-100 transition"
                    title="Cancelar evento"
                >
                    ✖
                </button>
              <div className="flex justify-between items-start mb-2">
                <span className={`text-xs font-bold px-2 py-1 rounded uppercase ${getColorTipo(evento.tipo)}`}>
                  {evento.tipo}
                </span>
                <span className="text-xs text-gray-400">
                  {evento.ubicacion || 'Online'}
                </span>
              </div>
              
              <h3 className="font-bold text-lg text-gray-900 mb-1">{evento.titulo}</h3>
              
              <div className="pt-3 border-t border-gray-100 text-sm text-gray-500 flex items-center gap-2">
                🕒 {formatearFecha(evento.fecha_inicio)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default CalendarView;