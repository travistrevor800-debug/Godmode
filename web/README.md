# Godmode web client

This is the JavaScript-only browser client for the rebuilt Godmode workspace.

## Deploy to Vercel

1. Import `travistrevor800-debug/Godmode` into Vercel.
2. Set **Root Directory** to `web`.
3. Use the static framework preset (or Other); no build command is required and the output directory is `.`.
4. Deploy after the Python API is live. The client currently targets `https://godmode-api-python.onrender.com`; update `API_BASE` in `app.js` if Render assigns a different service URL.

Provider API keys are kept in `sessionStorage` for the current browser session. They are not included in the frontend bundle or persisted by the backend. The backend forwards each key only to the selected provider for that request.

## Local preview

Serve this directory with any static HTTP server, for example `python -m http.server 5173`. Configure the API URL in browser storage if the backend is not running at the default address:

```js
localStorage.setItem('godmode_api_url', 'http://localhost:8000')
```
