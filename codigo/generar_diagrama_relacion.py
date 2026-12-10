"""Genera el diagrama de relacion/influencia entre variables para 2.2.1 del
Informe Final - a diferencia del de Parte A, este NO incluye ninguna
Variable de Referencia (ALCANCE_NOC, COSTO) y casi ninguna Variable de
Decision, por indicacion de catedra (la nota manuscrita del usuario: "NO VR!
NO VD! casi nunca") y por lo que senalo la correccion de Parte A ("Metieron
las VR en los diagramas de relacion: anula el punto por completo").

Mismo estilo que notebooks/diagrama_relaciones_TP3.ipynb de Parte A (matplotlib
puro, FancyBboxPatch + FancyArrowPatch, color por tipo de variable) pero en un
unico diagrama consolidado (no 2 separados) ya que sin VR/VD el grafo es mas
chico y entra legible en una sola figura.

No requiere renderizador externo (matplotlib backend Agg guarda el PNG
directo) - a diferencia de los .drawio, este si se puede revisar leyendo el
PNG resultante con la herramienta de lectura de imagenes.

Uso: python3 generar_diagrama_relacion.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

CARPETA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # tp3/final/
SALIDA_1 = os.path.join(CARPETA, "resultados", "diagrama_relacion_1_generacion.png")
SALIDA_2 = os.path.join(CARPETA, "resultados", "diagrama_relacion_2_moderacion.png")

COLOR_TIPO = {
    "VA": "#CFE2F3",         # celeste - variable aleatoria
    "Derivada": "#FCE5CD",   # naranja claro - se calcula de otras
    "Parametro": "#D9D2E9",  # lila - dado o definido, fijo
    "Estado": "#D9EAD3",     # verde claro - variable de estado
}

# Tipos PROHIBIDOS en este diagrama por indicacion explicita de catedra.
TIPOS_PROHIBIDOS = {"VR", "VD"}


class Grafo:
    def __init__(self):
        self.nodos = {}  # nombre -> (x, y, tipo, w, h)
        self.edges = []  # (origen, destino, waypoints_opcional)

    def nodo(self, nombre, x, y, tipo, w=1.7, h=0.55):
        assert tipo not in TIPOS_PROHIBIDOS, f"tipo prohibido en este diagrama: {nombre} ({tipo})"
        assert tipo in COLOR_TIPO, f"tipo desconocido: {tipo}"
        self.nodos[nombre] = (x, y, tipo, w, h)

    def edge(self, origen, destino):
        assert origen in self.nodos, f"edge con origen inexistente: {origen}"
        assert destino in self.nodos, f"edge con destino inexistente: {destino}"
        self.edges.append((origen, destino))

    def verificar_sin_solapamiento(self):
        items = list(self.nodos.items())
        for i, (n1, (x1, y1, _, w1, h1)) in enumerate(items):
            for n2, (x2, y2, _, w2, h2) in items[i + 1:]:
                solapa_x = x1 < x2 + w2 and x2 < x1 + w1
                solapa_y = y1 < y2 + h2 and y2 < y1 + h1
                assert not (solapa_x and solapa_y), f"se superponen {n1} y {n2}"

    def dibujar(self, titulo, salida, ancho=13, alto=8):
        self.verificar_sin_solapamiento()
        fig, ax = plt.subplots(figsize=(ancho, alto))
        cajas = {}
        for nombre, (x, y, tipo, w, h) in self.nodos.items():
            caja = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                                   facecolor=COLOR_TIPO[tipo], edgecolor="#555555", linewidth=1.0)
            ax.add_patch(caja)
            ax.text(x + w / 2, y + h / 2, nombre, ha="center", va="center", fontsize=9)
            cajas[nombre] = (x, y, w, h)

        for origen, destino in self.edges:
            x1, y1, w1, h1 = cajas[origen]
            x2, y2, w2, h2 = cajas[destino]
            # conectar desde el borde mas cercano (derecha/izquierda) en vez
            # del centro, para que la flecha no cruce el texto de la caja
            if x2 >= x1:
                p1 = (x1 + w1, y1 + h1 / 2)
                p2 = (x2, y2 + h2 / 2)
            else:
                p1 = (x1, y1 + h1 / 2)
                p2 = (x2 + w2, y2 + h2 / 2)
            flecha = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11,
                                      color="#777777", linewidth=0.9,
                                      shrinkA=2, shrinkB=2,
                                      connectionstyle="arc3,rad=0.12")
            ax.add_patch(flecha)

        from matplotlib.patches import Patch
        leyenda = [Patch(facecolor=c, edgecolor="#555555", label=t) for t, c in COLOR_TIPO.items()]
        ax.legend(handles=leyenda, loc="lower center", ncol=4, frameon=False,
                  bbox_to_anchor=(0.5, -0.07))

        xs = [x for x, y, t, w, h in self.nodos.values()]
        ys = [y for x, y, t, w, h in self.nodos.values()]
        ws = [w for x, y, t, w, h in self.nodos.values()]
        hs = [h for x, y, t, w, h in self.nodos.values()]
        ax.set_xlim(min(xs) - 0.4, max(x + w for x, w in zip(xs, ws)) + 0.4)
        ax.set_ylim(min(ys) - 0.9, max(y + h for y, h in zip(ys, hs)) + 0.6)
        ax.set_title(titulo, fontsize=12, fontweight="bold")
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(salida, dpi=150)
        plt.close(fig)


def diagrama_1():
    g = Grafo()
    # Columna 0 — atributos de entrada
    g.nodo("superficie", 0, 4.8, "VA")
    g.nodo("formato", 0, 3.5, "VA")
    g.nodo("rol_actor", 0, 2.2, "VA")
    g.nodo("nivel_audiencia", 0, 0.9, "VA")
    g.nodo("vida_útil_cascada\n(Lognormal)", 0, -0.4, "VA")

    # Columna 1 — derivada inmediata + parámetro de soporte
    g.nodo("antigüedad_contenido\n(t desde semilla / vida útil)", 2.5, 1.6, "Derivada", w=2.1)
    g.nodo("coeficientes GLM NegBin\n(β, r) — parámetro", 2.5, -0.4, "Parametro", w=2.1)

    # Columna 2 — multiplicador
    g.nodo("multiplicador_base\n(GLM Binomial Neg.)", 5.3, 2.2, "Derivada", w=2.1)

    # Columna 3 — salidas
    g.nodo("HIJOS\n(Binomial Negativa)", 8.1, 3.2, "VA")
    g.nodo("impressions\n(derivada)", 8.1, 0.6, "Derivada")

    for v in ("superficie", "formato", "rol_actor", "nivel_audiencia"):
        g.edge(v, "multiplicador_base\n(GLM Binomial Neg.)")
    g.edge("vida_útil_cascada\n(Lognormal)", "antigüedad_contenido\n(t desde semilla / vida útil)")
    g.edge("antigüedad_contenido\n(t desde semilla / vida útil)", "multiplicador_base\n(GLM Binomial Neg.)")
    g.edge("coeficientes GLM NegBin\n(β, r) — parámetro", "multiplicador_base\n(GLM Binomial Neg.)")
    g.edge("multiplicador_base\n(GLM Binomial Neg.)", "HIJOS\n(Binomial Negativa)")
    g.edge("nivel_audiencia", "impressions\n(derivada)")
    g.edge("superficie", "impressions\n(derivada)")
    g.edge("antigüedad_contenido\n(t desde semilla / vida útil)", "impressions\n(derivada)")

    g.dibujar("Relación entre variables 1 — Generación y multiplicador de reenvíos (sin VR/VD)",
              SALIDA_1, ancho=12, alto=6.5)


def diagrama_2():
    g = Grafo()
    # Columna 0 — atributos de entrada
    g.nodo("TEMA\n(categórica, DISARM)", 0, 4.8, "VA")
    g.nodo("TOX\n(Beta)", 0, 3.5, "VA")
    g.nodo("antigüedad_cuenta", 0, 2.2, "VA")
    g.nodo("verificado", 0, 0.9, "VA")

    # Columna 1 — parámetros y derivada de indulgencia
    g.nodo("coeficientes GLM\nlogístico — parámetro", 2.6, 3.9, "Parametro", w=2.1)
    g.nodo("umbral_cliente\n_histórico — parámetro", 2.6, 1.8, "Parametro", w=2.1)
    g.nodo("cliente_histórico\n(antigüedad > umbral)", 2.6, 0.5, "Derivada", w=2.1)

    # Columna 2 — clasificación
    g.nodo("FLAG\n(GLM logístico)", 5.5, 3.9, "VA")

    # Columna 3 — cola
    g.nodo("cola de moderación\n(no-FIFO)", 8.0, 2.4, "Estado")

    # Columna 4 — resolución
    g.nodo("tiempo_revisión\n(Lognormal)", 10.5, 3.6, "VA")
    g.nodo("tasa_acierto_moderador\n(supuesto libre)", 10.5, 0.8, "Parametro", w=2.1)
    g.nodo("EXITO\n(logística)", 13.2, 2.2, "VA")

    g.edge("antigüedad_cuenta", "cliente_histórico\n(antigüedad > umbral)")
    g.edge("umbral_cliente\n_histórico — parámetro", "cliente_histórico\n(antigüedad > umbral)")
    g.edge("TOX\n(Beta)", "FLAG\n(GLM logístico)")
    g.edge("TEMA\n(categórica, DISARM)", "FLAG\n(GLM logístico)")
    g.edge("coeficientes GLM\nlogístico — parámetro", "FLAG\n(GLM logístico)")
    g.edge("FLAG\n(GLM logístico)", "cola de moderación\n(no-FIFO)")
    g.edge("TEMA\n(categórica, DISARM)", "cola de moderación\n(no-FIFO)")
    g.edge("verificado", "cola de moderación\n(no-FIFO)")
    g.edge("cliente_histórico\n(antigüedad > umbral)", "cola de moderación\n(no-FIFO)")
    g.edge("cola de moderación\n(no-FIFO)", "tiempo_revisión\n(Lognormal)")
    g.edge("TOX\n(Beta)", "EXITO\n(logística)")
    g.edge("TEMA\n(categórica, DISARM)", "EXITO\n(logística)")
    g.edge("verificado", "EXITO\n(logística)")
    g.edge("cliente_histórico\n(antigüedad > umbral)", "EXITO\n(logística)")
    g.edge("tasa_acierto_moderador\n(supuesto libre)", "EXITO\n(logística)")

    g.dibujar("Relación entre variables 2 — Clasificación, moderación y resolución (sin VR/VD)",
              SALIDA_2, ancho=14, alto=6.5)


def main():
    diagrama_1()
    diagrama_2()
    print(f"Guardado en {SALIDA_1}")
    print(f"Guardado en {SALIDA_2}")


if __name__ == "__main__":
    main()
