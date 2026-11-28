import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

def fetch_json(url, timeout=14):
    req = urllib.request.Request(url, headers={"User-Agent": "AirwiseChallenge/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def num(value):
    try: return round(float(value), 1) if value is not None else None
    except (TypeError, ValueError): return None

@app.get("/")
def home():
    return render_template("index.html", gemini_enabled=bool(os.getenv("GEMINI_API_KEY")))

@app.get("/api/geocode")
def geocode():
    query = request.args.get("q", "").strip()[:100]
    if len(query) < 2: return jsonify({"error": "Type at least two characters to search for a place."}), 400
    try:
        url = "https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": query, "count": 6, "language": "en", "format": "json"})
        data = fetch_json(url)
        results = [{"name": x.get("name"), "admin1": x.get("admin1", ""), "country": x.get("country", ""), "country_code": x.get("country_code", ""), "latitude": x.get("latitude"), "longitude": x.get("longitude"), "timezone": x.get("timezone", "auto")} for x in data.get("results", [])]
        return jsonify({"results": results})
    except Exception:
        app.logger.exception("Geocoding failed")
        return jsonify({"error": "Location search is temporarily unavailable. Please try again."}), 502

@app.get("/api/dashboard")
def dashboard():
    try:
        lat, lon = float(request.args["lat"]), float(request.args["lon"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180): raise ValueError()
    except (KeyError, ValueError): return jsonify({"error": "Choose a valid place or share your approximate location."}), 400
    try:
        air_q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "current": "us_aqi,pm2_5,pm10,nitrogen_dioxide,ozone,carbon_monoxide,sulphur_dioxide", "hourly": "us_aqi,pm2_5,pm10", "forecast_days": 5, "timezone": "auto"})
        weather_q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code", "timezone": "auto"})
        air = fetch_json("https://air-quality-api.open-meteo.com/v1/air-quality?" + air_q)
        weather = fetch_json("https://api.open-meteo.com/v1/forecast?" + weather_q)
        c, h, w = air.get("current", {}), air.get("hourly", {}), weather.get("current", {})
        if c.get("us_aqi") is None: return jsonify({"error": "Air-quality data is unavailable for this location right now."}), 404
        return jsonify({"current": {k: num(c.get(k)) for k in ["us_aqi", "pm2_5", "pm10", "nitrogen_dioxide", "ozone", "carbon_monoxide", "sulphur_dioxide"]}, "hourly": {"time": h.get("time", [])[:48], "us_aqi": h.get("us_aqi", [])[:48], "pm2_5": h.get("pm2_5", [])[:48], "pm10": h.get("pm10", [])[:48]}, "weather": {"temperature": num(w.get("temperature_2m")), "humidity": num(w.get("relative_humidity_2m")), "wind": num(w.get("wind_speed_10m")), "code": w.get("weather_code")}, "timezone": air.get("timezone", "Local time"), "observed_at": c.get("time"), "coordinates": {"latitude": air.get("latitude", lat), "longitude": air.get("longitude", lon)}, "source": "Open-Meteo Air Quality API · CAMS atmospheric composition forecasts"})
    except Exception:
        app.logger.exception("Air quality fetch failed")
        return jsonify({"error": "Live air-quality data could not be loaded. Please retry in a moment."}), 502

def local_advice(p):
    aqi, focus = int(p.get("aqi", 0)), p.get("focus", "everyday")
    if aqi <= 50:
        level, intro = "Good", "The forecast AQI is in the good range. Most people can enjoy normal outdoor activities."
        tips = ["Keep your normal outdoor routine if it feels comfortable.", "For short trips, try walking, cycling or public transport when practical.", "Check again later because conditions can change during the day."]
    elif aqi <= 100:
        level, intro = "Moderate", "The forecast AQI is moderate. Most people can continue normal activities; unusually sensitive people may prefer lighter exertion."
        tips = ["Take a break if you notice irritation or discomfort outdoors.", "Choose a lower-traffic route for walking or cycling where practical.", "Keep indoor spaces smoke-free and ventilate when outdoor air is comfortable."]
    elif aqi <= 150:
        level, intro = "Unhealthy for sensitive groups", "The forecast is elevated. Sensitive groups may want to reduce prolonged or heavy outdoor exertion."
        tips = ["Move strenuous activity indoors or choose a shorter, easier session.", "Reduce time beside busy roads and vehicle queues.", "Follow local public-health advice if you have a heart or lung condition."]
    elif aqi <= 200:
        level, intro = "Unhealthy", "The forecast AQI is unhealthy. Consider reducing outdoor exertion, especially for children and people with heart or lung conditions."
        tips = ["Reschedule a hard outdoor workout or do it indoors.", "Keep windows closed when outdoor air is worse, if indoor temperatures allow.", "Check official local guidance; seek help for severe symptoms."]
    else:
        level, intro = "Very unhealthy / hazardous", "The forecast is very high. Limit outdoor exertion and follow official local health guidance."
        tips = ["Stay indoors in a cleaner-air room when possible.", "Avoid adding smoke indoors; use suitable filtration if available.", "Follow local alerts and get medical help for severe breathing problems."]
    if focus == "commute": tips[:2] = ["Plan a lower-exposure route and avoid waiting beside heavy traffic where possible.", "Combine errands or use public transport / shared travel when it fits your trip."]
    elif focus == "home": tips[:2] = ["Keep your home smoke-free and reduce dust with damp cleaning.", "Ventilate when outdoor air is cleaner; close windows during smoky periods if practical."]
    elif focus == "outdoors": tips[0] = "Check the hourly trend before outdoor exercise; choose an easier indoor option if pollution rises."
    if p.get("sensitive") and aqi > 50: intro += " Since you selected a sensitive household member, use a more cautious plan and follow their clinician's advice."
    return {"level": level, "intro": intro, "tips": tips, "mode": "built-in"}

@app.post("/api/assistant")
def assistant():
    p = request.get_json(silent=True) or {}
    try: p["aqi"] = max(0, min(500, int(float(p.get("aqi", 0)))))
    except (TypeError, ValueError): return jsonify({"error": "A valid AQI value is required."}), 400
    p = {"aqi": p["aqi"], "pm25": num(p.get("pm25")), "pm10": num(p.get("pm10")), "focus": str(p.get("focus", "everyday"))[:30], "sensitive": bool(p.get("sensitive")), "place": str(p.get("place", "your area"))[:100]}
    key = os.getenv("GEMINI_API_KEY")
    if not key: return jsonify(local_advice(p))
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    prompt = "Create a short, safe air-quality action plan for a public information app. Use only supplied forecast readings. Do not claim ground-sensor measurement, diagnose, prescribe, or invent live facts. Give a one-sentence level and 3 practical tips. Mention forecast uncertainty and official local alerts. Respond as JSON with keys level, intro, tips (3 strings). Data: " + json.dumps(p)
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3}}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
        with urllib.request.urlopen(req, timeout=18) as response: result = json.loads(response.read().decode())
        answer = json.loads(result["candidates"][0]["content"]["parts"][0]["text"])
        answer["tips"] = [str(t)[:260] for t in answer.get("tips", [])[:3]]
        if not answer["tips"]: raise ValueError("No tips returned")
        answer["mode"] = "gemini"
        return jsonify(answer)
    except Exception:
        app.logger.exception("Gemini failed; using built-in guidance")
        answer = local_advice(p); answer["mode"] = "built-in-fallback"
        return jsonify(answer)

@app.get("/health")
def health(): return jsonify({"ok": True, "time": datetime.now(timezone.utc).isoformat()})

if __name__ == "__main__": app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
