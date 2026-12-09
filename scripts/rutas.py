#!/usr/bin/env python3
"""Vistas de las rutas por rol, derivadas de una sola fuente.

`manifests/rutas.json` dice qué partes recorre cada rol; `manifests/rutas/<rol>.json`
aporta la profundidad de su guía. Desde ahí se rellenan los bloques marcados con
`<!-- nombre:inicio -->` y `<!-- nombre:fin -->` del README, del índice de rutas y de
cada guía, y se dibujan sus SVG. El texto fuera de los bloques es de autor y no se toca.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import diagramas

RAIZ = Path(__file__).resolve().parents[1]
MANIFIESTOS = RAIZ / "manifests"
HORAS_POR_CLASE = 2.5


def cargar() -> dict[str, dict]:
    return json.loads((MANIFIESTOS / "rutas.json").read_text(encoding="utf-8"))["rutas"]


def partes_de(pasos: list[dict]) -> set[int]:
    return {p for paso in pasos for p in paso["partes"]}


def reemplazar(texto: str, nombre: str, bloque: str) -> str:
    patron = re.compile(rf"<!-- {re.escape(nombre)}:inicio -->.*?<!-- {re.escape(nombre)}:fin -->", re.S)
    nuevo = f"<!-- {nombre}:inicio -->\n{bloque.strip()}\n<!-- {nombre}:fin -->"
    texto, veces = patron.subn(lambda _: nuevo, texto)
    if veces != 1:
        raise ValueError(f"se esperaba un bloque «{nombre}» y hay {veces}")
    return texto


def tramo(numeros: list[int]) -> str:
    """[0,1,2,4] -> «00–02 · 04»."""
    grupos: list[list[int]] = []
    for n in sorted(numeros):
        if grupos and n == grupos[-1][-1] + 1:
            grupos[-1].append(n)
        else:
            grupos.append([n])
    return " · ".join(f"{g[0]:02d}" if len(g) == 1 else f"{g[0]:02d}–{g[-1]:02d}" for g in grupos)


def etiqueta(partes: list[int]) -> str:
    return ("Parte " if len(partes) == 1 else "Partes ") + tramo(partes)


def _nombre_de_rol(ruta: dict) -> str:
    return re.search(r"\[([^\]]+)\]", ruta["enlace"]).group(1)


def actualizar_evidencia(texto: str) -> str:
    """Cuenta las clases por estado de evidencia en la tabla del README."""
    estados: dict[str, int] = {}
    for archivo in (MANIFIESTOS / "classes").glob("*.json"):
        for clase in json.loads(archivo.read_text(encoding="utf-8")):
            estados[clase["evidencia"]] = estados.get(clase["evidencia"], 0) + 1
    return re.sub(r"^(\| `([A-Z-]+)` \|[^|\n]*\|) \d+ \|$",
                  lambda m: f"{m.group(1)} {estados.get(m.group(2), 0)} |", texto, flags=re.M)


def construir(curriculo: list[dict]) -> dict[Path, str]:
    """Archivos que dependen de las rutas, más la tabla de evidencia del README."""
    rutas = cargar()
    titulos = {c["part"]: c["part_title"] for c in curriculo}
    carpetas = {c["part"]: c["part_slug"] for c in curriculo}
    clases = {c["global_class"]: c for c in curriculo}
    salidas: dict[Path, str] = {}
    activos = RAIZ / "assets" / "rutas"

    def enlace_parte(n: int, base: str) -> str:
        return f"[{n:02d} {titulos[n]}]({base}curriculum/{carpetas[n]}/README.md)"

    def enlace_clases(numeros: list[int], base: str) -> str:
        return " · ".join(
            f"[{n:03d}]({base}curriculum/{clases[n]['part_slug']}/{clases[n]['slug']}/README.md)"
            for n in numeros)

    # --- Tabla del README y matriz ------------------------------------------
    filas = ["| Rol | Núcleo | Clases | Especialización sugerida | Producto principal |",
             "|---|---|---:|---|---|"]
    matriz = []
    indice = (RAIZ / "rutas" / "README.md").read_text(encoding="utf-8")

    for rol, ruta in rutas.items():
        nucleo = partes_de(ruta["pasos"])
        condicional = partes_de(ruta["opcionales"])
        especial = ruta["especializacion"]
        total = len(nucleo) * 12
        completo = len(nucleo) == len(titulos)
        filas.append(
            f"| {ruta['enlace']} | {'el programa completo' if completo else tramo(list(nucleo))} "
            f"| {total} | {' · '.join(f'{p:02d}' for p in especial) or '—'} | {ruta['artefacto']} |")
        matriz.append((_nombre_de_rol(ruta), nucleo, condicional, set(especial)))

        lista = []
        for i, paso in enumerate(ruta["pasos"], 1):
            nombre = "Las partes" if completo else f"**{etiqueta(paso['partes'])}**"
            rango = "" if completo else " ({})".format(", ".join(
                f"{p * 12 + 1:03d}–{p * 12 + 12:03d}" for p in paso["partes"])
                if paso["partes"] != [0, 1, 2] else "001–036")
            lista.append(f"{i}. 📚 {nombre} — {paso['texto']}{rango}")
        for i, paso in enumerate(ruta["opcionales"], len(lista) + 1):
            lista.append(f"{i}. 📚 **{etiqueta(paso['partes'])}**, {paso['texto']}")
        resumen = f"\n**Núcleo:** {total} clases."
        if especial:
            resumen += " **Especialización sugerida:** " + " · ".join(
                enlace_parte(p, "../") for p in especial) + "."
        indice = reemplazar(indice, f"ruta-{rol}", "\n".join(lista) + "\n" + resumen)

        # --- Guía del rol ---------------------------------------------------
        guia_ruta = RAIZ / "rutas" / f"{rol}.md"
        guia = guia_ruta.read_text(encoding="utf-8")
        nombre_rol = _nombre_de_rol(ruta)
        salidas[activos / f"{rol}-ruta.svg"] = diagramas.ruta_de_rol(
            f"Ruta: {nombre_rol}",
            [{"etiqueta": etiqueta(p["partes"]), "clases": 12 * len(p["partes"]), "texto": p.get("motivo", p["texto"]),
              "partes": ([titulos[n] for n in p["partes"]] if len(p["partes"]) <= 4
                         else [f"Las {len(p['partes'])} partes del programa"])}
             for p in ruta["pasos"]],
            [{"etiqueta": etiqueta(p["partes"]), "clases": 12 * len(p["partes"]), "texto": p.get("motivo", p["texto"]),
              "partes": [titulos[n] for n in p["partes"]]} for p in ruta["opcionales"]],
            [(p, titulos[p]) for p in especial])
        horas = int(total * HORAS_POR_CLASE)
        guia = reemplazar(
            guia, "resumen",
            f"**Núcleo:** {len(nucleo)} partes · {total} clases · {horas} horas de trabajo estimadas.\n\n"
            f"![Mapa de la ruta de {nombre_rol}](../assets/rutas/{rol}-ruta.svg)")
        if especial:
            texto = ("**Especialización · etapa F.** Estas partes profundizan donde el oficio se juega "
                     "en la práctica. Para este rol, en este orden: "
                     + " · ".join(enlace_parte(p, "../") for p in especial) + ".")
        else:
            texto = ("**Especialización · etapa F.** Este rol recorre el programa completo, "
                     "incluidas todas las partes de especialización.")
        guia = reemplazar(guia, "especializacion", texto)

        detalle = MANIFIESTOS / "rutas" / f"{rol}.json"
        if detalle.exists():
            d = json.loads(detalle.read_text(encoding="utf-8"))
            salidas[activos / f"{rol}-plan.svg"] = diagramas.plan_90(
                f"Primeros 90 días: {nombre_rol}", d["plan_90_dias"])
            salidas[activos / f"{rol}-progresion.svg"] = diagramas.progresion(
                f"Progresión: {nombre_rol}", d["progresion"])
            b = ["## 🎯 Competencias observables", "",
                 "| Competencia | Al empezar | Con dominio | Evidencia | Clases |",
                 "|---|---|---|---|---|"]
            b += [f"| **{c['nombre']}** | {c['inicial']} | {c['autonomo']} | {c['evidencia']} "
                  f"| {enlace_clases(c['clases'], '../')} |" for c in d["competencias"]]
            b += ["", "## 🧩 Tres situaciones para ensayar el criterio", "",
                  "Casos ficticios: sirven para razonar, no para copiar la respuesta.", ""]
            for i, s in enumerate(d["situaciones"], 1):
                b += [f"### {i}. {s['titulo']}", "", s["situacion"], "",
                      f"- **Qué hay que decidir:** {s['decision']}",
                      f"- **La respuesta tentadora:** {s['error_frecuente']}",
                      f"- **Clases que ayudan:** {enlace_clases(s['clases'], '../')}", ""]
            b += ["## 🗺️ Plan de los primeros 90 días", "",
                  f"![Plan de 90 días de {nombre_rol}](../assets/rutas/{rol}-plan.svg)", "",
                  "## 📊 Cómo saber si vas bien", "",
                  "| Señal | Cómo se observa | Cómo se distorsiona |", "|---|---|---|"]
            b += [f"| **{i['senal']}** | {i['como_se_observa']} | {i['mal_uso']} |"
                  for i in d["indicadores"]]
            b += ["", "## 🚧 Límites del rol", ""] + [f"- {x}" for x in d["limites"]]
            guia = reemplazar(guia, "profundidad", "\n".join(b))
            guia = reemplazar(guia, "progresion",
                              f"![Progresión de {nombre_rol}](../assets/rutas/{rol}-progresion.svg)")
        salidas[guia_ruta] = guia

    salidas[activos / "matriz-roles.svg"] = diagramas.matriz_de_roles(matriz, len(titulos))
    indice = reemplazar(indice, "matriz",
                        "![Matriz de roles y partes: núcleo, partes según el caso y especialización]"
                        "(../assets/rutas/matriz-roles.svg)")
    salidas[RAIZ / "rutas" / "README.md"] = indice
    readme = RAIZ / "README.md"
    texto = reemplazar(readme.read_text(encoding="utf-8"), "rutas", "\n".join(filas))
    salidas[readme] = actualizar_evidencia(texto)
    return salidas
