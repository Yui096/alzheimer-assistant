# Alzheimer's Care — React Frontend

Vite + React frontend for the Django API in this repo.

## Run it

```bash
# Terminal 1 — backend (from the repo root)
python manage.py runserver

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the app talks to the API at
http://127.0.0.1:8000. Override with `VITE_API_URL` in `frontend/.env`:

```
VITE_API_URL=http://127.0.0.1:8000
```

## Pages

- `/login` — caretaker and patient login
- `/register` — caretaker registration
- `/dashboard` — caretaker: patient list, create patient accounts
- `/patients/:id` — manage one patient: known people (with photos) and memories
- `/patient/:id/home` — patient home: two big actions
- `/patient/:id/ask` — Ask a Question (RAG endpoint lands next)
- `/patient/:id/who-is-this` — Who Is This? camera/upload (face recognition endpoint lands next)
