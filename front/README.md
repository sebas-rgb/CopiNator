# Oráculo del Bosque

Diagnóstico web en React, TypeScript y Vite para recomendar agentes de Microsoft 365. Requiere Node.js 22.12 o posterior y Python 3.10 o posterior.

Desde la raíz del proyecto, en una terminal:

```powershell
python backend/server.py
```

En otra terminal:

```powershell
cd front
npm ci
npm run dev
```

Abre la URL que imprime Vite. El frontend consulta el backend local mediante el proxy de Vite en `/api`. Para comprobar el build, ejecuta `npm run build` y luego `npm run preview` con el backend activo.

La interfaz presenta las preguntas de SQLite en el orden del Excel. Permite saltar una pregunta, corregir la respuesta anterior o reiniciar el diagnóstico.
