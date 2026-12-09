# NetraCheck frontend

React + Vite + Tailwind UI for the DR Screening API, based on the Stitch design (tokens in `tailwind.config.js`).

```bash
cd frontend
npm install
npm run dev               # http://localhost:5173
```

Start the real backend separately from the project root (see the root README).
The frontend proxies `/health` and `/predict` to `http://127.0.0.1:8000` by
default, so local development does not require CORS configuration. To use a
different backend or the mock server, set `VITE_API_URL` in `frontend/.env` to
its origin before starting Vite. The same variable sets the API origin in
production builds; configure `DR_CORS_ORIGINS` on the API for the deployed
frontend origin.

Develop without the models by running the mock (`frontend_kit/mock_server`,
see `frontend_kit/README.md`) on port 8000.

Implemented: Screen page (upload / camera capture / drag-drop / sample image), result view (referral card, risk vs cut-off,
grade probabilities, heatmap), quality-fail "retake" state (no finding shown), error states, English/Hindi toggle.
Camp Mode is a placeholder until it is designed. For a non-localhost frontend, set `DR_CORS_ORIGINS` on the API.
