import numpy as np
import pandas as pd

from tradinglab.config import Configuracion, Costes, ReglasMotor
from tradinglab.motor import DiaSesion, Senal


def dia_de(barras, inicio_ms=930, fecha="2026-11-10", previo=None, atr=200.0):
    """Construye un día a mano. barras = [(o,h,l,c), ...] desde el minuto de sesión inicio_ms (930 = 09:30 NY)."""
    b = np.array(barras, dtype=float)
    n = len(b)
    ms = np.arange(inicio_ms, inicio_ms + n)
    base = pd.Timestamp(fecha) - pd.Timedelta(days=1) + pd.Timedelta(hours=18 + 5)  # 18:00 NY en invierno = 23:00 UTC
    ts = (base + pd.to_timedelta(ms, unit="m")).to_numpy()
    return DiaSesion(pd.Timestamp(fecha), "TEST", False, ts, b[:, 0], b[:, 1], b[:, 2], b[:, 3], np.full(n, 100.0),
                     ms.astype(np.int64), previo, atr)


class Fija:
    """Estrategia de prueba: devuelve señales predefinidas."""
    nombre = "fija"
    params = {}

    def __init__(self, senales):
        self._s = senales

    def senales(self, dia):
        return [Senal(**{**s.__dict__}) for s in self._s]


def cfg(ambiguedad="pesimista", slip=1, comision=0.62, atravesar=True, max_ops=2, una_dir=True):
    return Configuracion(costes=Costes(comision_lado=comision, slippage_ticks_stop=slip, limite_requiere_atravesar=atravesar),
                         reglas=ReglasMotor(ambiguedad=ambiguedad, max_operaciones_dia=max_ops, una_direccion=una_dir))
