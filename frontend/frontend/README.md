# NetraCheck frontend

React + Vite + Tailwind UI for the DR Screening API, based on the Stitch design (tokens in `tailwind.config.js`).

```bash
cd frontend
cp .env.example .env      # VITE_API_URL, default http://localhost:8000
npm install
npm run dev               # http://localhost:5173
```

Develop without the models: run the mock (`frontend_kit/mock_server`, see `frontend_kit/README.md`) on port 8000.

Implemented: Screen page (upload / camera capture / drag-drop / sample image), result view (referral card, risk vs cut-off,
grade probabilities, heatmap), quality-fail "retake" state (no finding shown), error states, English/Hindi toggle.
Camp Mode is a placeholder until it is designed. For a non-localhost frontend, set `DR_CORS_ORIGINS` on the API.
