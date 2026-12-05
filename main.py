from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import requests
import math

app = FastAPI()

PARES = {
    "BTCUSDT": {"kraken": "XBTUSD", "res": "XXBTZUSD", "nombre": "Bitcoin (BTC/USD)"},
    "ETHUSDT": {"kraken": "ETHUSD", "res": "XETHZUSD", "nombre": "Ethereum (ETH/USD)"},
    "SOLUSDT": {"kraken": "SOLUSD", "res": "SOLUSD", "nombre": "Solana (SOL/USD)"},
    "XRPUSDT": {"kraken": "XRPUSD", "res": "XXRPZUSD", "nombre": "Ripple (XRP/USD)"},
    "ADAUSDT": {"kraken": "ADAUSD", "res": "ADAUSD", "nombre": "Cardano (ADA/USD)"}
}

KRAKEN_API = "https://" + "api.kraken.com" + "/0/public"

def calcular_rsi(cierres, periodo=7):
    ganancias, perdidas = [], []
    for i in range(1, len(cierres)):
        diff = cierres[i] - cierres[i - 1]
        ganancias.append(max(diff, 0))
        perdidas.append(max(-diff, 0))
    avg_g = sum(ganancias[-periodo:]) / periodo
    avg_p = sum(perdidas[-periodo:]) / periodo
    if avg_p == 0:
        return 100.0
    rs = avg_g / avg_p
    return 100 - (100 / (1 + rs))

@app.get("/api/precios")
def listar_precios():
    datos = []
    pares_str = ",".join([v["kraken"] for v in PARES.values()])
    try:
        r = requests.get(f"{KRAKEN_API}/Ticker?pair={pares_str}", timeout=8).json()
        res = r.get("result", {})
        for codigo, info in PARES.items():
            item = res.get(info["res"]) or res.get(info["kraken"])
            if item:
                actual = float(item["c"][0])
                apertura = float(item["o"])
                cambio = ((actual - apertura) / apertura) * 100 if apertura else 0
                datos.append({
                    "simbolo": codigo,
                    "tipo": info["nombre"],
                    "precio": round(actual, 4),
                    "cambio": round(cambio, 2)
                })
    except Exception as e:
        return {"error": str(e)}
    return datos

@app.get("/api/analizar/{simbolo}")
def analizar_activo(simbolo: str, tiempo: str = "1m"):
    info = PARES.get(simbolo, PARES["BTCUSDT"])
    minutos = int(tiempo.replace("m", ""))
    try:
        url = f"{KRAKEN_API}/OHLC?pair={info['kraken']}&interval={minutos}"
        r = requests.get(url, timeout=8).json()
        res = r.get("result", {})
        velas = res.get(info["res"]) or res.get(info["kraken"])
        cierres = [float(v[4]) for v in velas[-30:]]
        
        precio = cierres[-1]
        rsi = calcular_rsi(cierres, periodo=7)
        
        ventana = cierres[-14:]
        media = sum(ventana) / len(ventana)
        desv = math.sqrt(sum((x - media) ** 2 for x in ventana) / len(ventana))
        bb_alta = media + (2 * desv)
        bb_baja = media - (2 * desv)

        if rsi < 30 and precio <= bb_baja * 1.001:
            direccion = "COMPRA (SUBE) 🟢"
            confianza = "Alta (Sobreventa + Soporte BB)"
        elif rsi > 70 and precio >= bb_alta * 0.999:
            direccion = "VENTA (BAJA) 🔴"
            confianza = "Alta (Sobrecompra + Resistencia BB)"
        elif rsi < 48:
            direccion = "COMPRA (SUBE) 🟢"
            confianza = "Media (Impulso alcista 1m)"
        else:
            direccion = "VENTA (BAJA) 🔴"
            confianza = "Media (Impulso bajista 1m)"

        return {
            "activo": info["nombre"],
            "precio": round(precio, 4),
            "rsi": round(rsi, 2),
            "direccion": direccion,
            "confianza": confianza,
            "vencimiento": tiempo
        }
    except Exception as e:
        return {
            "activo": simbolo,
            "precio": 0,
            "rsi": 0,
            "direccion": "REINTENTAR ⚠️",
            "confianza": f"Error de red: {str(e)}",
            "vencimiento": tiempo
        }

@app.get("/", response_class=HTMLResponse)
def servir_interfaz():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()
