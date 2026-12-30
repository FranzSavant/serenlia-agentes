#!/usr/bin/env python3
"""Rita - produccion: plan semanal por plato.

Lee datos/platos.csv y escribe un plan de produccion en Markdown (y lo imprime).

Columnas del CSV:
  plato, ventas_semana, insumo_principal, cantidad_por_plato, unidad

Calcula:
  ventas_dia        = ventas_semana / 7
  preparar_dia      = techo(ventas_dia * (1 + colchon))
  insumo_semanal    = ventas_semana * cantidad_por_plato
  insumo_dia        = insumo_semanal / 7

Uso:
  python herramientas/produccion.py
  python herramientas/produccion.py --datos datos/platos.csv --salida resultados/produccion-semana.md --colchon 0.10
"""
from __future__ import annotations

import argparse
import csv
import datetime
import math
import pathlib
import sys


def num(value, default=0.0):
    try:
        s = str(value or "").strip().replace(",", ".")
        if s == "":
            return default
        v = float(s)
        return v if math.isfinite(v) else default
    except ValueError:
        return default


def fmt(v, dec=1):
    if dec == 0:
        return f"{v:,.0f}"
    return f"{v:,.{dec}f}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Rita - plan de produccion semanal")
    ap.add_argument("--datos", default="datos/platos.csv")
    ap.add_argument("--salida", default="resultados/produccion-semana.md")
    ap.add_argument("--colchon", type=float, default=0.10, help="colchon sobre ventas (0.10 = 10%%)")
    a = ap.parse_args()

    ruta = pathlib.Path(a.datos)
    if not ruta.exists():
        print(f"No encuentro {ruta}. Revisa la ruta con --datos.", file=sys.stderr)
        return 1
    with ruta.open(encoding="utf-8-sig", newline="") as fh:
        filas = list(csv.DictReader(fh))
    if not filas:
        print("El CSV esta vacio. Agrega una fila por plato.", file=sys.stderr)
        return 1

    platos, por_insumo, errores = [], {}, []
    for r in filas:
        plato = (r.get("plato") or "").strip()
        if not plato:
            continue
        ventas = num(r.get("ventas_semana"))
        insumo = (r.get("insumo_principal") or "").strip()
        por_plato = num(r.get("cantidad_por_plato"))
        unidad = (r.get("unidad") or "unidad").strip()
        if ventas <= 0 or por_plato <= 0:
            errores.append(plato)
            continue
        ventas_dia = ventas / 7.0
        preparar_dia = math.ceil(ventas_dia * (1.0 + a.colchon))
        insumo_sem = ventas * por_plato
        insumo_dia = insumo_sem / 7.0
        platos.append(dict(plato=plato, ventas=ventas, dia=ventas_dia, preparar=preparar_dia,
                           insumo=insumo, sem=insumo_sem, dd=insumo_dia, unidad=unidad))
        if insumo:
            k = (insumo, unidad)
            por_insumo[k] = por_insumo.get(k, 0.0) + insumo_sem

    platos.sort(key=lambda x: -x["ventas"])
    hoy = datetime.date.today().isoformat()
    L = []
    L.append("# Plan de produccion de la semana")
    L.append("")
    L.append(f"Generado el {hoy} con `datos/platos.csv` · colchon {a.colchon*100:.0f}% sobre las ventas.")
    L.append("")
    L.append("## Cuanto preparar cada dia")
    L.append("")
    L.append("| Plato | Ventas/semana | Ventas/dia | Preparar/dia |")
    L.append("|---|---:|---:|---:|")
    for x in platos:
        L.append(f"| {x['plato']} | {fmt(x['ventas'],0)} | {fmt(x['dia'])} | {fmt(x['preparar'],0)} |")
    L.append("")
    L.append("## Insumo principal: necesidad diaria y semanal")
    L.append("")
    L.append("| Insumo | Unidad | Necesidad/dia | Necesidad/semana |")
    L.append("|---|---|---:|---:|")
    for (insumo, unidad), sem in sorted(por_insumo.items(), key=lambda kv: -kv[1]):
        L.append(f"| {insumo} | {unidad} | {fmt(sem/7.0)} | {fmt(sem)} |")
    L.append("")
    if errores:
        L.append("## Filas con error")
        L.append("")
        L.append("Revisa `ventas_semana` y `cantidad_por_plato` (deben ser mayores que 0): " + ", ".join(errores) + ".")
        L.append("")
    L.append("## Pasos")
    L.append("")
    L.append("1. Ajusta los platos con los dias de mas venta (viernes, sabado, domingo).")
    L.append("2. Compara la necesidad semanal de cada insumo con `datos/inventario.csv` (si tenes el archivo) antes de comprar.")
    L.append("3. Despues del servicio, anota las ventas reales y actualiza `datos/platos.csv`.")
    L.append("")
    L.append("> Plan generado por Rita, el agente de produccion de Serenlia. Los numeros salen del CSV; "
              "si falta un dato, se pide. Tu encargado decide y aprueba.")
    L.append("")

    texto = "\n".join(L)
    salida = pathlib.Path(a.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
