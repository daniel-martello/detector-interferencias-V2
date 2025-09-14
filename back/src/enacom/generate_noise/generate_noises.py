import numpy as np
import pandas as pd

# ======================
# FUNCIONES DE INTERFERENCIA
# ======================

def agregar_ruido(df, nivel_db=5):
    """Agrega ruido gaussiano a los niveles"""
    df_mod = df.copy()
    ruido = nivel_db * np.random.randn(len(df))
    df_mod["Nivel_dBm"] = df_mod["Nivel_dBm"] + ruido
    return df_mod

def agregar_portadora_espuria(df, offset_hz=50000, amplitud_db=10):
    """Agrega una portadora espuria (pico artificial en cierta frecuencia)"""
    df_mod = df.copy()
    freq_central = df["Frecuencia_Hz"].mean()
    freq_espuria = freq_central + offset_hz
    idx_espuria = np.argmin(np.abs(df["Frecuencia_Hz"] - freq_espuria))
    for i in range(max(0, idx_espuria-8), min(len(df), idx_espuria+9)):
        distancia = abs(i - idx_espuria)
        factor = np.exp(-distancia/3)
        df_mod.at[i, "Nivel_dBm"] += amplitud_db * factor
    return df_mod

def agregar_canal_adyacente(df, amplitud_db=15, lado="superior"):
    """Simula un canal adyacente interferente"""
    df_mod = df.copy()
    freq_central = df["Frecuencia_Hz"].mean()
    offset = 200000 if lado == "superior" else -200000
    ancho = 150000

    freq_interferente = freq_central + offset
    for i, freq in enumerate(df["Frecuencia_Hz"]):
        if abs(freq - freq_interferente) < ancho/2:
            distancia_norm = abs(freq - freq_interferente) / (ancho/2)
            factor = np.cos(np.pi/2 * distancia_norm)
            df_mod.at[i, "Nivel_dBm"] += amplitud_db * factor
    return df_mod

def agregar_dropout(df, duracion_percent=10, profundidad_db=20):
    """Simula un dropout: caída temporal en los niveles"""
    df_mod = df.copy()
    duracion_puntos = int(len(df) * duracion_percent / 100)
    inicio = np.random.randint(0, len(df) - duracion_puntos)
    fin = inicio + duracion_puntos
    for i in range(inicio, fin):
        posicion_relativa = abs(i - (inicio + fin)/2) / (duracion_puntos/2)
        factor_caida = 1 - np.cos(np.pi/2 * posicion_relativa)
        df_mod.at[i, "Nivel_dBm"] -= profundidad_db * factor_caida
    return df_mod

def agregar_blocking(df, amplitud_db=20):
    """Simula un bloqueo (saturación general de la señal)"""
    df_mod = df.copy()
    elevacion = amplitud_db * (0.3 + 0.7*np.random.rand(len(df)))
    df_mod["Nivel_dBm"] = df_mod["Nivel_dBm"] + elevacion
    return df_mod

# ======================
# USO DEL SCRIPT
# ======================

# Cargar archivo (ajusta el separador si hace falta)
# df = pd.read_csv("CapturaInfoEspectro202506171602344063556.txt", sep="\t", header=None)
# df.columns = ["Frecuencia_Hz", "Nivel_dBm"]

# Aplicar una interferencia de ejemplo
# df_ruido = agregar_ruido(df, nivel_db=5)

# Guardar el resultado en un nuevo archivo
# df_ruido.to_csv("senal_con_ruido.txt", sep="\t", index=False, header=False)

# print("✅ Archivo generado: senal_con_ruido.txt")

