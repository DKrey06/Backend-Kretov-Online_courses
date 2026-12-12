from fastapi import FastAPI
import time

app = FastAPI(title="Reports Service")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/generate-report")
def generate_report(data: dict):
    time.sleep(0.5)
    print(f"[reports] Сгенерирован отчёт для: {data}")
    return {"report": "Успешно сгенерирован", "details": data}