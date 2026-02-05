import { useState, useEffect } from 'react';
import TfgList from './components/TfgList';
import CalendarView from './components/CalendarView';
import AdminPanel from './components/AdminPanel'; 
import Login from './components/Login'; // <--- 1. IMPORTAMOS EL LOGIN

function App() {
  const [activeTab, setActiveTab] = useState('tfgs'); 
  const [infoUsuario, setInfoUsuario] = useState({ nombre: '', roles: [] });
  // Estado para saber si tenemos token
  const [token, setToken] = useState(localStorage.getItem("token"));

  // 2. EFECTO PARA LEER EL USUARIO CUANDO CAMBIA EL TOKEN
  useEffect(() => {
    if (token) {
      try {
        const base64Url = token.split('.')[1];
        const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
        const jsonPayload = decodeURIComponent(window.atob(base64).split('').map(function(c) {
            return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
        }).join(''));
        
        const decoded = JSON.parse(jsonPayload);
        setInfoUsuario({
          nombre: decoded.preferred_username || "Usuario",
          roles: decoded.realm_access?.roles || []
        });
      } catch (error) {
        console.error("Error leyendo token:", error);
        handleLogout(); // Si el token es basura, salimos
      }
    }
  }, [token]);

  const handleLogout = () => {
    localStorage.removeItem("token");
    setToken(null); // Actualizamos estado para forzar renderizado del Login
  };

  // 3. LA DECISIÓN CLAVE: ¿HAY TOKEN?
  if (!token) {
    // Si no hay token, mostramos el Login.
    // Pasamos una función setToken para que el Login pueda avisar cuando termine.
    return <Login onLoginSuccess={(newToken) => setToken(newToken)} />;
  }

  // --- SI HAY TOKEN, MOSTRAMOS EL DASHBOARD NORMAL ---
  return (
    <div className="min-h-screen bg-gray-100 p-4 md:p-8 font-sans text-gray-800">
      <div className="max-w-6xl mx-auto bg-white rounded-xl shadow-lg overflow-hidden min-h-[600px]">
        
        {/* HEADER */}
        <div className="bg-white p-6 border-b border-gray-100 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-blue-600 flex items-center gap-2">
              Gestión de TFGs 🎓
            </h1>
          </div>
          
          <div className="flex items-center gap-4 text-sm">
            <span className="text-gray-500">
              Hola, <strong className="text-gray-800">{infoUsuario.nombre}</strong>
            </span>
            <button 
              onClick={handleLogout}
              className="text-red-500 hover:text-red-700 font-semibold transition"
            >
              Salir
            </button>
          </div>
        </div>

        {/* CONTENIDO PRINCIPAL */}
        <div className="p-6">
          
          {/* PANEL ADMIN */}
          {infoUsuario.roles.includes("admin_presidente") && (
            <AdminPanel />
          )}

          {/* TABS */}
          <div className="flex space-x-6 border-b border-gray-200 mb-6">
            <button
              onClick={() => setActiveTab('tfgs')}
              className={`pb-3 px-2 font-medium transition-colors duration-200 flex items-center gap-2
                ${activeTab === 'tfgs' 
                  ? 'border-b-2 border-blue-600 text-blue-600' 
                  : 'text-gray-500 hover:text-gray-700'}`}
            >
              📚 Catálogo TFGs
            </button>
            <button
              onClick={() => setActiveTab('calendar')}
              className={`pb-3 px-2 font-medium transition-colors duration-200 flex items-center gap-2
                ${activeTab === 'calendar' 
                  ? 'border-b-2 border-blue-600 text-blue-600' 
                  : 'text-gray-500 hover:text-gray-700'}`}
            >
              🗓️ Calendario y Eventos
            </button>
          </div>

          <div className="animate-fadeIn">
            {activeTab === 'tfgs' ? <TfgList /> : <CalendarView />}
          </div>

        </div>
      </div>
    </div>
  );
}

export default App;