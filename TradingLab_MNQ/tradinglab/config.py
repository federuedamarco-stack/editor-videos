"""Parámetros del instrumento, costes y reglas de ejecución.

Todo lo que cambia el resultado de un backtest vive aquí, para que dos
estrategias comparadas usen exactamente las mismas reglas.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_DATOS = RAIZ / "datos"
DIR_MUESTRA = DIR_DATOS / "muestra"
DIR_ENTRADA = DIR_DATOS / "entrada"
DIR_ALMACEN = DIR_DATOS / "almacen"
DIR_SALIDAS = RAIZ / "salidas"
DIR_EXPERIMENTOS = RAIZ / "experimentos"

ZONA_MERCADO = "America/New_York"  # CME publica horarios de sesión en hora de Chicago; usamos Nueva York (RTH 09:30-16:00)
URL_MUESTRA = "https://historicalfuturesdata.com/samples/MNQ/1m/cme.mnq.bars.1m.2026-11.parquet"


@dataclass(frozen=True)
class Instrumento:
    nombre: str = "MNQ"
    descripcion: str = "Micro E-mini Nasdaq-100 (CME)"
    tick: float = 0.25
    valor_punto: float = 2.0  # USD por punto y contrato -> 0,50 USD por tick

    @property
    def valor_tick(self) -> float:
        return self.tick * self.valor_punto

    def redondear(self, precio: float) -> float:
        return round(round(precio / self.tick) * self.tick, 10)


@dataclass(frozen=True)
class Costes:
    comision_lado: float = 0.62          # USD por contrato y lado (bróker + exchange + NFA, aproximado)
    slippage_ticks_stop: int = 1          # órdenes stop y a mercado pagan este deslizamiento
    slippage_ticks_limite: int = 0        # las limitadas se llenan a su precio o mejor
    limite_requiere_atravesar: bool = True  # una limitada sólo se llena si el precio la ATRAVIESA (no basta tocar)


@dataclass(frozen=True)
class ReglasMotor:
    contratos: int = 1
    ambiguedad: str = "pesimista"       # 'pesimista' u 'optimista' cuando stop y objetivo caben en la misma vela
    max_operaciones_dia: int = 2
    una_direccion: bool = True          # la 2ª operación del día sólo en la dirección de la 1ª
    hora_ultima_entrada: str = "15:30"  # hora de Nueva York
    hora_salida: str = "15:50"          # cierre forzoso (a la apertura de esa vela)


@dataclass
class Configuracion:
    instrumento: Instrumento = field(default_factory=Instrumento)
    costes: Costes = field(default_factory=Costes)
    reglas: ReglasMotor = field(default_factory=ReglasMotor)

    def como_dict(self) -> dict:
        return {"instrumento": asdict(self.instrumento), "costes": asdict(self.costes), "reglas": asdict(self.reglas)}


def minuto_sesion(hhmm: str) -> int:
    """Convierte 'HH:MM' (hora de Nueva York) en minutos desde la apertura Globex (18:00)."""
    h, m = hhmm.split(":")
    return (int(h) * 60 + int(m) - 18 * 60) % 1440
