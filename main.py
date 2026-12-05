from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import requests
import pandas as pd
import ta
import yfinance as yf

app = FastAPI()

CRIPTO = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT"]
FOREX = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "ORO_XAU": "GC=F"
}
BINANCE_BASE = "https://" + "data-api." + "binance.vision" + "/api/v3"

def analizar_df(df: pd.DataFrame, simbolo: str, intervalo: str):
    rsi = ta.momentum.RSIIndicator(df["close"], window=7).rsi().iloc[-1]
    bb = ta.volatility.BollingerBands(df["close"], window=14, window_dev=2)
    bb_alta = bb.bollinger_hband().iloc[-1]
    bb_baja = bb.bollinger_lband().iloc[-1]
    precio = float(df["close"].iloc[-1])

    if rsi < 28 and precio <= bb_baja * 1.0005:
        direccion = "COMPRA (SUBE) 🟢"
        confianza = "Alta (Rebote en soporte + Sobreventa)"
    elif rsi > 72 and precio >= bb_alta * 0.9995:
        direccion = "VENTA (BAJA) 🔴"
        confianza = "Alta (Rechazo en resistencia + Sobrecompra)"
    elif rsi < 45:
        direccion = "COMPRA (SUBE) 🟢"
        confianza = "Media (Impulso alcista 1m)"
    else:
        direccion = "VENTA (BAJA) 🔴"
        confianza = "Media (Impulso bajista 1m)"

    return {
        "activo": simbolo,
        "precio": round(precio, 5),
        "rsi": round(rsi, 2),
        "direccion": direccion,
        "confianza": confianza,
        "vencimiento": intervalo
    }

@app.get("/api/precios")
def listar_precios():
    datos = []
    for c in CRIPTO:
        r = requests.get(f"{BINANCE_BASE}/ticker/24hr?symbol={c}").json()
        datos.append({
            "simbolo": c,
            "tipo": "CRIPTO 24/7",
            "precio": round(float(r["lastPrice"]), 4),
            "cambio": round(float(r["priceChangePercent"]), 2)
        })
    for nombre, ticker in FOREX.items():
        try:
            hist = yf.Ticker(ticker).history(period="2d", interval="1h")
            if len(hist) >= 2:
                actual = float(hist["Close"].iloc[-1])
                previo = float(hist["Close"].iloc[-2])
                cambio = ((actual - previo) / previo) * 100
                datos.append({
                    "simbolo": nombre,
                    "tipo": "FOREX REAL (L-V)",
                    "precio": round(actual, 5),
                    "cambio": round(cambio, 2)
                })
        except Exception:
            pass
    return datos

@app.get("/api/analizar/{simbolo}")
def analizar_activo(simbolo: str, tiempo: str = "1m"):
    if simbolo in CRIPTO:
        url = f"{BINANCE_BASE}/klines?symbol={simbolo}&interval={tiempo}&limit=40"
        res = requests.get(url).json()
        df = pd.DataFrame(res, columns=[
            "time", "open", "high", "low", "close", "volume",
            "ct", "qav", "nt", "tbv", "tqv", "ig"
        ])
        df["close"] = df["close"].astype(float)
        return analizar_df(df, simbolo, tiempo)
    elif simbolo in FOREX:
        hist = yf.Ticker(FOREX[simbolo]).history(period="1d", interval=tiempo)
        df = pd.DataFrame({"close": hist["Close"].values})
        return analizar_df(df, simbolo, tiempo)

@app.get("/", response_class=HTMLResponse)
def servir_interfaz():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()
