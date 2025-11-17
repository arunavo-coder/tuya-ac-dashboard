# app.py (UPDATED — CARBON FOOTPRINT)
from flask import Flask, render_template, jsonify, request
import json
from datetime import datetime
import os

app = Flask(__name__)
ENERGY_FILE = 'energy_data.json'
LOG_FILE = 'switch_log.json'
STATE_FILE = 'device_state.json'

# CO2 per kWh in Bangladesh (approx 0.7 kg/kWh)
CO2_PER_KWH = 0.7

# Initialize state
if not os.path.exists(STATE_FILE):
    with open(STATE_FILE, 'w') as f:
        json.dump({"power_on": True, "last_toggle": "2025-11-17T10:21:00+06:00"}, f)

def load_energy():
    with open(ENERGY_FILE, 'r') as f:
        return json.load(f)['data']

def load_logs():
    with open(LOG_FILE, 'r') as f:
        return json.load(f)['logs']

def load_state():
    with open(STATE_FILE, 'r') as f:
        return json.load(f)

def save_state(state):
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/energy')
def get_energy():
    data = load_energy()
    data = sorted(data, key=lambda x: x['timestamp'])
    return jsonify(data)

@app.route('/api/logs')
def get_logs():
    logs = load_logs()
    logs = sorted(logs, key=lambda x: f"{x['date']} {x['time']}")
    return jsonify(logs)

@app.route('/api/state')
def get_state():
    return jsonify(load_state())

@app.route('/api/toggle', methods=['POST'])
def toggle():
    state = load_state()
    state['power_on'] = not state['power_on']
    state['last_toggle'] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S+06:00")
    save_state(state)
    return jsonify(state)

@app.route('/api/range', methods=['POST'])
def custom_range():
    start_date = request.json['start_date']
    start_time = request.json['start_time']
    end_date = request.json['end_date']
    end_time = request.json['end_time']

    start = f"{start_date} {start_time}"
    end = f"{end_date} {end_time}"

    # Filter logs
    logs = load_logs()
    filtered_logs = [
        log for log in logs
        if start <= f"{log['date']} {log['time']}" <= end
    ]

    # Filter energy
    energy = load_energy()
    filtered_energy = [
        e for e in energy
        if start_date <= e['timestamp'] <= end_date
    ]

    total_kwh = sum(e['total_energy_consumed'] for e in filtered_energy)
    total_cost = sum(e['daily_cost'] for e in filtered_energy)
    total_co2 = round(total_kwh * CO2_PER_KWH, 3)

    # CO2 saved if off 8 hrs/day
    saved_kwh = (8/24) * total_kwh
    saved_co2 = round(saved_kwh * CO2_PER_KWH, 3)

    return jsonify({
        "logs": filtered_logs,
        "energy": round(total_kwh, 3),
        "cost": round(total_cost, 2),
        "co2_emitted": total_co2,
        "co2_saved_if_off_8hr": saved_co2
    })

if __name__ == '__main__':
    app.run(debug=True)