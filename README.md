# AI-Powered Structural Engineering and Bridge Design Recommendation System

An advanced Machine Learning based bridge analysis engine that predicts and recommends the most suitable bridge framework, materials, and support structures using civil engineering principles (AASHTO LRFD), structural analysis, and intelligent AI reasoning.

Developed for Civil Engineering students, Computer Science engineering students, and AI + Structural Simulation academic projects.

---

## 🏗️ Core Features & Capabilities

- **3-Layer Hybrid Architecture**:
  1. **Deterministic Rule-Based Engineering Layer**: Validates engineering constraints, checks spans, and enforces AASHTO standards to prevent physically impossible structures.
  2. **Machine Learning Prediction Layer**: Runs an ensemble model (Random Forest, XGBoost, and PyTorch Neural Networks) trained on historical and synthetic bridge data to predict optimal design configurations.
  3. **Gemini 2.5 Flash Reasoning Layer**: Explains design decisions, details engineering pros/cons, and provides optimization recommendations.
- **Comprehensive Structural Analysis (100% Local)**:
  - Bending Moment & Shear Force (AASHTO LRFD factored load combinations)
  - Beam Deflection Checks (against standard L/800 limit)
  - Dynamic Wind Pressure Calculation (based on aerodynamic drag)
  - Seismic Force Estimation (using site class soil amplification)
  - Thermal Stress & Expansion
  - Fatigue Life Estimation (via classical S-N curve damage models)
  - Natural Frequency & Vibration Resonance
- **Advanced Recommendation Engines**:
  - **Material Recommendation**: Scores and ranks Reinforced Concrete, Prestressed Concrete, Structural Steel, Composite Materials, and FRP based on 6 distinct environmental and load criteria.
  - **Framework Recommendation**: Synthesizes custom selections for deck, piers, foundation, supports, and aerodynamic features.
  - **Simulation-Ready Outputs**: Formulates stress points, load vectors, and vibration characteristics ready to feed directly into 3D simulation tools.
- **RESTful API back-end**: Fully async FastAPI application with PostgreSQL database persistence and automated OpenAPI documentation.

---

## 🛠️ Technology Stack

- **API Framework**: FastAPI, Uvicorn, Pydantic v2
- **Database**: PostgreSQL (Docker-based), SQLAlchemy 2.0 (async), asyncpg, Alembic
- **Machine Learning**: Scikit-Learn, XGBoost, PyTorch (CUDA GPU enabled), Joblib
- **Data Engineering**: Pandas, NumPy
- **Generative AI**: google-genai (Gemini 2.5 Flash / Lite)

---

## 🗃️ Database Schema

The PostgreSQL database manages 9 structured tables:
1. `users` — Stores system user information.
2. `bridge_inputs` — Tracks every design query and fixed/variable parameter submitted.
3. `bridge_predictions` — Stores ML pipeline predictions and framework classes.
4. `structural_analyses` — Keeps detailed computed stresses, bending, shear, and safety checks.
5. `material_recommendations` — Preserves primary/secondary material choices and environmental scores.
6. `durability_analyses` — Stores predicted lifespan, corrosion risk, and maintenance schedules.
7. `simulation_results` — Holds simulation-ready stress points and load vectors.
8. `historical_bridge_data` — Historical reference data used for model training.
9. `engineering_constraints` — Enforces structural and safety rules for the 8 bridge types.

---

## 🚀 Setup & Execution

### 1. Prerequisites
- Docker & Docker Compose
- Python 3.11–3.14 (managed ideally via [uv](https://github.com/astral-sh/uv))

### 2. Configure Environment
Clone the template env file:
```bash
cp .env.example .env
```
Open `.env` and fill in your details, including your **Google Studio API key** (`GEMINI_API_KEY`) if you want the explanation layer active (the system will degrade gracefully to local templates if no key is found).

### 3. Spin up PostgreSQL via Docker
```bash
docker compose up -d
```

### 4. Create Virtual Environment & Install Dependencies
Using `uv` for lightning-fast installation:
```bash
uv venv
uv pip install -r requirements.txt
```
Or standard pip:
```bash
python -m venv .venv
source .venv/bin/activate  # Or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 5. Setup and Seed Database
Run the setup script to create database tables and seed engineering constraints:
```bash
python scripts/setup_db.py
```

### 6. Generate Training Dataset & Train ML Models
Generate 10,000 synthetic bridge designs matching mathematical engineering distributions and train the models:
```bash
# 1. Generate the training data CSV
python scripts/generate_training_data.py

# 2. Train the ensemble ML models (Random Forest, XGBoost, Neural Network)
python scripts/train_model.py
```

### 7. Run the API Server
Start the FastAPI server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Visit http://127.0.0.1:8000/docs to explore the interactive OpenAPI (Swagger) documentation!

---

## 🧪 Testing

Run the comprehensive unit and integration test suite:
```bash
pytest -v
```

---

## 📡 API Reference Example

### Run Bridge Analysis
- **URL**: `POST /api/v1/bridge/analyze`
- **Payload**:
```json
{
  "bridge_type": "Suspension Bridge",
  "span_length": 1200.0,
  "width": 35.0,
  "height": 85.0,
  "soil_type": "Rock",
  "dead_load": 4500.0,
  "live_load": 7000.0,
  "wind_load": 32.0,
  "earthquake_load": 8.1,
  "thermal_expansion": 42.0,
  "fatigue_life_requirement": 100.0,
  "traffic_density": "High",
  "drainage_requirement": "Advanced",
  "climate_condition": "Coastal Humid"
}
```

- **Response Outline**:
```json
{
  "prediction_id": "a5d892d1-9252-47ef-baee-56453de2b46a",
  "recommended_framework": {
    "deck_structure": "Composite Steel-Concrete Deck",
    "foundation_type": "Deep Caisson Foundation",
    "support_system": "Earth-Anchored Towers with Suspenders",
    "pier_design": "Hammerhead Pier with Wall Support",
    "reinforcement_pattern": "Longitudinal prestressed + high-tensile wire",
    "cable_arrangement": "Main cables with vertical suspenders at 12 m spacing",
    "expansion_joint_placement": "At tower portals and modular joints at abutments",
    "drainage_system": "Advanced Pump-Assisted Scuppers",
    "aerodynamic_shape": "Streamlined trapezoidal box girder section"
  },
  "structural_analysis": {
    "load_distribution_efficiency": "92.5%",
    "stress_handling_capacity": "Adequate — utilisation ratio 0.65",
    "deflection_prediction": "1500 mm (limit: 1500 mm — SAFE)",
    "wind_resistance": "Aerodynamically stable up to 65 m/s",
    "earthquake_resistance": "Seismically isolated structure",
    "thermal_stability": "Adequate thermal expansion room provided",
    "fatigue_performance": "Designed for 120-year finite fatigue life",
    "vibration_stability": "Torsional natural frequency clear of wind excitation"
  },
  "material_recommendation": {
    "primary_material": "High-Strength Structural Steel (Grade 50W)",
    "secondary_material": "Prestressed Concrete",
    "corrosion_protection": "Epoxy coatings and sacrificial zinc anodes"
  },
  "durability_analysis": {
    "estimated_lifespan_years": 105.0,
    "maintenance_interval": "Routine inspection every 2 years",
    "corrosion_risk": "Low (protected)",
    "durability_score": 93.4
  },
  "risk_assessment": {
    "failure_probability": "0.0014%",
    "risk_level": "Low",
    "critical_points": [
      "Anchorage chambers — cable corrosion monitoring required",
      "Tower base — maximum flexural loading under seismic excitation"
    ]
  },
  "simulation_ready_data": {
    "stress_points": [...],
    "load_vectors": [...],
    "dynamic_response": "First natural frequency: 0.12 Hz",
    "critical_deflection_zones": ["Mid-span (x = 600.0 m)"]
  },
  "gemini_reasoning": {
    "why_this_framework": "A suspension bridge structure was selected because...",
    "advantages": ["Longest span capability", "Efficient material usage"],
    "limitations": ["High construction cost", "Requires specialized maintenance"],
    "optimization_suggestions": ["Use high-performance carbon-fiber wires to reduce dead weight"]
  },
  "validation_warnings": [],
  "ml_confidence": 0.94,
  "analysis_timestamp": "2026-06-01T17:48:00.000Z"
}
```
