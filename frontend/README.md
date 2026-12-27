# TripMind AI – Frontend

React website for TripMind AI, a multi-agent travel planner (university prototype).
**Plan Smarter, Travel Better – Let AI Agents Plan Your Trip.**

The user fills in one form, watches five agents work live and receives a complete plan. All data comes from the
FastAPI backend. It is sample data: hotels are fictional, prices are estimates in PKR, and nothing is booked or paid.

## 1. Requirements

- Windows 10/11
- **Node.js 22.12 or newer (LTS)**: https://nodejs.org – check with `node -v`
- The TripMind AI backend with Python 3.11 (see `backend/README.md`)

## 2. Run the project

Both programs must run at the same time, so open **two** Command Prompt windows.

**Window 1, backend** (in `tripmind-ai`):

```bat
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

First time only, before the `uvicorn` line: `py -3.11 -m venv venv`, activate, `pip install -r requirements.txt`.

**Window 2, frontend** (in `tripmind-ai`):

```bat
cd frontend
npm install
npm run dev
```

`npm install` is needed only the first time. Then open **http://localhost:5173**.
Swagger is at http://localhost:8000/docs.

| Command | Purpose |
|---|---|
| `npm run dev` | Development server |
| `npm run build` | Production files in `dist` |
| `npm run preview` | Shows the production build on port 5173 (stop `npm run dev` first) |
| `npm run lint` | Code check |

In PowerShell, `npm` can be blocked by the execution policy. Use Command Prompt instead.

## 3. Configuration

`frontend/.env` contains one value. Restart `npm run dev` after changing it.

```env
VITE_API_BASE_URL=http://localhost:8000
```

If the file is missing: `copy .env.example .env`. Without it the same address is used by default.
**Never put Gemini or Groq keys here.** They belong only in `backend/.env`.

## 4. Pages

| Address | Page |
|---|---|
| `/` | Home: features, five agents, three example trips, workflow |
| `/plan` | Trip form with validation |
| `/trip/:planId` | Live agent progress, then the plan with Overview, Itinerary, Budget, Map and Weather tabs |
| `/my-trips` | Saved trips: open, delete, refresh |
| `/how-it-works` | Process, agents, budget rounds, technology, limitations |

Also included: light and dark mode (remembered), PDF report, packing checklist, phone and tablet layouts,
keyboard support, reduced motion, and messages for every loading, empty and error state.

## 5. Backend integration

| Endpoint | Used for | File |
|---|---|---|
| `GET /api/options` | Cities, interests, styles and limits of the form | `services/optionsService.js` |
| `POST /api/plan` | Start planning | `services/tripService.js` |
| `GET /api/plans/{id}` | Status, agents and final plan (`result`) | `services/tripService.js` |
| `GET /api/plans/{id}/events` | Live progress (SSE) | `services/progressService.js` |
| `GET /api/plans` | Saved trips | `services/tripService.js` |
| `DELETE /api/plans/{id}` | Delete a trip | `services/tripService.js` |
| `GET /health` | Small status line in the footer | `services/optionsService.js` |

**How live progress works** (`hooks/useTripProgress.js`)

1. The plan is loaded. If it is finished, the result is shown immediately.
2. Otherwise one `EventSource` is opened. After each event the plan is loaded again, so the screen shows only
   what the backend has confirmed.
3. If the stream breaks, it is closed and the plan is loaded every two seconds instead. Both never run together.
4. A page refresh starts again at step 1, so progress continues.

**Money:** every amount is calculated by Python. React only formats it (`utils/formatCurrency.js`).

The three example trips on the home page are form presets from `utils/constants.js`, not results.

## 6. Folder structure

```
frontend/
├── public/favicon.svg
├── src/
│   ├── components/
│   │   ├── ui/        button, card, dialog, select, tabs... (shadcn/ui style with Radix)
│   │   ├── common/    navbar, footer, landscape, messages, theme button
│   │   ├── layout/    MainLayout
│   │   ├── home/      sections of the home page
│   │   ├── planner/   trip form and its inputs
│   │   ├── agents/    agent cards and progress
│   │   ├── trip/      result tabs, chart, map, PDF report
│   │   └── trips/     saved trip cards and delete dialog
│   ├── context/       theme, remembered trip form
│   ├── hooks/         options, progress, saved trips, theme
│   ├── services/      all requests to the backend
│   ├── utils/         formatting, validation, constants
│   ├── pages/         one file per address
│   ├── lib/utils.js   joins class names
│   ├── App.jsx, main.jsx, index.css (colors, print rules)
├── index.html, vite.config.js, jsconfig.json, eslint.config.js
└── package.json, package-lock.json, .env, .env.example
```

## 7. PDF report

1. Open a finished trip and press **Download PDF**.
2. In the print window choose **Save as PDF** as the printer.
3. Paper size A4. Turn off "Headers and footers" for a cleaner page.

The report contains all sections in one document. The map is replaced by a list of locations.
Colors are always light, even in dark mode.

## 8. Troubleshooting

| Problem | Solution |
|---|---|
| "Cannot reach the TripMind server" | Start the backend (window 1) and press *Try again* |
| CORS error in the browser console | Open the site as `http://localhost:5173`. For another address add it to `CORS_ORIGINS` in `backend/.env` and restart the backend |
| "Port 5173 is already in use" | Close the other `npm run dev` window. The port is fixed because the backend allows only this one |
| "Live updates are not available" | SSE is blocked, for example by a proxy. Planning continues with polling, nothing to do |
| Map is grey but the pins are visible | The map pictures come from OpenStreetMap and need internet |
| Fonts look different offline | Google Fonts need internet; a system font is used instead |
| Changes in `.env` have no effect | Restart `npm run dev`; the name must start with `VITE_` |
| `npm install` fails | Check `node -v` (22.12 or newer), delete `node_modules`, then run it again |
| Every agent shows "Rules" | The backend is in mock mode. For real AI see `backend/README.md` |

## 9. Limitations

- No login: everyone who opens the site sees all saved trips.
- Packing ticks, the theme and the last form are stored in the browser only.
- White text on the light-mode button color (#0D9488, set by the project guide) has a contrast of 3.7:1,
  below the WCAG AA value of 4.5:1.
- The site was tested with the backend in mock mode.
