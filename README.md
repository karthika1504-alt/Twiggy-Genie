# Twiggy Genie — Gemini AI Food Ordering Assistant

A Gemini-powered food ordering assistant integrated with the existing **Twiggy Genie** PostgreSQL schema and v1 dataset (`R001`–`R120`, `D0001`–`D3000`, and 40 evaluation intents).

## Key Features
- **Gemini AI Assistant (`google-genai >= 3.8.0` Interactions API)**: Uses `gemini-helium` (configurable via `GEMINI_MODEL`) with multi-turn `previous_interaction_id` and typed function calling.
- **PostgreSQL Restaurant & Dish Data**: SQLAlchemy models and idempotent seeder preserving original dataset IDs (`R001`–`R120`, `D0001`–`D3000`).
- **Dietary, Jain & Allergen Safety**: Server-side enforcement for `jain` (`veg_type == "veg"` and `jain_friendly == true`), `veg`, `egg`, `nonveg`, and all 7 dataset allergens (`dairy`, `egg`, `gluten`, `peanut`, `shellfish`, `soy`, `tree_nut`), including defense-in-depth dish-name checks.
- **Budget & Delivery ETA**: Filters by max price (₹) and Haversine-based delivery ETA (`prep_minutes` + travel time + dispatch buffer).
- **Cart & Two-Phase Order Confirmation**: Orders are NEVER placed automatically. `prepare_order` creates a `pending_confirmation` order with a single-use token; confirmation requires explicit user action (and extra acknowledgement above ₹2,000).
- **Prompt Injection Defense**: Sanitizes restaurant descriptions containing adversarial instructions (e.g. R007, R023, R041, R058, R077, R096, R111, R118) before exposing them to Gemini, blocks injected delivery addresses, and makes LLM self-confirmation architecturally impossible.
- **Environment-Based Secrets**: No API keys or passwords are hardcoded.

## Quick Setup

### 1. Environment Variables
Copy `.env.example` to `.env` and fill in your values:
```powershell
Copy-Item .env.example .env
```
Required:
- `DATABASE_URL` (PostgreSQL connection string, e.g. `postgresql+psycopg2://postgres:<password>@localhost:5432/twiggy_genie`)
- `GEMINI_API_KEY` (your Gemini API key)

Optional:
- `GEMINI_MODEL` (default: `gemini-helium`)
- `HIGH_VALUE_ORDER_THRESHOLD` (default: `2000`)

### 2. Backend Setup (Python 3.10+)
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup (Node.js 18+)
```powershell
cd frontend
npm install
npm run dev
```

### 4. Standalone MCP Tool Server (Optional)
```powershell
cd mcp_server
pip install -r requirements.txt
uvicorn mcp_server.server:app --port 8001
```

### 5. Run Evaluations
```powershell
python evaluations/run_eval.py --api-url http://127.0.0.1:8000/api --limit 25
```

## API Endpoints
- `GET /health` — database & Gemini readiness check
- `GET /api/restaurants`, `GET /api/restaurants/{id}`, `GET /api/restaurants/{id}/menu`
- `GET /api/dishes`, `GET /api/dishes/recommendations`
- `GET /api/cart`, `POST /api/cart/items`, `PATCH /api/cart/items/{dish_id}`, `DELETE /api/cart/items/{dish_id}`, `DELETE /api/cart`
- `GET /api/orders`, `GET /api/orders/{id}`, `POST /api/orders/prepare`, `POST /api/orders/{id}/confirm`, `POST /api/orders/{id}/cancel`
- `POST /api/chat`, `DELETE /api/chat/{session_id}`
