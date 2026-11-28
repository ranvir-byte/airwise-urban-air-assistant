# Airwise — Urban Air Quality Assistant

An advanced Challenge 6 web app with a live air-quality forecast dashboard, place search, approximate-location support, an hourly AQI / PM2.5 chart, weather context, a map, and personalized daily guidance. It uses a Python + Flask backend to keep service keys out of the browser.

## Run it locally

Install Python 3.10 or newer, then from this folder run:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`. Location search, forecast, charts, map, and built-in guidance work without a GenAI key, as long as the app can reach the Open-Meteo APIs and the browser can load the chart/map assets.

## Turn on Gemini AI guidance

Create an API key through [Google AI Studio](https://aistudio.google.com/app/apikey). Set `GEMINI_API_KEY` as a private environment variable on your computer or hosting service, then restart the app. Optionally set `GEMINI_MODEL` to a model available to your key. `.env.example` shows the setting names; never put a real key in this repository, HTML, screenshots, or a public chat. If Gemini is not configured or cannot respond, the app uses clearly labelled built-in guidance.

For PowerShell in the current terminal:

```powershell
$env:GEMINI_API_KEY="paste-your-key-here"
python app.py
```

Avoid saving a real key into a file you plan to upload. If you accidentally publish one, revoke it in AI Studio and create a new key.

## Deploy from GitHub

This app needs a Python web host; GitHub Pages alone cannot run its Flask backend.

1. Upload the contents of this folder to a new **public** GitHub repository.
2. On Render, create a new Web Service from that repository. The included `render.yaml` supplies the build command, start command, and health check.
3. In the Render service environment settings, optionally add `GEMINI_API_KEY` and `GEMINI_MODEL`. Keep the key private.
4. Deploy and open the public URL. Try a city search, check that the chart and map load, and use the Airwise Coach controls.
5. Use the deployed URL, public repository URL, and a short demo video URL in the challenge submission form.

## Features and data notes

- Place search powered by Open-Meteo geocoding (location names are based on GeoNames).
- Air-quality forecast from Open-Meteo, including US AQI, PM2.5, PM10, and an hourly trend. Weather context comes from Open-Meteo Forecast.
- Map view uses OpenStreetMap tiles through Leaflet.
- Optional Gemini-generated safety-conscious explanations, processed on the Python server.
- Responsive layout, keyboard-operable search/form controls, loading and error states, and built-in offline-from-AI fallback guidance.
- AQI values are model forecast data, not a ground sensor reading or a guaranteed street-level measurement. Forecasts may differ from local monitoring stations. Consult official local alerts and a qualified health professional for personal health advice.

Data providers: [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api), [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api), and [OpenStreetMap](https://www.openstreetmap.org/copyright). The map includes its required attribution. Check each provider's current terms before public/commercial use.
