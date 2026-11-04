# Clinical Hallucination & Citation Verification Framework

> **A High-Stakes Patient Safety & Groundedness Audit Gateway for Medical RAG Applications.**  
> Audits clinical recommendations, drug dosages, and citations against official DailyMed & openFDA pharmacology guidelines.

---

## 🌟 Key Capabilities & Architecture

1. **RAG & Bring-Your-Own-Answer (BYOA) Auditing**: Supports generating answers via LLM + immediate audit, OR auditing arbitrary external prescriptions pasted by a prescriber.
2. **Clinical Text Cleaning & Chunker**: Preserves clinical syntax: `0.5 mg`, `mg/kg`, `q6h`, percentages, and drug section headers.
3. **Deterministic Quantity & Unit Parser**: Standardizes dosage values, ranges (`200-400 mg`), frequencies (`q4-6h`, `twice daily`), and patient populations (`pediatric`, `renal`, `adult`).
4. **Fatal Error Detection Engine**:
   - Catches **10x Acute Overdoses** (e.g. 5000mg Paracetamol).
   - Catches **Adult-to-Child Swaps** (prescribing adult 1000mg dose to a 6-year-old).
   - Catches **Ignored Contraindications** (e.g. NSAIDs in severe renal failure).
   - Catches **Unit Swaps** (grams vs milligrams).
5. **Citation Integrity Audit**: Validates citation existence, document pointer, relevance, and clinical support vs contradiction.
6. **Critical-Claim Safety Gate**: Forces an automated **`FATAL RISK`** verdict and safety score drop if any fatal medical hazard is detected.
7. **2026 Trending Era UI/UX**: Sleek dark/light clinical console, live stage timers, interactive 1-click test scenarios, side-by-side Raw vs Audit views, and live evaluation benchmark dashboard.

---

## 🚀 Quickstart: Running Locally

### 1. Backend Setup
```bash
cd backend
python3 -m venv venv
source venv/bin/activate       # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000
```
- API Health: `http://localhost:8000/health`
- Interactive API Docs: `http://localhost:8000/docs`

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
- Open `http://localhost:5173` in your browser.

---

## 🐳 Production Deployment (Docker Compose)

```bash
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`

---

## 🧪 Automated Benchmarking (Sprint Task T2.4)

Run the automated error-injection evaluation suite:
```bash
# In backend terminal
python3 -c "
from app.main import app
from fastapi.testclient import TestClient
client = TestClient(app)
res = client.get('/api/v1/evaluation/run')
print('Evaluation Accuracy:', res.json()['accuracy_pct'], '%')
"
```
Or directly from the **Benchmarks** tab on the web dashboard.
