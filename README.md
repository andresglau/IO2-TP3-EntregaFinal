# TP3 — Simulador (RedBaires, IO2)

Paquete autocontenido con el simulador de eventos discretos, el código de
experimentación (Parameter Variation), el análisis estadístico, la
validación contra datos reales y los resultados ya generados — entrega
final del TP3. El informe completo (procedimiento, modelo conceptual,
análisis y recomendación) se entrega por afuera de este paquete, como
documento aparte.

## Estructura

```
TP3_Simulador/
├── README.md
├── codigo/
│   ├── motor.py                       # motor de eventos discretos (núcleo)
│   ├── parametros.py                  # carga de datos, calibración, escenarios
│   ├── costos.py                      # cálculo de la VR COSTO
│   ├── experimento_pv.py              # Parameter Variation: 81 combinaciones,
│   │                                     precisión objetivo, warm-up (MSER-5)
│   ├── analisis_estadistico.py        # regresión WLS + frontera de Pareto
│   ├── graficos_pv.py                 # figuras de Parameter Variation
│   ├── generar_diagrama_relacion.py   # diagramas de relación entre variables
│   │                                     (sin VR ni VD), matplotlib puro
│   └── validacion_contra_datos_reales.py  # tamaño/duración de cascada,
│                                             simulado vs. real (test KS)
├── Datos/                              # parámetros, dataset limpio y coeficientes GLM
└── resultados/                         # CSV/TXT/PNG generados por el código (reproducibles)
```

Paquete autocontenido: todo lo que el código necesita está en `Datos/` (no
depende de ninguna otra carpeta).

## Cómo correr

Desde `codigo/`, con Python 3 + numpy/pandas/scipy/statsmodels/matplotlib
instalados:

```bash
python3 parametros.py                      # chequeo de carga/calibración (opcional)
python3 motor.py                           # 1 réplica suelta de prueba (opcional)
python3 costos.py                          # chequeo de costeo (opcional)
python3 experimento_pv.py                  # Parameter Variation completo (81 combinaciones)
python3 analisis_estadistico.py            # regresión WLS + frontera de Pareto
python3 graficos_pv.py                     # figuras de Parameter Variation
python3 validacion_contra_datos_reales.py  # tamaño/duración simulado vs. real
python3 generar_diagrama_relacion.py       # diagramas de relación entre variables
```

`experimento_pv.py` acepta `--smoke` (3 combinaciones, M chico) para
verificar que el pipeline corre antes de lanzar la grilla completa — la
corrida real tarda del orden de media hora.

`analisis_estadistico.py` y `graficos_pv.py` dependen de que
`resultados/parameter_variation.csv` ya exista.

## Qué hace cada etapa, en una línea

- **Motor** (`motor.py`/`parametros.py`/`costos.py`): simula la propagación
  de una cascada de rumor como eventos discretos — generación/clasificación
  y fin de atención de moderación — con las tres palancas de decisión (VD1
  capacidad de moderación, VD2 fricción, VD3 degradación) aplicadas sobre la
  dinámica, calibrado contra ~66.000 eventos reales (GLM Binomial Negativa
  para `multiplicador_base`, GLM logístico para `FLAG`).
- **Experimentación** (`experimento_pv.py`): barrido factorial completo (no
  one-at-a-time) de 4 ejes de decisión × 3 niveles = 81 combinaciones, cada
  una con precisión objetivo relativa+piso (IC 95%, procedimiento secuencial
  de Law) y warm-up (MSER-5) para la ocupación de moderadores.
- **Análisis** (`analisis_estadistico.py`): regresión WLS (efectos
  principales + interacciones) y frontera de Pareto costo-beneficio entre
  las 81 combinaciones — identifica las 11 combinaciones eficientes y
  sostiene la recomendación final.
- **Validación contra datos reales** (`validacion_contra_datos_reales.py`):
  contrasta tamaño y duración de cascada simulados (escenario pesimista, 15
  réplicas) contra las ~5.000 cascadas reales del dataset histórico — el
  simulador no alcanza a reproducir la cola más extrema real, documentado
  como limitación conocida del alcance del modelo.

## Diagramas

El diagrama de relación entre variables (sin ninguna VR ni VD, solo
variables aleatorias/parámetros/derivadas del Modelo de Datos) se genera con
`generar_diagrama_relacion.py` → `resultados/diagrama_relacion_1_generacion.png`
y `diagrama_relacion_2_moderacion.png`.

El diagrama IDEF0 del proceso (`resultados/diagrama_idef0.png`) se armó y
editó directamente en draw.io (no hay script que lo regenere en este
paquete) — un único nivel, proceso A0 descompuesto en 4 subprocesos (A1
Propagar, A2 Clasificar, A3 Moderación, A4 Fricción y degradación).
