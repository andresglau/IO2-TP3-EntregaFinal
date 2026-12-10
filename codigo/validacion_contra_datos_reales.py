"""Valida el simulador (motor.py de Parte B, SIN modificarlo) contra los
datos reales - cierra parcialmente el pendiente senalado en la correccion de
Parte B ("Faltó contrastar las salidas del simulador contra los datos reales
con tests de hipótesis (tamaño/duración de cascadas)...").

Se descarto a proposito, por decision del usuario, la segunda mitad de ese
pendiente (contrastar la cola de moderacion contra un modelo analitico tipo
M/G/c) - quedo fuera del informe por no ser clara/util para el lector.

Tamano y duracion de cascada: simulado (escenario pesimista, 12 moderadores -
el de MENOS saturacion, elegido a proposito porque "statu quo"/conservador
representa la dotacion dedicada a UN incidente puntual, no la operacion
normal de moderacion que genero el dataset historico, ver parte b/CLAUDE.md
seccion "conservador no reproduce la latencia real") vs. real
(muestra_cascadas_REDBAIRES_limpio.csv, agrupado por cascade_id). Test de
Kolmogorov-Smirnov de 2 muestras en ambas metricas. Con miles de
observaciones un KS formal casi siempre rechaza aunque el ajuste sea
visualmente razonable (mismo patron ya documentado en 3.3 del informe de
Parte A para el ajuste de distribuciones) - por eso se reporta tambien la
comparacion de cuantiles (mediana, p90, max), que es la que importa para
juzgar si la discrepancia es grande en la practica.

No modifica motor.py - solo lo importa y llama sus funciones (misma
convencion que experimento_pv.py/stress_test.py, que ya usan
`armar_params_custom`/`correr_replica` sin tocar el motor).

Uso: python3 validacion_contra_datos_reales.py
"""

import heapq
import os

import numpy as np
import pandas as pd
from scipy import stats

AQUI = os.path.dirname(os.path.abspath(__file__))
import motor  # noqa: E402 (motor.py/parametros.py viven en esta misma carpeta, paquete autocontenido)
import parametros as par  # noqa: E402

DATOS_REALES = os.path.normpath(os.path.join(
    AQUI, "..", "Datos", "muestra_cascadas_REDBAIRES_limpio.csv"))
RESULTADOS = os.path.normpath(os.path.join(AQUI, "..", "resultados"))
SALIDA_TXT = os.path.join(RESULTADOS, "validacion_contra_datos_reales.txt")
SALIDA_PNG = os.path.join(RESULTADOS, "validacion_tamano_duracion.png")


# ---------------------------------------------------------------------------
# Tamaño y duración de cascada — real vs. simulado
# ---------------------------------------------------------------------------

def cargar_cascadas_reales():
    df = pd.read_csv(DATOS_REALES, parse_dates=["forward_datetime"])
    antes = df["cascade_id"].nunique()
    df = df[df["forward_datetime"].dt.year != 2099]  # centinela, ver parte a/CLAUDE.md 5bis
    despues = df["cascade_id"].nunique()
    g = df.groupby("cascade_id")["forward_datetime"]
    duracion_min = ((g.max() - g.min()).dt.total_seconds() / 60.0).values
    tamanio = df.groupby("cascade_id").size().values
    return tamanio, duracion_min, antes, despues


def _correr_con_tamanos(escenario, D, seed):
    """Variante instrumentada de motor.correr_replica que además devuelve
    tamaño y duración por cascada — no toca motor.py, reusa sus piezas."""
    rng = np.random.default_rng(seed)
    params = par.armar_params_escenario(escenario)
    estado = motor._EstadoReplica(params, params.moderadores_por_turno)
    n = motor._generar_cascadas_semilla(rng, estado, D)
    kmax = max(n, 1) * par.KMAX_POR_SEMILLA
    while estado.fel and estado.k < kmax:
        t_evento, _, tipo, node_id = heapq.heappop(estado.fel)
        estado.k += 1
        estado.t_actual = t_evento
        nodo = estado.nodos[node_id]
        if tipo == "GENERADOR":
            motor._generador(nodo, estado, rng)
        else:
            motor._finalizador(nodo, estado, rng)
    conteos = {}
    for nodo in estado.nodos.values():
        cid = id(nodo.cascada)
        conteos[cid] = conteos.get(cid, 0) + 1
    tamanios = [conteos.get(id(c), 0) for c in estado.cascadas]
    duraciones = [c.t_ultimo_evento - c.t_inicio for c in estado.cascadas]
    return tamanios, duraciones


def comparar_tamano_duracion(escenario="pesimista", D=30, M=15):
    tam_reales, dur_reales, n_antes, n_despues = cargar_cascadas_reales()
    tam_sim, dur_sim = [], []
    for m in range(M):
        t, d = _correr_con_tamanos(escenario, D, seed=9_000_000 + m)
        tam_sim += t
        dur_sim += d
    tam_sim = np.array(tam_sim)
    dur_sim = np.array(dur_sim)

    ks_tam = stats.ks_2samp(tam_reales, tam_sim)
    ks_dur = stats.ks_2samp(dur_reales, dur_sim)

    def cuantiles(x):
        return dict(mediana=float(np.median(x)), p90=float(np.percentile(x, 90)),
                    maximo=float(np.max(x)), n=len(x))

    return dict(
        escenario=escenario, M=M, n_cascadas_reales_excluidas_centinela=n_antes - n_despues,
        tam_reales=cuantiles(tam_reales), tam_sim=cuantiles(tam_sim),
        dur_reales=cuantiles(dur_reales), dur_sim=cuantiles(dur_sim),
        ks_tam_estadistico=float(ks_tam.statistic), ks_tam_pvalor=float(ks_tam.pvalue),
        ks_dur_estadistico=float(ks_dur.statistic), ks_dur_pvalor=float(ks_dur.pvalue),
        tam_reales_raw=tam_reales, tam_sim_raw=tam_sim,
        dur_reales_raw=dur_reales, dur_sim_raw=dur_sim,
    )


# ---------------------------------------------------------------------------
# Reporte
# ---------------------------------------------------------------------------

def main():
    res1 = comparar_tamano_duracion()

    lineas = []
    lineas.append("VALIDACIÓN — Tamaño y duración de cascada: simulado vs. real")
    lineas.append(f"Escenario simulado: {res1['escenario']} (M={res1['M']} réplicas)")
    lineas.append(f"Cascadas reales excluidas por centinela 2099-01-01: "
                   f"{res1['n_cascadas_reales_excluidas_centinela']}")
    lineas.append("")
    lineas.append(f"Tamaño (nodos/cascada) — real: mediana={res1['tam_reales']['mediana']:.0f}, "
                   f"p90={res1['tam_reales']['p90']:.0f}, máx={res1['tam_reales']['maximo']:.0f} "
                   f"(n={res1['tam_reales']['n']})")
    lineas.append(f"Tamaño (nodos/cascada) — simulado: mediana={res1['tam_sim']['mediana']:.0f}, "
                   f"p90={res1['tam_sim']['p90']:.0f}, máx={res1['tam_sim']['maximo']:.0f} "
                   f"(n={res1['tam_sim']['n']})")
    lineas.append(f"KS tamaño: estadístico={res1['ks_tam_estadistico']:.4f}, "
                   f"p-valor={res1['ks_tam_pvalor']:.2e}")
    lineas.append("")
    lineas.append(f"Duración (min) — real: mediana={res1['dur_reales']['mediana']:.1f}, "
                   f"p90={res1['dur_reales']['p90']:.1f}, máx={res1['dur_reales']['maximo']:.1f}")
    lineas.append(f"Duración (min) — simulado: mediana={res1['dur_sim']['mediana']:.1f}, "
                   f"p90={res1['dur_sim']['p90']:.1f}, máx={res1['dur_sim']['maximo']:.1f}")
    lineas.append(f"KS duración: estadístico={res1['ks_dur_estadistico']:.4f}, "
                   f"p-valor={res1['ks_dur_pvalor']:.2e}")

    with open(SALIDA_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def ccdf(x):
        x = np.sort(x)
        n = len(x)
        return x, 1.0 - np.arange(n) / n

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for ax, (reales, sim, titulo, xlabel) in zip(axes, [
        (res1["tam_reales_raw"], res1["tam_sim_raw"], "Tamaño de cascada", "nodos (log)"),
        (res1["dur_reales_raw"], res1["dur_sim_raw"], "Duración de cascada", "minutos (log)"),
    ]):
        xr, yr = ccdf(reales)
        xs, ys = ccdf(sim)
        ax.plot(xr, yr, label="Real", linewidth=1.8)
        ax.plot(xs, ys, label="Simulado", linewidth=1.8)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(titulo, fontsize=11)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("P(X > x)")
        ax.legend()
    fig.suptitle(f"Validación contra datos reales — función de supervivencia (escenario {res1['escenario']})",
                 fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(SALIDA_PNG, dpi=150)
    print(f"\nGuardado: {SALIDA_TXT}")
    print(f"Guardado: {SALIDA_PNG}")


if __name__ == "__main__":
    main()
