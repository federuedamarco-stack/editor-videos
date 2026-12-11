import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from tradinglab import datos as D
from tradinglab import estrategias as E
from tradinglab.indicadores import pivotes, velas_n_minutos
from tradinglab.motor import DiaSesion, construir_dias


def _truncar(d: DiaSesion, k: int) -> DiaSesion:
    s = slice(0, k + 1)
    return DiaSesion(d.fecha, d.contrato, d.cambio_contrato, d.ts[s], d.o[s], d.h[s], d.l[s], d.c[s], d.v[s], d.ms[s], d.previo, d.atr)


class TestSinAnticipacion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        df = D.generar_sinteticos(semilla=3, inicio="2025-03-03", fin="2025-03-20")
        p = D.preparar_sesiones(df)
        _, dec = D.seleccionar_contrato(p)
        cls.dias = construir_dias(p, dec)

    def test_pivotes_no_cambian_al_truncar(self):
        rng = np.random.RandomState(1)
        h = np.cumsum(rng.randn(300)) + 100
        l = h - 1
        ph, pl = pivotes(h, l, 3, 3)
        for k in (50, 120, 299):
            ph_k, pl_k = pivotes(h[:k + 1], l[:k + 1], 3, 3)
            self.assertEqual(ph_k, [x for x in ph if x[1] <= k])
            self.assertEqual(pl_k, [x for x in pl if x[1] <= k])

    def test_vela_de_5_minutos_incompleta_no_se_usa(self):
        ms = np.arange(930, 937)  # 09:30..09:36 -> el grupo 09:35-09:39 está incompleto
        h = np.arange(7, dtype=float); l = h - 1
        alto, bajo, conocida = velas_n_minutos(h, l, ms, 5)
        self.assertEqual(len(alto), 1)
        self.assertEqual(int(conocida[0]), 4)

    def test_todas_las_estrategias_sin_anticipacion(self):
        """Las señales activas hasta k son idénticas con el día completo o cortado en k."""
        for nombre in E.CATALOGO:
            est = E.crear(nombre)
            for d in self.dias[2:8]:
                completas = est.senales(d)
                for k in range(900, d.n, 37):
                    cortas = est.senales(_truncar(d, k))
                    a = [(s.idx_activa, s.lado, s.tipo, s.precio, s.stop, s.objetivo) for s in completas if s.idx_activa <= k]
                    b = [(s.idx_activa, s.lado, s.tipo, s.precio, s.stop, s.objetivo) for s in cortas]
                    self.assertEqual(a, b, f"{nombre} {d.fecha:%Y-%m-%d} k={k}")


class TestHorarioYContratos(unittest.TestCase):
    def test_cambio_de_hora_noviembre_y_marzo(self):
        ts = pd.to_datetime(["2026-10-30 13:30", "2026-11-02 14:30", "2025-03-07 14:30", "2025-03-10 13:30"], utc=True)
        df = pd.DataFrame({"ts": ts, "symbol": "X", "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1})
        p = D.preparar_sesiones(df)
        self.assertTrue((p["min_sesion"] == 930).all(), p["ts_et"].tolist())  # todas son las 09:30 de Nueva York
        self.assertTrue(p["rth"].all())

    def test_dia_de_sesion_empieza_a_las_18(self):
        ts = pd.to_datetime(["2026-11-09 22:59", "2026-11-09 23:00"], utc=True)  # 17:59 y 18:00 NY
        df = pd.DataFrame({"ts": ts, "symbol": "X", "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1})
        p = D.preparar_sesiones(df)
        self.assertEqual(p["fecha_sesion"].dt.strftime("%Y-%m-%d").tolist(), ["2026-11-09", "2026-11-10"])

    def test_seleccion_de_contrato_usa_solo_la_sesion_anterior(self):
        filas = []
        for fecha, vh, vm in (("2025-03-10", 1000, 10), ("2025-03-11", 10, 5000), ("2025-03-12", 10, 5000)):
            t = pd.Timestamp(fecha + " 14:30", tz="UTC")
            filas += [{"ts": t, "symbol": "MNQH5", "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "volume": vh},
                      {"ts": t, "symbol": "MNQM5", "open": 260.0, "high": 261.0, "low": 259.0, "close": 260.0, "volume": vm}]
        p = D.preparar_sesiones(D.normalizar(pd.DataFrame(filas)))
        sel, dec = D.seleccionar_contrato(p)
        # el 11 el M5 ya tiene más volumen, pero el 10 lo tenía el H5 -> el 11 se sigue usando H5
        self.assertEqual(dec["contrato"].tolist(), ["MNQH5", "MNQH5", "MNQM5"])
        self.assertEqual(dec["cambio_contrato"].tolist(), [False, False, True])
        self.assertEqual(sel.groupby("fecha_sesion")["symbol"].nunique().max(), 1)  # nunca se mezclan
        self.assertEqual(sel["volume"].tolist(), [1000, 10, 5000])                  # ni se suman volúmenes

    def test_niveles_previos_del_mismo_contrato_en_el_cambio(self):
        df = D.generar_sinteticos(semilla=5, inicio="2025-03-03", fin="2025-03-20")
        p = D.preparar_sesiones(df)
        _, dec = D.seleccionar_contrato(p)
        dias = construir_dias(p, dec)
        cambio = [d for d in dias if d.cambio_contrato]
        self.assertEqual(len(cambio), 1)
        d = cambio[0]
        prev_m5 = p[(p["symbol"] == d.contrato) & (p["rth"]) & (p["fecha_sesion"] < d.fecha)]
        ult = prev_m5[prev_m5["fecha_sesion"] == prev_m5["fecha_sesion"].max()]
        self.assertAlmostEqual(d.previo["rth_high"], ult["high"].max())


class TestImportador(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ent, self.alm, self.sal = self.tmp / "ent", self.tmp / "alm", self.tmp / "sal"
        self.ent.mkdir()
        df = D.generar_sinteticos(semilla=2, inicio="2025-02-24", fin="2025-03-07")
        df = df[df["symbol"] == "MNQH5"]
        a = df[df["ts"] < "2025-03-03"]
        b = df[df["ts"] >= "2025-02-28"]  # solapa con a
        a.assign(ts=a["ts"].dt.strftime("%Y-%m-%d %H:%M:%S")).to_csv(self.ent / "MNQH5_parte1.csv", index=False)
        b.assign(ts=b["ts"].dt.strftime("%Y-%m-%d %H:%M:%S")).rename(columns={"symbol": "contract", "ts": "timestamp"}) \
            .to_csv(self.ent / "MNQH5_parte2.csv", index=False, sep=";")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_reanuda_detecta_solapes_y_cobertura(self):
        from tradinglab.importador import importar
        r1 = importar(self.ent, self.alm, log=lambda *a: None, max_archivos=1, salida=self.sal)  # "interrupción"
        self.assertEqual(r1["nuevos"], 1)
        r2 = importar(self.ent, self.alm, log=lambda *a: None, salida=self.sal)
        self.assertEqual((r2["nuevos"], r2["saltados"]), (1, 1))
        self.assertEqual(len(r2["solapes"]), 1)
        self.assertEqual(r2["solapes"][0]["cierres_distintos"], 0)
        cob = pd.read_csv(self.sal / "cobertura.csv", sep=";")
        self.assertIn("pendiente", set(cob["tipo"]))
        res = cob[cob["tipo"] == "resumen"].iloc[0]
        self.assertTrue(str(res["hasta_utc"]).startswith("2025-03-07"))  # fecha final sacada del contenido


if __name__ == "__main__":
    unittest.main()
