from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import requests
import pandas as pd
import ta

app = FastAPI()

ACTIVOS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT"]
BINANCE_BASE = "https://" + "api." + "binance.com" + "/api/v3"


def obtener_datos_y_analizar(simbolo: str, intervalo: str = "3m"):
    url = f"{BINANCE_BASE}/klines?symbol={simbolo}&interval={intervalo}&limit=50"
    respuesta = requests.get(url).json()
    
    df = pd.DataFrame(respuesta, columns=[
        "time", "open", "high", "low", "close", "volume", 
        "close_time", "qav", "num_trades", "taker_base_vol", "taker_quote_vol", "ignore"
    ])
    df["close"] = df["close"].astype(float)
    
    rsi = ta.momentum.RSIIndicator(df["close"], window=14).rsi().iloc[-1]
    bb = ta.volatility.BollingerBands(df["close"], window=20, window_dev=2)
    bb_alta = bb.bollinger_hband().iloc[-1]
    bb_baja = bb.bollinger_lband().iloc[-1]
    precio_actual = df["close"].iloc[-1]

    if rsi < 32 and precio_actual <= bb_baja * 1.001:
        direccion = "COMPRA (SUBE) 🟢"
        confianza = "Alta (Sobreventa + Soporte BB)"
    elif rsi > 68 and precio_actual >= bb_alta * 0.999:
        direccion = "VENTA (BAJA) 🔴"
        confianza = "Alta (Sobrecompra + Resistencia BB)"
    elif rsi < 45:
        direccion = "COMPRA (SUBE) 🟢"
        confianza = "Media (Tendencia alcista leve)"
    else:
        direccion = "VENTA (BAJA) 🔴"
        confianza = "Media (Tendencia bajista leve)"

    return {
        "activo": simbolo,
        "precio": round(precio_actual, 4),
        "rsi": round(rsi, 2),
        "direccion": direccion,
        "confianza": confianza,
        "vencimiento": intervalo
    }

@app.get("/api/precios")
def listar_precios():
    datos = []
    for activo in ACTIVOS:
        url = f"{BINANCE_BASE}/ticker/24hr?symbol={activo}"
        r = requests.get(url).json()
        datos.append({
            "simbolo": activo,
            "precio": round(float(r["lastPrice"]), 4),
            "cambio": round(float(r["priceChangePercent"]), 2)
        })
    return datos

@app.get("/api/analizar/{simbolo}")
def analizar_activo(simbolo: str, tiempo: str = "3m"):
    return obtener_datos_y_analizar(simbolo, tiempo)

@app.get("/", response_class=HTMLResponse)
def servir_interfaz():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()
