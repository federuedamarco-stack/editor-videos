import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from tradinglab import datos as D
from tradinglab import experimentos as X
from tradinglab.fondeo import ReglasFondeo, _simular
from tradinglab.motor import construir_dias
from tradinglab.walkforward import walkforward


def _dias(inicio="2025-02-17", fin="2025-03-28"):
    df = D.generar_sinteticos(semilla=9, inicio=inicio, fin=fin)
    p = D.preparar_sesiones(df)
    _, dec = D.seleccionar_contrato(p)
    return construir_dias(p, dec)


class TestBloqueoFinal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dias = _dias()

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self._orig = X.DIR_EXPERIMENTOS
        X.DIR_EXPERIMENTOS = self.tmp

    def tearDown(self):
        X.DIR_EXPERIMENTOS = self._orig
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_investigacion_no_incluye_el_final(self):
        part = X.Particion(self.dias, "U")
        fin_inv = max(d.fecha for d in part.investigacion)
        self.assertLess(fin_inv, part.inicio_final)
        self.assertTrue(len(part.desarrollo) > len(part.validacion) > 0)

    def test_final_exige_confirmacion_y_registra_accesos(self):
        part = X.Particion(self.dias, "U")
        with self.assertRaises(X.PeriodoBloqueado):
            part.final(False, "curiosidad")
        f = part.final(True, "evaluación única")
        self.assertTrue(all(d.fecha >= part.inicio_final for d in f))
        part2 = X.Particion(self.dias, "U")
        self.assertEqual(len(part2.estado["accesos"]), 1)

    def test_bloqueo_congelado_aunque_lleguen_mas_datos(self):
        p1 = X.Particion(self.dias[:-5], "U")
        p2 = X.Particion(self.dias, "U")
        self.assertEqual(p1.inicio_final, p2.inicio_final)

    def test_registro_conserva_todo(self):
        X.registrar({"tipo": "cambio_unico", "decision": "DESCARTAR"})
        X.registrar({"tipo": "cambio_unico", "decision": "CONSERVAR"})
        reg = X.leer_registro()
        self.assertEqual(reg["decision"].tolist(), ["DESCARTAR", "CONSERVAR"])
        self.assertTrue(reg["version_codigo"].notna().all())

    def test_ciclo_de_investigacion_registra_y_no_mira_el_final(self):
        from tradinglab.investigacion import ciclo
        part = X.Particion(self.dias, "U")
        r = ciclo("orb", part, max_iter=2, log=lambda *a: None)
        reg = X.leer_registro()
        self.assertIn("linea_base", set(reg["tipo"]))
        for ops in (r["ops_dev"], r["ops_val"]):
            if len(ops):
                self.assertTrue((pd.to_datetime(ops["fecha_sesion"]) < part.inicio_final).all())


class TestWalkForward(unittest.TestCase):
    def test_fuera_de_muestra_solo_en_ventanas_de_prueba(self):
        dias = _dias("2025-02-17", "2025-03-21")
        tabla, oos, res = walkforward("orb", dias)
        self.assertGreater(len(tabla), 0)
        if len(oos):
            for p, g in oos.groupby("pliegue"):
                t = tabla.iloc[p - 1]
                self.assertTrue((g["fecha_sesion"] >= t["desde_test"]).all() and (g["fecha_sesion"] <= t["hasta_test"]).all())


class TestFondeo(unittest.TestCase):
    def test_perdida_diaria(self):
        r = ReglasFondeo()
        self.assertEqual(_simular([np.array([-600.0, -500.0])], r, 1)[0], "suspende_perdida_diaria")

    def test_aprueba_con_consistencia(self):
        r = ReglasFondeo()
        dias = [np.array([700.0])] * 6
        self.assertEqual(_simular(dias, r, 1), ("aprueba", 5))

    def test_consistencia_bloquea_un_dia_enorme(self):
        r = ReglasFondeo()
        dias = [np.array([2900.0])] + [np.array([50.0])] * 10
        self.assertNotEqual(_simular(dias, r, 1)[0], "aprueba")

    def test_drawdown_dinamico(self):
        r = ReglasFondeo()
        dias = [np.array([900.0]), np.array([900.0]), np.array([-950.0]), np.array([-950.0]), np.array([-200.0])]
        self.assertEqual(_simular(dias, r, 1)[0], "suspende_drawdown")


if __name__ == "__main__":
    unittest.main()
