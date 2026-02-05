import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  // Quitamos StrictMode temporalmente para evitar que Keycloak se inicie 2 veces en desarrollo
  <BrowserRouter>
    <App />
  </BrowserRouter>,
)