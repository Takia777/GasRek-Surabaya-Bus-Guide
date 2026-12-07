# Frontend

Owner: Fathiya. Task sheet: [`docs/tasks/fathiya.md`](../docs/tasks/fathiya.md).

Web interface of GasRek!, built with React (Vite) and Leaflet. Works on phone and laptop screens; the interface is in Indonesian.

## Screens

1. **Search form:** origin and destination with stop suggestions, departure time, passenger type, filter (all, fastest, cheapest).
2. **Results:** one card per route with departure, arrival, duration, transfers and fare.
3. **Route detail:** step-by-step trip, stops passed, total distance, route on a map.
4. **Messages:** "routes ended" and "no route", with the alternative stop.
5. **Chat panel:** conversation with the chatbot, linking to route details.

The frontend talks to the backend through the requests and responses in [`docs/api-contract.md`](../docs/api-contract.md). Mock data that follows the same contract is kept for working without a server (see "Mock data or backend").

## Status

All five screens follow the Stitch design (phone and laptop) and are connected to the backend (`USE_MOCK = false`). Start the backend first (`scripts/start-backend.bat`).

## Tech

| Part | Version |
| --- | --- |
| React | 18 |
| Vite | 5 (with `@vitejs/plugin-react`) |
| Leaflet | 1.9, with OpenStreetMap tiles (needs an internet connection to show the map) |

## Run

Requires Node.js 20. Start the backend first (`scripts/start-backend.bat`, see [`backend/README.md`](../backend/README.md)), then:

    cd frontend
    npm install
    npm run dev

Open the address that Vite prints in the terminal. Other scripts: `npm run build` (production build) and `npm run preview` (serve the build).

## Backend address

The frontend calls `VITE_API_URL`, default `http://localhost:8000`. If the backend runs somewhere else, create `frontend/.env` with:

    VITE_API_URL=http://127.0.0.1:8000

Restart `npm run dev` after changing it. The backend allows requests from any origin (CORS), so no proxy is needed.

## Mock data or backend

The switch is `USE_MOCK` in `src/api.js`.

- `true`: uses `src/mock/`, no server needed.
- `false`: calls the backend at `VITE_API_URL` (default `http://localhost:8000`).

Mock behaviour: destination `STP0999` returns `no_route`; a departure time of 21:00 or later returns `ended_today` with an alternative stop; anything else returns `ok` with two routes.

## Screen sizes and errors

- Layout is mobile-first (designed for a 360 px wide phone) with wider layouts from 768 px and 1024 px (laptop).
- If the backend does not respond, a message is shown in Indonesian: "Server tidak merespons. Coba lagi sebentar lagi."

## Testing

There are no automated frontend tests. The automated tests in `tests/` cover the backend, rules, graph and ontology. The interface is checked by hand:

1. Start the backend and the frontend.
2. Run the scenarios in [`docs/test-scenarios.md`](../docs/test-scenarios.md) through the search form (Q1, Q3–Q7) and compare with the expected results.
3. Repeat on a phone-sized window (360 px wide) and a laptop-sized window.

## Structure

    src/
      api.js          API calls (searchStops, searchRoutes, sendChat)
      format.js       rupiah, km and transfer formatting
      mock/           mock data and mock API
      components/     SearchForm, StopInput, RouteList, RouteDetail,
                      RouteMap, SpecialMessage, ChatPanel
      styles/         one CSS file per component

## Open points

- How the chat sends back a stop the user picked (now it sends the stop name as a message).
- `alternative_stop` has no distance in the contract, so no distance is shown.