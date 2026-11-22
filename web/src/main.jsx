import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './styles.css'

// StrictMode intentionally double-mounts effects in development. MapLibre
// allocates a WebGL context per map, and the double mount raced with the async
// GeoJSON load, so the demo runs without it (production builds are unaffected).
ReactDOM.createRoot(document.getElementById('root')).render(<App />)
