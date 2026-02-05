import api from "./axiosConfig";

export const calendarService = {
  // Listar eventos con filtros
  getEvents: async (filters = {}) => {
    // filters: { fecha_desde, tipo, tfg_id... }
    const response = await api.get("/calendario/eventos/", { params: filters });
    return response.data;
  },

  // Crear un evento nuevo (el backend valida conflictos)
  createEvent: async (eventoData) => {
    const response = await api.post("/calendario/eventos/", eventoData);
    return response.data;
  },

  cancelEvent: async (id) => {
    const response = await api.delete(`/calendario/eventos/${id}`);
    return response.data;
  },

  // Verificar si el tribunal está libre
  checkAvailability: async (presidenteId, secretarioId, vocalId, inicio, fin) => {
    const body = {
        presidente_id: presidenteId,
        secretario_id: secretarioId,
        vocal_id: vocalId,
        fecha_inicio: inicio,
        fecha_fin: fin
    };
    const response = await api.post("/calendario/verificar-disponibilidad", body);
    return response.data;
  },

  // Sugerir huecos libres (IA básica)
  suggestSlots: async (participantesIds, fechaPreferida) => {
    const body = {
        participantes: participantesIds,
        fecha_preferida: fechaPreferida,
        duracion_minutos: 60, // 1 hora por defecto
        dias_busqueda: 7
    };
    const response = await api.post("/calendario/sugerir-fechas", body);
    return response.data;
  }
};