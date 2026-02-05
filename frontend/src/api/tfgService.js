import api from "./axiosConfig";

export const tfgService = {
  // --- GESTIÓN DE PROYECTOS ---
  getAll: async () => {
    const response = await api.get(`/tfgs/?_t=${Date.now()}`);
    return response.data;
  },
  create: async (tfgData) => {
    const response = await api.post("/tfgs/", tfgData);
    return response.data;
  },
  update: async (id, data) => {
    const response = await api.patch(`/tfgs/${id}`, data);
    return response.data;
  },
  assignTutor: async (id, tutorId) => {
    // Usamos PATCH porque solo vamos a actualizar el campo tutor_id
    const response = await api.patch(`/tfgs/${id}`, { tutor_id: tutorId });
    return response.data;
  },
  assignTribunal: async (id, tribunalData) => {
    // Este endpoint suele ser específico, según tu API Reference
    const response = await api.post(`/tfgs/asignar-tribunal`, {
        tfg_id: id,
        ...tribunalData
    });
    return response.data;
  },
  remove: async (id) => {
    const response = await api.delete(`/tfgs/${id}`);
    return response.data;
  },
  getById: async (id) => {
    const response = await api.get(`/tfgs/${id}`);
    return response.data;
  },

  // --- GESTIÓN DE ARCHIVOS ---
  uploadFile: async (id, file, tipo = "documento") => {
    const formData = new FormData();
    formData.append("archivo", file);
    formData.append("tipo_entrega", tipo);
    const response = await api.post(`/tfgs/${id}/subir-archivo`, formData, {
      headers: { "Content-Type": undefined }
    });
    return response.data;
  },

  getVersions: async (id) => {
    const response = await api.get(`/tfgs/${id}/versiones`);
    return response.data; 
  },

  downloadVersion: async (tfgId, version) => {
     const response = await api.get(`/tfgs/${tfgId}/versiones/${version}/descargar`, {
        responseType: 'blob'
     });
     return response.data;
  },

  // --- EVALUACIÓN Y CALIFICACIONES ---
  getEvaluations: async (id) => {
    const response = await api.get(`/tfgs/${id}/evaluaciones`);
    return response.data;
  },

  // --- INFORMES Y ACTAS (REPORTING) ---
  
  // 1. Acta Oficial (Consolidada)
 downloadActa: async (id, formato = "pdf", observaciones = "") => {
    const formData = new FormData();
    formData.append("formato", formato);
    formData.append("observaciones", observaciones);
    const response = await api.post(`/tfgs/${id}/acta-oficial`, formData, { responseType: 'blob', headers: { "Content-Type": undefined } });
    return response.data;
  },

  downloadInformePreliminar: async (id, formato = "pdf", observaciones = "") => {
    const formData = new FormData();
    formData.append("formato", formato);
    formData.append("observaciones", observaciones);
    const response = await api.post(`/tfgs/${id}/informe-preliminar`, formData, { responseType: 'blob', headers: { "Content-Type": undefined } });
    return response.data;
  },

  downloadInformeIndividual: async (id, formato = "pdf", observaciones = "") => {
    const formData = new FormData();
    formData.append("formato", formato);
    formData.append("observaciones", observaciones);
    const response = await api.post(`/tfgs/${id}/informe-individual`, formData, { responseType: 'blob', headers: { "Content-Type": undefined } });
    return response.data;
  },

  // --- JUSTIFICANTE DE ENTREGA ---
  downloadJustificante: async (tfgId, version) => {
    const response = await api.get(`/tfgs/${tfgId}/entregas/${version}/justificante`, {
        responseType: 'blob'
    });
    return response.data;
  },

  healthCheck: async () => {
    const response = await api.get("/health");
    return response.data;
  }
};