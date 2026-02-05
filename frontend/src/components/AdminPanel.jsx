import { useState } from 'react';
import api from '../api/axiosConfig';

const AdminPanel = () => {
  const [mensaje, setMensaje] = useState("");

  const crearRubricaDefecto = async () => {
    const criterios = [
      { carrera: "Ingeniería Informática", criterio: "Calidad Técnica", peso: 0.4, descripcion: "Código limpio y arquitectura" },
      { carrera: "Ingeniería Informática", criterio: "Memoria Escrita", peso: 0.3, descripcion: "Ortografía y estructura" },
      { carrera: "Ingeniería Informática", criterio: "Defensa Oral", peso: 0.3, descripcion: "Capacidad de comunicación" }
    ];

    try {
      setMensaje("⏳ Creando rúbricas...");
      for (const c of criterios) {
        await api.post("/rubricas/", c);
      }
      setMensaje("✅ Rúbrica de Informática creada correctamente.");
    } catch (error) {
      setMensaje("❌ Error: " + error.message);
    }
  };

  return (
    <div className="bg-purple-50 p-4 rounded-lg border border-purple-200 mb-6">
      <h3 className="font-bold text-purple-800 mb-2">⚙️ Panel de Administrador</h3>
      <p className="text-sm text-purple-600 mb-3">
        Configuración inicial del sistema. Usa esto solo una vez.
      </p>
      <button 
        onClick={crearRubricaDefecto}
        className="bg-purple-600 text-white px-4 py-2 rounded text-sm hover:bg-purple-700 transition"
      >
        ⚡ Inicializar Rúbricas (Informática)
      </button>
      {mensaje && <p className="mt-2 text-sm font-semibold">{mensaje}</p>}
    </div>
  );
};

export default AdminPanel;