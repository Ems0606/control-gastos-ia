from fastapi import FastAPI

app = FastAPI(title="Control de gastos con IA", version="0.1.0")


@app.get("/salud")
def salud():
    return {"estado": "ok"}
