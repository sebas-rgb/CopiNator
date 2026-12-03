# Desplegar Copinator en Cloudflare Workers

El Worker sirve el build de React y atiende `POST /api/diagnosis/round` en el mismo dominio. El ranking comparte el motor Python con el servidor local. La migración inicial en `backend/d1` contiene el catálogo de SQLite con sus 70 preguntas, 8 agentes y 560 pesos.

## Preparar D1 una sola vez

Desde la raíz del repositorio, con Node.js 22.12 o superior:

```powershell
npx --yes wrangler login
npx --yes wrangler d1 create copinator-catalog
```

Si la base ya existe, recupera su ID con `npx --yes wrangler d1 info copinator-catalog`. En `wrangler.jsonc`, sustituye el valor provisional de `database_id` por ese ID. El ID de la base no es una credencial. Conserva el nombre del Worker `copinator` si coincide con el proyecto del panel.

```powershell
npx --yes wrangler d1 migrations apply DB --remote
```

## Despliegue desde Git

Sube los archivos de esta integración a la rama conectada. En la pantalla de Workers Builds usa estos valores.

| Campo | Valor |
|---|---|
| Project name | `copinator` |
| Root directory | Raíz del repositorio |
| Build command | `npm ci --prefix front && npm run build --prefix front` |
| Deploy command | `npx --yes wrangler deploy` |
| Enable Preview builds | Desactivado para el primer despliegue |

Cuando Cloudflare muestre la URL, abre una partida y comprueba que carga la primera pregunta y que el diagnóstico devuelve resultados tras la última respuesta.

## Probar localmente con D1

```powershell
npm ci --prefix front
npm run build --prefix front
npx --yes wrangler d1 migrations apply DB --local
npx --yes wrangler dev
```

Abre la URL que imprime Wrangler. Para el entorno de desarrollo con Vite y SQLite, sigue las instrucciones de `front/README.md`.
