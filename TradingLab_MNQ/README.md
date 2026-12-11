# TradingLab MNQ

Laboratorio de investigación de estrategias intradía para el **Micro E-mini Nasdaq-100 (MNQ)** con velas de 1 minuto.
Busca estrategias de **1 o como mucho 2 operaciones al día en una sola dirección**, las ejecuta todas con el
**mismo motor** y los mismos costes, comprueba cada operación con un **espejo contable** independiente y estudia
sus fallos con un ciclo de investigación que no toca el periodo final reservado.

> Esto es software de investigación. Un backtest no garantiza resultados futuros y nada de lo que produce es
> asesoramiento financiero.

## Empezar en Windows (sin saber programar)

1. Descomprime `TradingLab_MNQ.zip` donde quieras (la ruta puede tener espacios).
2. Si no tienes Python: instálalo desde <https://www.python.org/downloads/> y marca **"Add python.exe to PATH"**.
3. Doble clic en **`INICIAR_WINDOWS.bat`**. La primera vez crea un entorno `.venv` e instala las dependencias
   (pandas, numpy, pyarrow, tzdata). Después muestra un menú:

| Opción | Qué hace |
|---|---|
| 1 | Demo completa con la muestra real incluida (noviembre de 2026) |
| 2 | Demo con datos **sintéticos** (los informes salen marcados como DEMOSTRACIÓN) |
| 3 | Importa tus archivos de `datos\entrada` y genera `salidas\cobertura.csv` |
| 4 | Ciclo de investigación (hipótesis → un cambio → validación), sin tocar el periodo final |
| 5 | Pruebas automáticas |

Al terminar muestra dónde están **`salidas\informe.html`** y **`salidas\operaciones.csv`** y abre el informe.
Si algo falla, el mensaje aparece en pantalla y el detalle técnico queda en `salidas\ultimo_error.log`.

También puedes lanzar sin menú: `INICIAR_WINDOWS.bat demo`.

Si sólo tienes `crear_tradinglab.py`: `python crear_tradinglab.py` crea la carpeta `TradingLab_MNQ` con todo el código.
Copia después los `.parquet` de muestra a `TradingLab_MNQ\datos\muestra\` (si no, la demo usa datos sintéticos).

## Línea de órdenes

```
python -m tradinglab demo [--fuente RUTA|sintetico|almacen]
python -m tradinglab inspeccionar archivo.parquet
python -m tradinglab importar datos\entrada [--zona America/Chicago]
python -m tradinglab investigar [--estrategia ruptura_previo]
python -m tradinglab evaluar-final --confirmo [--estrategia ...]
python -m tradinglab pruebas
python herramientas\construir_entrega.py      (regenera el ZIP y crear_tradinglab.py)
```

## Cómo funciona

**Datos.** Formato interno: `ts` (UTC, inicio de vela) · `symbol` · OHLC · volumen. La hora se convierte a Nueva York con
la base de datos de zonas (horario de verano incluido). El día de sesión empieza a las 18:00 NY. RTH = 09:30-16:00 NY.

**Contratos.** Si hay varios vencimientos en el mismo minuto se conserva su identidad. Cada sesión usa el contrato con
**más volumen en la sesión anterior** (dato conocido antes de abrir). Nunca se suman volúmenes ni se mezclan precios.
Los niveles del día anterior salen del mismo contrato. La muestra de noviembre no trae columna de contrato: se trata como
una serie única `CONTINUO` y el informe lo avisa.

**Sin anticipación.** Una orden activa en la vela *k* sólo usa velas hasta *k-1*. Los pivotes se confirman `der` velas
después; una vela de 5 minutos sólo cuenta cuando terminó. Una prueba automática corta cada día en muchos puntos y
comprueba que ninguna estrategia cambia sus señales pasadas.

**Motor (igual para todas).** Órdenes stop, limitada y a mercado. Comisión 0,62 USD/lado, 1 tick de deslizamiento en
stops y mercado, la limitada sólo se llena si el precio la **atraviesa**. Si stop y objetivo caben en la misma vela de
1 minuto el orden real es desconocido: se aplica la regla **pesimista** y la operación queda marcada como *ambigua*.
Huecos: se sale a la apertura. Máximo 2 operaciones/día, la segunda en la misma dirección, cierre forzoso 15:50 NY.

**Espejo contable.** Recalcula cada operación sólo con el libro de ejecuciones (precio en tick, dentro de la vela,
comisiones, posición final cero, resultado). Cualquier diferencia sale como FALLO.

**Inversa ejecutable.** Misma señal, lado contrario y órdenes reales (compra stop → venta limitada; el objetivo original es
su stop). Se compara con el espejo teórico (−bruto − comisiones) y se señala la **primera operación que diverge** y su causa.

**Estrategias** (`tradinglab/estrategias.py`): `pivotes` (original), `orb`, `ib_ruptura`, `vwap_retroceso`,
`ruptura_previo`, `falsa_ruptura`. Añadir una nueva = una clase con `_generar(dia, ctx)` que devuelve `Senal`.

**Investigación.** Periodos: desarrollo → validación → **final bloqueado**. El ciclo detecta en desarrollo dónde se
concentran las pérdidas, formula una hipótesis, prueba un único filtro, mide ganadoras eliminadas y pérdidas evitadas, lo
valida en otro periodo y lo conserva o descarta. Todo (también los intentos fallidos) queda en `experimentos/registro.jsonl`.
El periodo final sólo se evalúa con `evaluar-final --confirmo` y cada acceso queda registrado.

**Aviso de calibración.** En los datos sintéticos (ruido sin ninguna ventaja) el ciclo conservó 5 de 23 cambios: con pocas
sesiones la validación deja pasar casualidades. Por eso ninguna conclusión de rentabilidad vale sin el histórico largo,
walk-forward estable y la evaluación única del periodo final.

**Fondeo.** Simulador genérico de cuenta de evaluación (objetivo, pérdida diaria máxima, drawdown final dinámico) por
remuestreo de días.

## Archivos de salida (`salidas/`)

`informe.html` · `operaciones.csv` · `verificacion_espejo.csv` · `inversa_vs_espejo.csv` · `decisiones_contrato.csv` ·
`inspeccion_datos.json` · `walkforward.csv` · `fondeo.csv` · `investigacion/` · `cobertura.csv` (tras importar).
Los CSV usan `;` y coma decimal para abrirse bien en Excel en español.

## Estructura

```
INICIAR_WINDOWS.bat   README.md   ESTADO.md   requirements.txt
tradinglab/  config  datos  importador  indicadores  motor  estrategias  espejo  metricas
             informe  pipeline  avanzado  investigacion  experimentos  fondeo  sesgo  descargador
tests/       pruebas automáticas (unittest, sin dependencias extra)
datos/muestra  datos/entrada  datos/almacen   salidas/   experimentos/   herramientas/
```
