import unittest

import numpy as np

from tradinglab.espejo import comparar_inversa, verificar_espejo
from tradinglab.estrategias import Inversa
from tradinglab.motor import Senal, ejecutar
from tests.utilidades import Fija, cfg, dia_de


def compra_stop(nivel=100.0, stop=95.0, obj=110.0, act=1, exp=50):
    return Senal(act, 1, "stop", nivel, stop, obj, exp, "prueba")


class TestEjecucion(unittest.TestCase):
    def test_stop_y_objetivo_en_la_misma_vela_pesimista(self):
        barras = [(99, 99.5, 98.5, 99), (99, 100.5, 98.75, 100.25), (100, 100.5, 99.5, 100),
                  (100, 111, 94, 100)]  # vela 3 toca stop (95) y objetivo (110)
        d = dia_de(barras)
        r = ejecutar(Fija([compra_stop()]), [d], cfg("pesimista"))
        op = r.operaciones.iloc[0]
        self.assertEqual(op["motivo_salida"], "stop")
        self.assertTrue(op["ambigua"])
        self.assertAlmostEqual(op["precio_salida"], 94.75)  # stop 95 - 1 tick de deslizamiento
        self.assertEqual(op["precio_entrada"], 100.25)      # stop 100 + 1 tick

    def test_stop_y_objetivo_en_la_misma_vela_optimista(self):
        barras = [(99, 99.5, 98.5, 99), (99, 100.5, 98.75, 100.25), (100, 100.5, 99.5, 100), (100, 111, 94, 100)]
        r = ejecutar(Fija([compra_stop()]), [dia_de(barras)], cfg("optimista"))
        op = r.operaciones.iloc[0]
        self.assertEqual(op["motivo_salida"], "objetivo")
        self.assertTrue(op["ambigua"])
        self.assertEqual(op["precio_salida"], 110)

    def test_objetivo_en_vela_de_entrada_stop_es_seguro(self):
        # entrada por stop subiendo: si la misma vela llega al objetivo, ocurrió DESPUÉS de entrar -> no ambigua
        barras = [(99, 99.5, 98.5, 99), (99.5, 110.5, 99.25, 110)]
        r = ejecutar(Fija([compra_stop()]), [dia_de(barras)], cfg())
        op = r.operaciones.iloc[0]
        self.assertEqual(op["motivo_salida"], "objetivo_misma_vela")
        self.assertFalse(op["ambigua"])

    def test_stop_en_vela_de_entrada_es_ambiguo(self):
        # entrada por stop y la vela también toca el stop de pérdidas: no sabemos si el mínimo fue antes o después
        barras = [(99, 99.5, 98.5, 99), (99.5, 101, 94.5, 96)]
        r_p = ejecutar(Fija([compra_stop()]), [dia_de(barras)], cfg("pesimista"))
        r_o = ejecutar(Fija([compra_stop()]), [dia_de(barras)], cfg("optimista"))
        self.assertEqual(r_p.operaciones.iloc[0]["motivo_salida"], "stop_misma_vela")
        self.assertTrue(r_p.operaciones.iloc[0]["ambigua"])
        self.assertNotEqual(r_o.operaciones.iloc[0]["motivo_salida"], "stop_misma_vela")

    def test_hueco_a_traves_del_stop(self):
        barras = [(99, 99.5, 98.5, 99), (99.5, 100.5, 99.25, 100.25), (100, 100.5, 99.75, 100), (90, 91, 89, 90.5)]
        r = ejecutar(Fija([compra_stop()]), [dia_de(barras)], cfg())
        op = r.operaciones.iloc[0]
        self.assertEqual(op["motivo_salida"], "stop_hueco")
        self.assertAlmostEqual(op["precio_salida"], 89.75)  # apertura 90 - 1 tick, peor que el stop 95
        self.assertLess(op["pnl_neto"], (95 - 100.25) * 2)

    def test_hueco_en_la_entrada_llena_a_la_apertura(self):
        barras = [(99, 99.5, 98.5, 99), (102, 103, 101.5, 102.5)]  # abre por encima del stop de compra
        r = ejecutar(Fija([compra_stop()]), [dia_de(barras)], cfg())
        op = r.operaciones.iloc[0]
        self.assertEqual(op["precio_entrada"], 102.25)
        self.assertTrue(op["gap"])

    def test_limitada_exige_atravesar(self):
        s = Senal(1, 1, "limite", 100.0, 95.0, 110.0, 5, "lim")
        barras = [(101, 101.5, 100.5, 101), (101, 101.5, 100.0, 101), (101, 101.5, 100.5, 101)]  # toca 100 pero no lo atraviesa
        self.assertEqual(len(ejecutar(Fija([s]), [dia_de(barras)], cfg(atravesar=True)).operaciones), 0)
        self.assertEqual(len(ejecutar(Fija([s]), [dia_de(barras)], cfg(atravesar=False)).operaciones), 1)

    def test_cierre_por_hora(self):
        n = 400  # desde 09:30 hasta pasadas las 15:50
        barras = [(100, 100.5, 99.5, 100)] * n
        s = Senal(1, 1, "mercado", None, 50.0, 150.0, 2, "m")
        op = ejecutar(Fija([s]), [dia_de(barras)], cfg()).operaciones.iloc[0]
        self.assertEqual(op["motivo_salida"], "tiempo")
        self.assertEqual(int(op["barras"]), 1310 - 930 - 1 + 1)

    def test_limite_diario_y_una_direccion(self):
        barras = [(100, 101, 99.5, 100)] * 40  # cada vela alcanza el objetivo 100.75
        ss = [Senal(1, 1, "mercado", None, 99.0, 100.75, 1), Senal(5, -1, "mercado", None, 101, 99.0, 5),
              Senal(10, 1, "mercado", None, 99.0, 100.75, 10), Senal(15, 1, "mercado", None, 99.0, 100.75, 15)]
        r = ejecutar(Fija(ss), [dia_de(barras)], cfg(slip=0))
        self.assertEqual(len(r.operaciones), 2)
        self.assertTrue((r.operaciones["lado"] == 1).all())
        self.assertIn("descartada_direccion_del_dia", set(r.senales["estado"]))
        self.assertIn("descartada_limite_diario", set(r.senales["estado"]))


class TestEspejo(unittest.TestCase):
    def setUp(self):
        barras = [(99, 99.5, 98.5, 99), (99, 100.5, 98.75, 100.25), (100, 104, 99.5, 103), (103, 110.5, 102, 110)]
        self.d = dia_de(barras)
        self.r = ejecutar(Fija([compra_stop()]), [self.d], cfg())

    def test_espejo_cuadra(self):
        v = verificar_espejo(self.r, cfg())
        self.assertTrue((v["estado"] == "OK").all(), v.to_dict("records"))

    def test_espejo_detecta_manipulacion(self):
        self.r.operaciones.loc[0, "pnl_neto"] += 0.5
        v = verificar_espejo(self.r, cfg())
        self.assertEqual(v["estado"].iloc[0], "FALLO")

    def test_espejo_detecta_precio_fuera_de_vela(self):
        self.r.ejecuciones.loc[0, "precio"] = 200.0
        v = verificar_espejo(self.r, cfg())
        self.assertIn("fuera de la vela", v["problemas"].iloc[0])

    def test_inversa_sin_costes_ni_ambiguedad_reproduce_el_espejo(self):
        c = cfg(slip=0, comision=0.0, atravesar=False)
        base = Fija([compra_stop()])
        base.etiqueta = lambda: "fija"
        r = ejecutar(base, [self.d], c)
        inv = ejecutar(Inversa(base), [self.d], c)
        _, res = comparar_inversa(r, inv, c)
        self.assertFalse(res["hay_divergencia"], res["texto"])

    def test_inversa_con_costes_diverge_y_lo_explica(self):
        base = Fija([compra_stop()])
        base.etiqueta = lambda: "fija"
        r = ejecutar(base, [self.d], cfg())
        inv = ejecutar(Inversa(base), [self.d], cfg())
        tabla, res = comparar_inversa(r, inv, cfg())
        self.assertTrue(res["hay_divergencia"])
        self.assertEqual(inv.operaciones.iloc[0]["tipo_entrada"], "limite")
        self.assertIn("ticks", res["texto"])


if __name__ == "__main__":
    unittest.main()
