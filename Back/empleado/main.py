from fastapi import FastAPI
import routes

app = FastAPI(title="FastAPI Empleado")

app.include_router(routes.router)
