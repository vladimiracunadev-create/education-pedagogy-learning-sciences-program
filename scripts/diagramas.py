#!/usr/bin/env python3
"""Dibuja los diagramas del programa como SVG, desde los manifiestos.

Solo biblioteca estándar y salida determinista: el CI compara byte a byte lo publicado
con lo que estas funciones producen. Los SVG llevan fondo propio para leerse igual en
tema claro y oscuro, y `<title>`/`<desc>` para lectores de pantalla.

Los mapas de parte se describen en `manifests/parts/` con un subconjunto de la sintaxis
de flujo de Mermaid (`A["texto"] --> B{{"texto"}}`, `A & B --> C`, `subgraph … end`);
aquí se interpreta y se dibuja por capas.
"""

from __future__ import annotations

import html
import re

FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
TINTA = "#12233a"
TENUE = "#55657a"
LINEA = "#8a9bb0"
FONDO = "#ffffff"
BORDE = "#d7e0ea"

# (relleno, trazo) por función del nodo.
ESTILOS = {
    "nodo": ("#eaf2fd", "#2f6fc4"),
    "decision": ("#fff3df", "#c8811a"),
    "evidencia": ("#e7f6ec", "#2e8b57"),
    "concepto": ("#f3eefc", "#6f4bb8"),
    "neutro": ("#f4f6f9", "#8a9bb0"),
}

CUERPO = 13
ALTO_LINEA = 17


def esc(texto: str) -> str:
    return html.escape(texto, quote=True)


def partir(texto: str, ancho: int, cuerpo: int = CUERPO, tope: int = 4) -> list[str]:
    """Corta un rótulo en líneas que caben en `ancho` píxeles."""
    maximo = max(8, int(ancho / (cuerpo * 0.55)))
    lineas: list[str] = []
    for bloque in re.split(r"<br\s*/?>", texto):
        actual = ""
        for palabra in bloque.split():
            if actual and len(actual) + 1 + len(palabra) > maximo:
                lineas.append(actual)
                actual = palabra
            else:
                actual = f"{actual} {palabra}".strip()
        if actual:
            lineas.append(actual)
    if len(lineas) > tope:
        lineas = lineas[:tope]
        lineas[-1] = lineas[-1].rstrip(" ,;:") + "…"
    return lineas


def texto_centrado(x: float, y: float, lineas: list[str], cuerpo: int = CUERPO,
                   color: str = TINTA, primera_en_negrita: bool = True) -> str:
    alto = ALTO_LINEA * len(lineas)
    inicio = y - alto / 2 + cuerpo
    partes = []
    for i, linea in enumerate(lineas):
        peso = ' font-weight="600"' if primera_en_negrita and i == 0 else ""
        partes.append(
            f'<text x="{x:.0f}" y="{inicio + i * ALTO_LINEA:.0f}" text-anchor="middle" '
            f'font-size="{cuerpo}" fill="{color}"{peso}>{esc(linea)}</text>')
    return "".join(partes)


def caja(x: float, y: float, ancho: float, alto: float, lineas: list[str],
         estilo: str = "nodo", hexagono: bool = False) -> str:
    """Rectángulo redondeado (o hexágono de decisión) centrado en (x, y)."""
    relleno, trazo = ESTILOS[estilo]
    izq, sup = x - ancho / 2, y - alto / 2
    if hexagono:
        m = 16
        puntos = (f"{izq + m:.0f},{sup:.0f} {izq + ancho - m:.0f},{sup:.0f} {izq + ancho:.0f},{y:.0f} "
                  f"{izq + ancho - m:.0f},{sup + alto:.0f} {izq + m:.0f},{sup + alto:.0f} {izq:.0f},{y:.0f}")
        forma = f'<polygon points="{puntos}" fill="{relleno}" stroke="{trazo}" stroke-width="1.5"/>'
    else:
        forma = (f'<rect x="{izq:.0f}" y="{sup:.0f}" width="{ancho:.0f}" height="{alto:.0f}" rx="10" '
                 f'fill="{relleno}" stroke="{trazo}" stroke-width="1.5"/>')
    return forma + texto_centrado(x, y, lineas)


def flecha(d: str, discontinua: bool = False) -> str:
    guion = ' stroke-dasharray="5 4"' if discontinua else ""
    return (f'<path d="{d}" fill="none" stroke="{LINEA}" stroke-width="1.6"{guion} '
            'marker-end="url(#punta)"/>')


def documento(ancho: int, alto: int, titulo: str, descripcion: str, cuerpo: list[str]) -> str:
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" '
        f'height="{alto}" role="img" font-family="{FUENTE}">',
        f"<title>{esc(titulo)}</title>",
        f"<desc>{esc(descripcion)}</desc>",
        '<defs><marker id="punta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{LINEA}"/></marker></defs>',
        f'<rect x="0.5" y="0.5" width="{ancho - 1}" height="{alto - 1}" rx="14" fill="{FONDO}" '
        f'stroke="{BORDE}"/>',
        *cuerpo,
        "</svg>",
        "",
    ])


# --------------------------------------------------------------------------- #
# Flujo de razonamiento de una clase
# --------------------------------------------------------------------------- #

def flujo_de_clase(titulo: str, conceptos: list[str], decision: str, entregable: str) -> str:
    ancho = 880
    centro = ancho / 2
    cuerpo: list[str] = []

    cuerpo.append(caja(centro, 52, 340, 56, ["Situación educativa", "nivel · grupo · propósito"], "neutro"))
    xs = [128 + i * 208 for i in range(4)]
    for x, nombre in zip(xs, conceptos):
        cuerpo.append(flecha(f"M{centro:.0f} 80 C {centro:.0f} 112, {x:.0f} 96, {x:.0f} 128"))
        cuerpo.append(caja(x, 158, 188, 60, partir(nombre, 170, tope=3), "concepto"))
        cuerpo.append(flecha(f"M{x:.0f} 188 C {x:.0f} 222, {centro:.0f} 208, {centro:.0f} 238"))
    cuerpo.append(caja(centro, 282, 520, 86,
                       partir(f"Decisión:<br/>{decision}", 470), "decision", hexagono=True))
    cuerpo.append(flecha(f"M{centro:.0f} 325 L {centro:.0f} 354"))
    cuerpo.append(caja(centro, 398, 520, 88,
                       partir(f"Evidencia de aprendizaje<br/>{entregable}", 490), "evidencia"))
    cuerpo.append(flecha(f"M{centro:.0f} 442 L {centro:.0f} 470"))
    cuerpo.append(caja(centro, 504, 300, 66, ["¿Cumple el criterio", "de logro?"], "decision",
                       hexagono=True))
    cuerpo.append(flecha(f"M{centro + 150:.0f} 504 L 704 504"))
    cuerpo.append(caja(784, 504, 154, 56, ["Sí: archivar", "y avanzar"], "evidencia"))
    cuerpo.append(texto_centrado(647, 492, ["sí"], 12, TENUE, False))
    cuerpo.append(flecha(f"M{centro - 150:.0f} 504 L 34 504 L 34 52 L {centro - 170:.0f} 52", True))
    cuerpo.append(texto_centrado(230, 492, ["no: revisar desde el contexto"], 12, TENUE, False))

    descripcion = (f"Desde la situación educativa se consideran {', '.join(conceptos)}; se decide: "
                   f"{decision}; se produce la evidencia: {entregable}; si no cumple el criterio "
                   "de logro, se vuelve al inicio.")
    return documento(ancho, 560, f"Flujo de razonamiento: {titulo}", descripcion, cuerpo)


# --------------------------------------------------------------------------- #
# Grafos por capas (mapas de parte, arquitectura, mapa del programa)
# --------------------------------------------------------------------------- #

NODO = re.compile(r'([A-Za-z0-9_]+)(?:\["(.*?)"\]|\{\{"(.*?)"\}\})?')


def interpretar(fuente: str) -> tuple[dict[str, dict], list[tuple[str, str, bool]], list[tuple[str, list[str]]], str]:
    """Devuelve nodos, aristas (origen, destino, dirigida), grupos y dirección."""
    nodos: dict[str, dict] = {}
    aristas: list[tuple[str, str, bool]] = []
    grupos: list[tuple[str, list[str]]] = []
    direccion = "TB"
    abierto: list[str] | None = None

    def registrar(trozo: str) -> str:
        m = NODO.fullmatch(trozo.strip())
        if not m:
            raise ValueError(f"nodo de diagrama no reconocido: {trozo!r}")
        clave, recto, rombo = m.groups()
        nodo = nodos.setdefault(clave, {"texto": clave, "decision": False})
        if recto is not None:
            nodo["texto"] = recto
        if rombo is not None:
            nodo["texto"], nodo["decision"] = rombo, True
        if abierto is not None and clave not in abierto:
            abierto.append(clave)
        return clave

    for linea in fuente.splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("```"):
            continue
        if linea.startswith(("flowchart", "graph")):
            direccion = linea.split()[-1]
        elif linea.startswith("subgraph"):
            abierto = []
            grupos.append((linea[len("subgraph"):].strip(), abierto))
        elif linea == "end":
            abierto = None
        else:
            dirigida = "---" not in linea
            tramos = [t for t in re.split(r"\s*(?:-->|---)\s*", linea)]
            conjuntos = [[registrar(n) for n in t.split(" & ")] for t in tramos]
            for origenes, destinos in zip(conjuntos, conjuntos[1:]):
                aristas += [(o, d, dirigida) for o in origenes for d in destinos]
    return nodos, aristas, grupos, direccion


def capas_de(nodos: dict, aristas: list) -> tuple[dict[str, int], set[tuple[str, str]]]:
    """Capa de cada nodo (camino más largo), apartando las aristas que cierran ciclo."""
    salientes: dict[str, list[str]] = {n: [] for n in nodos}
    for o, d, _ in aristas:
        salientes[o].append(d)
    retorno: set[tuple[str, str]] = set()
    estado: dict[str, int] = {}

    def visitar(n: str) -> None:
        estado[n] = 1
        for d in salientes[n]:
            if estado.get(d) == 1:
                retorno.add((n, d))
            elif d not in estado:
                visitar(d)
        estado[n] = 2

    entrantes = {d for _, d, _ in aristas}
    for n in sorted(nodos, key=lambda k: k in entrantes):
        if n not in estado:
            visitar(n)

    capa = {n: 0 for n in nodos}
    for _ in range(len(nodos)):
        for o, d, _ in aristas:
            if (o, d) not in retorno:
                capa[d] = max(capa[d], capa[o] + 1)
    return capa, retorno


def grafo(fuente: str, titulo: str) -> str:
    nodos, aristas, grupos, direccion = interpretar(fuente)
    capa, retorno = capas_de(nodos, aristas)
    w, margen, sep_x, sep_y = 208, 28, 22, 46
    # Un diagrama horizontal largo se reduce hasta no poder leerse: se dibuja de arriba abajo.
    horizontal = direccion == "LR" and (max(capa.values()) + 1) * (w + 50) <= 1100

    # Las aristas que saltan capas pasan por puntos de paso que reservan su propio hueco,
    # para no cruzar por detrás de las cajas.
    capa_de_todo = dict(capa)
    cadenas: list[tuple[str, str, bool, list[str]]] = []
    tramos: list[tuple[str, str]] = []
    for indice, (o, d, dirigida) in enumerate(aristas):
        vuelta = (o, d) in retorno
        arriba, abajo = (d, o) if vuelta else (o, d)
        paso = []
        for k in range(capa[arriba] + 1, capa[abajo]):
            punto = f"~{indice}-{k}"
            capa_de_todo[punto] = k
            paso.append(punto)
        recorrido = [arriba, *paso, abajo]
        tramos += list(zip(recorrido, recorrido[1:]))
        cadenas.append((o, d, dirigida, recorrido))

    filas: dict[int, list[str]] = {}
    for n, k in capa_de_todo.items():
        filas.setdefault(k, []).append(n)

    lineas = {n: partir(d["texto"], w - 30) for n, d in nodos.items()}
    h = max(len(v) for v in lineas.values()) * ALTO_LINEA + 24

    def anchura(n: str) -> int:
        if n in nodos:
            return h if horizontal else w
        return 24

    # Orden dentro de cada capa según la posición media de sus predecesores.
    centro: dict[str, float] = {}
    largo: dict[int, float] = {}
    for k in sorted(filas):
        def peso(n: str) -> float:
            previos = [centro[a] for a, b in tramos if b == n and a in centro]
            return sum(previos) / len(previos) if previos else 0.0
        filas[k].sort(key=peso)
        largo[k] = sum(anchura(n) for n in filas[k]) + sep_x * (len(filas[k]) - 1)
        cursor = -largo[k] / 2
        for n in filas[k]:
            centro[n] = cursor + anchura(n) / 2
            cursor += anchura(n) + sep_x

    total = max(filas) + 1
    if horizontal:
        ancho = int(margen * 2 + total * w + (total - 1) * 50)
        alto = int(margen * 2 + max(largo.values()) + 40)
        xy = {n: (margen + w / 2 + capa_de_todo[n] * (w + 50), alto / 2 + centro[n]) for n in centro}
    else:
        ancho = int(max(720, margen * 2 + max(largo.values()) + 80))
        alto = int(margen * 2 + total * h + (total - 1) * sep_y)
        xy = {n: (ancho / 2 + centro[n], margen + h / 2 + capa_de_todo[n] * (h + sep_y))
              for n in centro}

    cuerpo: list[str] = []
    for nombre, miembros in grupos:
        if not miembros:
            continue
        xs = [xy[n][0] for n in miembros]
        ys = [xy[n][1] for n in miembros]
        izq, sup = min(xs) - w / 2 - 10, min(ys) - h / 2 - 20
        cuerpo.append(
            f'<rect x="{izq:.0f}" y="{sup:.0f}" width="{max(xs) - min(xs) + w + 20:.0f}" '
            f'height="{max(ys) - min(ys) + h + 30:.0f}" rx="12" fill="none" stroke="{LINEA}" '
            'stroke-dasharray="4 4"/>')
        cuerpo.append(f'<text x="{izq + 10:.0f}" y="{sup + 13:.0f}" font-size="11" '
                      f'fill="{TENUE}">{esc(nombre)}</text>')

    def extremo(n: str, salida: bool) -> tuple[float, float]:
        x, y = xy[n]
        mitad = ((w if horizontal else h) / 2) if n in nodos else 0
        signo = 1 if salida else -1
        return (x + signo * mitad, y) if horizontal else (x, y + signo * mitad)

    for o, d, dirigida, recorrido in cadenas:
        vuelta = (o, d) in retorno
        camino = ""
        for a, b in zip(recorrido, recorrido[1:]):
            (x1, y1), (x2, y2) = extremo(a, True), extremo(b, False)
            if horizontal:
                medio = (x1 + x2) / 2
                curva = f"C {medio:.0f} {y1:.0f}, {medio:.0f} {y2:.0f}, {x2:.0f} {y2:.0f}"
            else:
                medio = (y1 + y2) / 2
                curva = f"C {x1:.0f} {medio:.0f}, {x2:.0f} {medio:.0f}, {x2:.0f} {y2:.0f}"
            if not camino:
                camino = f"M{x1:.0f} {y1:.0f}"
            else:
                camino += f" L {x1:.0f} {y1:.0f}"
            camino += f" {curva}"
        trazo = flecha(camino, vuelta)
        if vuelta:
            # El recorrido se dibuja de arriba abajo; la punta va en el extremo superior.
            trazo = trazo.replace('marker-end="url(#punta)"', 'marker-start="url(#punta)"')
        if not dirigida:
            trazo = trazo.replace(' marker-end="url(#punta)"', "")
        cuerpo.append(trazo)

    con_salida = {o for o, d, _ in aristas if (o, d) not in retorno}
    for n, datos in nodos.items():
        x, y = xy[n]
        estilo = "decision" if datos["decision"] else ("nodo" if n in con_salida else "evidencia")
        cuerpo.append(caja(x, y, w, h, lineas[n], estilo, hexagono=datos["decision"]))

    limpio = {n: re.sub(r"<br\s*/?>", " ", d["texto"]) for n, d in nodos.items()}
    descripcion = "; ".join(f"{limpio[o]} → {limpio[d]}" for o, d, _ in aristas)
    return documento(ancho, alto, titulo, descripcion, cuerpo)


# --------------------------------------------------------------------------- #
# Portada del programa
# --------------------------------------------------------------------------- #

def portada(titulo: str, partes: int, clases: int, actividades: int, etapas: list[dict]) -> str:
    ancho, alto = 960, 300
    cuerpo = [
        f'<rect x="1" y="1" width="{ancho - 2}" height="118" rx="14" fill="#12233a"/>',
        f'<text x="32" y="56" font-size="27" font-weight="700" fill="#ffffff">{esc(titulo)}</text>',
        f'<text x="32" y="92" font-size="16" fill="#b9cbe4">{partes} partes · {clases} clases · '
        f'{actividades} actividades · de cómo aprende una persona a cómo se forma a quien enseña</text>',
    ]
    colores = ["#2e8b57", "#2f6fc4", "#6f4bb8", "#c8811a", "#b8433a", "#7a5a44", "#3b7f8c"]
    cantidad = len(etapas)
    paso = (ancho - 40) / cantidad
    for i, etapa in enumerate(etapas):
        x = 20 + i * paso + paso / 2
        color = colores[i % len(colores)]
        nombre = etapa["nombre"].split("— ", 1)[-1]
        cuerpo.append(
            f'<rect x="{x - paso / 2 + 5:.0f}" y="140" width="{paso - 10:.0f}" height="140" rx="12" '
            f'fill="#ffffff" stroke="{color}" stroke-width="1.5"/>')
        cuerpo.append(f'<circle cx="{x:.0f}" cy="170" r="17" fill="{color}"/>')
        cuerpo.append(f'<text x="{x:.0f}" y="176" font-size="16" font-weight="700" fill="#ffffff" '
                      f'text-anchor="middle">{esc(etapa["id"])}</text>')
        cuerpo.append(texto_centrado(x, 223, partir(nombre, int(paso - 22), 12), 12))
        cuerpo.append(texto_centrado(x, 266, [f"{len(etapa['partes'])} partes"], 12, TENUE, False))
    return documento(ancho, alto, titulo,
                     f"Programa de {partes} partes y {clases} clases en {cantidad} etapas.", cuerpo)


# --------------------------------------------------------------------------- #
# Rutas por rol
# --------------------------------------------------------------------------- #

def _texto(x: float, y: float, texto: str, cuerpo: int = CUERPO, color: str = TINTA,
           negrita: bool = False, ancla: str = "start") -> str:
    peso = ' font-weight="600"' if negrita else ""
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{cuerpo}" fill="{color}" '
            f'text-anchor="{ancla}"{peso}>{esc(texto)}</text>')


def _panel(x: float, y: float, ancho: float, alto: float, estilo: str,
           discontinuo: bool = False) -> str:
    relleno, trazo = ESTILOS[estilo]
    guion = ' stroke-dasharray="6 4"' if discontinuo else ""
    return (f'<rect x="{x:.0f}" y="{y:.0f}" width="{ancho:.0f}" height="{alto:.0f}" rx="10" '
            f'fill="{relleno}" stroke="{trazo}" stroke-width="1.5"{guion}/>')


def ruta_de_rol(titulo: str, pasos: list[dict], opcionales: list[dict],
                especializacion: list[tuple[int, str]]) -> str:
    """Mapa vertical de la ruta: núcleo numerado, partes condicionales y especialización.

    Cada paso es {"etiqueta", "partes": [nombres], "clases", "texto"}.
    """
    ancho = 900
    cuerpo = [_texto(30, 38, titulo, 19, negrita=True)]
    y = 58
    descripcion = []

    def bloque(paso: dict, marca: str, estilo: str, discontinuo: bool) -> None:
        nonlocal y
        nombres = partir(" · ".join(paso["partes"]), 470, tope=3)
        motivo = partir(paso["texto"], 250, 12, tope=4)
        alto = max(len(nombres) * ALTO_LINEA + 34, len(motivo) * 15 + 24, 62)
        cuerpo.append(_panel(84, y, 786, alto, estilo, discontinuo))
        cuerpo.append(f'<circle cx="46" cy="{y + alto / 2:.0f}" r="17" fill="{ESTILOS[estilo][1]}"/>')
        cuerpo.append(_texto(46, y + alto / 2 + 5, marca, 14, "#ffffff", True, "middle"))
        cuerpo.append(_texto(102, y + 22, f"{paso['etiqueta']} · {paso['clases']} clases", 12, TENUE))
        for i, linea in enumerate(nombres):
            cuerpo.append(_texto(102, y + 42 + i * ALTO_LINEA, linea, CUERPO, negrita=True))
        for i, linea in enumerate(motivo):
            cuerpo.append(_texto(600, y + 26 + i * 15, linea, 12, TENUE))
        descripcion.append(f"{marca}: {paso['etiqueta']}, {', '.join(paso['partes'])}")
        y += alto + 18

    for numero, paso in enumerate(pasos, 1):
        if numero > 1:
            cuerpo.append(flecha(f"M46 {y - 18:.0f} L46 {y + 12:.0f}"))
        bloque(paso, str(numero), "nodo", False)
    for paso in opcionales:
        bloque(paso, "?", "neutro", True)
    if especializacion:
        cuerpo.append(_texto(30, y + 16, "Especialización sugerida, en este orden", 14, negrita=True))
        y += 30
        columnas = 2
        w = (840 - 14) / columnas
        for i, (numero, nombre) in enumerate(especializacion):
            x = 30 + (i % columnas) * (w + 14)
            fila = y + (i // columnas) * 62
            cuerpo.append(_panel(x, fila, w, 52, "concepto"))
            lineas = partir(f"{numero:02d} · {nombre}", w - 24, 12, tope=2)
            for k, linea in enumerate(lineas):
                cuerpo.append(_texto(x + 14, fila + (31 if len(lineas) == 1 else 22) + k * 15, linea, 12))
        y += ((len(especializacion) + 1) // columnas) * 62
        descripcion.append("especialización: " + ", ".join(n for _, n in especializacion))
    return documento(ancho, int(y + 10), titulo, "; ".join(descripcion), cuerpo)


def plan_90(titulo: str, fases: list[dict]) -> str:
    """Tres columnas: foco, acciones y entregable de cada mes."""
    ancho, w = 900, 270
    columnas = []
    for fase in fases:
        acciones = [partir(a, w - 44, 12, tope=6) for a in fase["acciones"]]
        columnas.append((partir(fase["foco"], w - 24, tope=2), acciones,
                         partir(fase["entregable"], w - 40, 12, tope=3)))
    alto_acciones = max(sum(len(a) * 15 + 10 for a in c[1]) for c in columnas)
    alto = 196 + alto_acciones + 20
    cuerpo = [_texto(30, 38, titulo, 18, negrita=True), flecha("M36 62 L864 62")]
    descripcion = []
    for i, (fase, (foco, acciones, entregable)) in enumerate(zip(fases, columnas)):
        x = 30 + i * (w + 15)
        cuerpo.append(_panel(x, 74, w, 60, "nodo"))
        cuerpo.append(_texto(x + w / 2, 94, fase["fase"], 12, TENUE, ancla="middle"))
        for k, linea in enumerate(foco):
            cuerpo.append(_texto(x + w / 2, 112 + k * 14, linea, 13, negrita=True, ancla="middle"))
        y = 156
        for lineas in acciones:
            cuerpo.append(f'<circle cx="{x + 10}" cy="{y - 4}" r="3" fill="{ESTILOS["nodo"][1]}"/>')
            for k, linea in enumerate(lineas):
                cuerpo.append(_texto(x + 22, y + k * 15, linea, 12))
            y += len(lineas) * 15 + 10
        base = 156 + alto_acciones
        cuerpo.append(_panel(x, base, w, 62, "evidencia"))
        for k, linea in enumerate(entregable):
            cuerpo.append(_texto(x + w / 2, base + 22 + k * 15, linea, 12, ancla="middle"))
        descripcion.append(f"{fase['fase']}: {fase['foco']}, entregable {fase['entregable']}")
    return documento(ancho, int(alto + 40), titulo, "; ".join(descripcion), cuerpo)


def progresion(titulo: str, niveles: list[dict]) -> str:
    """Escalera de tres peldaños."""
    ancho, w = 900, 270
    estilos = ("nodo", "concepto", "evidencia")
    cuerpo = [_texto(30, 38, titulo, 18, negrita=True)]
    descripcion = []
    for i, (nivel, estilo) in enumerate(zip(niveles, estilos)):
        x, y = 30 + i * (w + 15), 150 - i * 45
        cuerpo.append(_panel(x, y, w, 130 + i * 45, estilo))
        cuerpo.append(_texto(x + w / 2, y + 24, nivel["nivel"], 15, negrita=True, ancla="middle"))
        lineas = partir(nivel["foco"], w - 30, tope=3)
        for k, linea in enumerate(lineas):
            cuerpo.append(_texto(x + w / 2, y + 48 + k * 16, linea, 13, ancla="middle"))
        base = y + 62 + len(lineas) * 16
        for k, linea in enumerate(partir(nivel["hito"], w - 30, 12, tope=3)):
            cuerpo.append(_texto(x + w / 2, base + k * 15, linea, 12, TENUE, ancla="middle"))
        descripcion.append(f"{nivel['nivel']}: {nivel['foco']}; hito: {nivel['hito']}")
    return documento(ancho, 300, titulo, "; ".join(descripcion), cuerpo)


def matriz_de_roles(roles: list[tuple[str, set[int], set[int], set[int]]], partes: int) -> str:
    """Roles en filas, partes en columnas: núcleo, condicional y especialización."""
    izq, celda, sup = 250, 24, 74
    ancho = izq + partes * celda + 24
    alto = sup + len(roles) * celda + 54
    azul, gris, morado = ESTILOS["nodo"][1], ESTILOS["neutro"][1], ESTILOS["concepto"][1]
    cuerpo = [_texto(20, 34, "Qué partes recorre cada rol", 18, negrita=True)]
    for p in range(partes):
        cuerpo.append(_texto(izq + p * celda + celda / 2, sup - 10, f"{p:02d}", 11, TENUE, ancla="middle"))
    for i, (nombre, nucleo, condicional, especial) in enumerate(roles):
        y = sup + i * celda
        cuerpo.append(_texto(izq - 10, y + 16, nombre, 12, ancla="end"))
        for p in range(partes):
            x = izq + p * celda
            color = azul if p in nucleo else gris if p in condicional else morado if p in especial else "#eef1f5"
            cuerpo.append(f'<rect x="{x + 2}" y="{y + 2}" width="{celda - 4}" height="{celda - 4}" '
                          f'rx="4" fill="{color}"/>')
    base = sup + len(roles) * celda + 28
    for i, (color, rotulo) in enumerate([(azul, "Núcleo"), (gris, "Según el caso"),
                                         (morado, "Especialización sugerida")]):
        x = izq + i * 170
        cuerpo.append(f'<rect x="{x}" y="{base - 12}" width="14" height="14" rx="3" fill="{color}"/>')
        cuerpo.append(_texto(x + 22, base, rotulo, 12))
    descripcion = "; ".join(f"{n}: núcleo {', '.join(f'{p:02d}' for p in sorted(c))}"
                            for n, c, _, _ in roles)
    return documento(ancho, alto, "Qué partes recorre cada rol", descripcion, cuerpo)
