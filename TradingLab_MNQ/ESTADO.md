# ESTADO de TradingLab MNQ

Versión 1.0.0 · construido el 11-12-2026 en un contenedor Linux (Python 3.13, pandas 2, pyarrow).
Los cinco bloques están terminados en el entorno de construcción. Lo que queda por verificar en Windows,
NinjaTrader o MT5 está marcado abajo.

## Bloques

| Bloque | Estado | Qué hay |
|---|---|---|
| 1. Recorrido mínimo | HECHO | importar → pivotes sin anticipación → estrategia original → espejo contable operación a operación → CSV → informe HTML → ZIP |
| 2. Inversa ejecutable | HECHO | inversa con órdenes reales, primera divergencia vela a vela, pruebas de misma vela, huecos, cambio de hora y de vencimiento |
| 3. Estrategias y herramientas | HECHO | VWAP, initial balance, ORB, ruptura y falsa ruptura del máximo/mínimo previo, walk-forward, registro de experimentos, simulador de fondeo, estudio de sesgo diario |
| 4. Ciclo de investigación | HECHO | patrón de fallo → hipótesis → un cambio → ganadoras eliminadas / pérdidas evitadas → validación → conservar/descartar; todo registrado; periodo final bloqueado |
| 5. Reconstrucción | HECHO | `crear_tradinglab.py` reconstruye el proyecto en una carpeta vacía (con espacios en la ruta) y la demo y las pruebas pasan en esa copia; ZIP comprobado |

## Datos

**Pedido: muestra pública** `https://historicalfuturesdata.com/samples/MNQ/1m/cme.mnq.bars.1m.2026-11.parquet`
→ **BLOQUEO**: la red del entorno de construcción rechazó ese dominio (HTTP 403 del proxy). El descargador queda en
`tradinglab/descargador.py` (`python -m tradinglab descargar`). No hizo falta recurrir sólo a sintéticos: el usuario adjuntó
ese mismo archivo en el chat y es el que se usa (`datos/muestra/`).

Inspección de `cme.mnq.bars.1m.2026-11.parquet`:

| Campo | Valor |
|---|---|
| Instrumento | MNQ (por el nombre del archivo; el contenido no lo indica) |
| Columnas | ts (timestamp[ns, UTC]), open, high, low, close (double), volume, trade_count (uint32) |
| Contratos | **ninguna columna de contrato**: serie continua; se trata como `CONTINUO` |
| Primera vela | 2026-11-01 23:00 UTC = 18:00 NY (domingo, apertura Globex) |
| Última vela | 2026-11-27 18:14 UTC = 13:14 NY (viernes posterior a Acción de Gracias, sesión corta) |
| Zona horaria | UTC explícita en el archivo; todo noviembre está en horario de invierno de NY (UTC-5) |
| Filas / sesiones | 27 135 velas / 20 sesiones |
| Duplicados | 0 exactos; 0 minutos con varios vencimientos |
| Huecos > 90 min | 4 (fines de semana / festivo) |
| OHLC incoherentes / fuera de tick | 0 / 0 |

`cme.mnq.bars.1D.2026.parquet`: 236 velas diarias (02-01-2026 → 27-11-2026). La vela diaria sigue la sesión del exchange
(22:00 UTC en verano, 23:00 UTC en invierno) y coincide **exactamente** con la agregación de las velas de 1 minuto en las
20 sesiones comunes. Hay huecos de ±300 puntos entre sesiones; algunos caen en semanas de vencimiento y podrían ser empalmes
de la serie continua (no se puede saber sin la columna de contrato).

**Regla de contrato** (cuando el archivo sí trae `symbol`): cada sesión usa el contrato con más volumen en la sesión anterior;
la primera, el vencimiento más próximo. Nunca se suman volúmenes ni se mezclan precios; los niveles del día anterior salen del
mismo contrato. Probado con datos sintéticos MNQH5/MNQM5 solapados.

**Importador masivo** listo para mayo 2019 → hoy: CSV o Parquet, por año o vencimiento, reanudable (estado atómico tras cada
archivo), detección de solapes con comparación de cierres, `cobertura.csv` con la cobertura real de cada archivo y los periodos
pendientes hasta la última vela que aparece en el contenido. Probado con archivos CSV de distinto formato (`,`/`;`, nombres de
columna distintos) y una interrupción simulada.

## Resultados con la muestra real (sólo prueba funcional)

Periodos congelados: desarrollo 02-11 → 17-11 (12 sesiones), validación 18-11 → 23-11 (4), **final bloqueado 24-11 → 27-11 (4)**.

| Estrategia | Ops investigación | PnL neto USD | Walk-forward fuera de muestra | Periodo final (1 acceso) |
|---|---|---|---|---|
| pivotes (original) | 1 | −101.74 | 0 ops | −89.74 (1 op) |
| orb | 12 | +284.12 | −204.68 (7 ops) | −456.98 (2 ops, versión filtrada) |
| ib_ruptura | 8 | −566.92 | +1 856.28 (3 ops) | +696.78 (3 ops) |
| vwap_retroceso | 9 | −521.16 | −79.22 (3 ops) | 0 ops |
| ruptura_previo | 4 | +1 508.04 | +1 001.52 (2 ops) | 0 ops |
| falsa_ruptura | 5 | +324.80 | −375.72 (3 ops) | −214.98 (2 ops) |

* Espejo contable: **0 fallos** en todas las operaciones (y detectó y obligó a corregir un fallo real del motor durante la
  construcción: un llenado a mercado con deslizamiento quedaba fuera del rango de la vela).
* Inversa ejecutable: diverge del espejo en **todas** las operaciones, de forma sistemática, por el deslizamiento que pagan
  ambos lados y el cambio de tipo de orden (stop ↔ limitada). Ejemplo `ib_ruptura`: espejo +547.08, ejecutable +534.58 USD.
* Ciclo de investigación: 2 cambios conservados, 4 descartados, 5 paradas por falta de operaciones. El filtro conservado para
  `orb` perdió en el periodo final.
* Sesgo diario 2026 (236 días): ninguna regla de dirección conocida a la apertura se distingue del azar
  (mejor: «continuar el día anterior», 54,5 % de acierto, z = 1,37).
* **Calibración**: en datos sintéticos (ruido sin ventaja) el ciclo conservó 5 de 23 cambios probados. Con pocas sesiones la
  validación deja pasar casualidades: ningún resultado de este mes debe usarse para operar.

**Conclusión honesta:** con 20 sesiones no hay una estrategia «muy precisa» demostrable; ningún ranking es fiable (< 30
operaciones por estrategia). El laboratorio está listo para responder a esa pregunta en cuanto se importe el histórico
2019-2026: el criterio para aceptar una estrategia es que mejore en desarrollo, en validación, en walk-forward con parámetros
estables y, una única vez, en el periodo final.

## Pruebas automáticas (32, todas OK en el entorno de construcción)

Sin anticipación (pivotes truncados, vela de 5 min incompleta, todas las estrategias cortando el día en muchos puntos) · stop y
objetivo en la misma vela (pesimista/optimista) · objetivo seguro y stop ambiguo en la vela de entrada · hueco a través del stop ·
hueco en la entrada · limitada que exige atravesar · cierre por hora · límite diario y una dirección · espejo cuadra / detecta
manipulación / detecta precio fuera de vela · inversa sin costes = espejo · inversa con costes diverge y lo explica · cambio de
hora noviembre y marzo · sesión desde las 18:00 · selección de contrato sólo con la sesión anterior · niveles previos del mismo
contrato en el cambio de vencimiento · importador reanudable con solapes y cobertura · bloqueo del periodo final (confirmación,
accesos, congelado con más datos) · registro conserva descartados · ciclo no mira el final · walk-forward fuera de muestra sólo en
ventanas de prueba · fondeo: pérdida diaria, aprobación, consistencia, drawdown dinámico.

## Ejecutado aquí vs pendiente de verificar

| Ejecutado en el entorno de construcción (Linux) | Pendiente de verificar |
|---|---|
| Demo con datos reales y con sintéticos, investigación, evaluación final única, 32 pruebas | **Windows**: `INICIAR_WINDOWS.bat` (no se puede ejecutar un .bat en Linux; se revisó la sintaxis, los finales de línea CRLF, las comillas para rutas con espacios y el flujo de errores) |
| Reconstrucción desde `crear_tradinglab.py` en carpeta vacía con espacios + demo + pruebas | Instalación de dependencias con pip en Windows (requiere internet la primera vez) |
| ZIP íntegro (`testzip`), contenido listado | Lectura de los CSV en Excel español (`;` y coma decimal) |
| Informe HTML sin errores de consola en Chromium | Visualización en Edge/Chrome de Windows |
| — | **NinjaTrader / MT5**: no se ha generado código para esas plataformas; las reglas de llenado (limitada que exige atravesar, pesimista en misma vela) deben replicarse allí para comparar |
| — | Comparación con datos de tick para resolver las operaciones ambiguas |

## Bloqueos registrados

1. `historicalfuturesdata.com` no permitido por la red del entorno de construcción → se usó el archivo adjuntado por el usuario.
2. Sin datos 2019-2026 en el entorno → importador preparado y probado; los resultados de rentabilidad quedan pendientes de esos datos.
3. Sin columna de contrato en la muestra → no se puede verificar el empalme de la serie continua.

## Cómo continuar

1. Copiar los CSV/Parquet históricos a `datos\entrada` y ejecutar la opción 3 (importar). Revisar `salidas\cobertura.csv`.
2. Opción 1 (demo): con el almacén lleno, el recorrido usa automáticamente esos datos y crea un nuevo periodo final bloqueado.
3. Opción 4 (investigar) cuantas veces se quiera; `evaluar-final --confirmo` una sola vez al final.
4. Nuevas ideas: añadir una clase en `tradinglab/estrategias.py` y su rejilla en `tradinglab/walkforward.py`.
5. Regenerar entrega: `python herramientas\construir_entrega.py`.
