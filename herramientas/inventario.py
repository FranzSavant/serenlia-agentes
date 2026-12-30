#!/usr/bin/env python3
"""Vera - inventario: cobertura, faltante, compra urgente y merma.

Lee datos/inventario.csv y escribe un plan de 30 dias en Markdown (y lo imprime).

Columnas del CSV:
  insumo, unidad, consumo_semanal, en_bodega, dias_reposicion, vida_util_dias, costo_unidad

Formulas (con dias_reposicion = tiempo que tarda el proveedor en entregar):
  consumo_diario   = consumo_semanal / 7
  cobertura_dias   = en_bodega / consumo_diario
  faltante         = max(0, dias_reposicion - cobertura_dias) * consumo_diario
  compra_urgente   = faltante * (1 + margen)
  merma            = max(0, cobertura_dias - vida_util_dias) * consumo_diario

Uso:
  python herramientas/inventario.py
  python herramientas/inventario.py --datos datos/inventario.csv --salida resultados/plan-30-dias.md --margen 0.15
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
    if v is None:
        return "-"
    if dec == 0:
        return f"{v:,.0f}"
    return f"{v:,.{dec}f}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Vera - plan de inventario de 30 dias")
    ap.add_argument("--datos", default="datos/inventario.csv")
    ap.add_argument("--salida", default="resultados/plan-30-dias.md")
    ap.add_argument("--margen", type=float, default=0.15, help="margen por demora (0.15 = 15%%)")
    a = ap.parse_args()

    ruta = pathlib.Path(a.datos)
    if not ruta.exists():
        print(f"No encuentro {ruta}. Revisa la ruta con --datos.", file=sys.stderr)
        return 1
    with ruta.open(encoding="utf-8-sig", newline="") as fh:
        filas = list(csv.DictReader(fh))
    if not filas:
        print("El CSV esta vacio. Agrega una fila por insumo.", file=sys.stderr)
        return 1

    res = []
    for r in filas:
        nombre = (r.get("insumo") or "").strip()
        if not nombre:
            continue
        unidad = (r.get("unidad") or "unidad").strip()
        consumo_sem = num(r.get("consumo_semanal"))
        bodega = num(r.get("en_bodega"))
        repo = num(r.get("dias_reposicion"))
        vida = num(r.get("vida_util_dias"))
        costo = num(r.get("costo_unidad"))
        if consumo_sem <= 0:
            res.append(dict(insumo=nombre, unidad=unidad, error="consumo_semanal debe ser mayor que 0"))
            continue
        diario = consumo_sem / 7.0
        cobertura = bodega / diario
        faltante = max(0.0, repo - cobertura) * diario
        urgente = faltante * (1.0 + a.margen)
        merma = max(0.0, cobertura - vida) * diario if vida > 0 else 0.0
        if faltante > 0.01:
            estado = "urgente"
        elif merma > 0.01:
            estado = "merma"
        else:
            estado = "ok"
        res.append(dict(insumo=nombre, unidad=unidad, diario=diario, cobertura=cobertura, repo=repo, vida=vida,
                        faltante=faltante, urgente=urgente, merma=merma, costo=costo, estado=estado))

    validos = [x for x in res if "error" not in x]
    orden = {"urgente": 0, "merma": 1, "ok": 2}
    validos.sort(key=lambda x: (orden[x["estado"]], -x["faltante"], -x["merma"]))
    errores = [x for x in res if "error" in x]

    hoy = datetime.date.today().isoformat()
    lineas = []
    lineas.append("# Plan de compras e inventario de 30 dias")
    lineas.append("")
    lineas.append(f"Generado el {hoy} con `datos/inventario.csv` · margen por demora {a.margen*100:.0f}%.")
    lineas.append("")
    lineas.append("## Resumen")
    lineas.append("")
    urgentes = [x for x in validos if x["estado"] == "urgente"]
    mermas = [x for x in validos if x["estado"] == "merma"]
    if urgentes:
        lineas.append(f"- **{len(urgentes)} insumo(s) con faltante antes del proximo pedido:** " +
                      ", ".join(f"{x['insumo']} ({fmt(x['urgente'])} {x['unidad']})" for x in urgentes) + ".")
    else:
        lineas.append("- Ningun insumo tiene faltante antes del proximo pedido con estos datos.")
    if mermas:
        lineas.append(f"- **{len(mermas)} insumo(s) con riesgo de merma:** " +
                      ", ".join(f"{x['insumo']} (~{fmt(x['merma'])} {x['unidad']})" for x in mermas) + ".")
    else:
        lineas.append("- No hay riesgo de merma con estos datos.")
    if errores:
        lineas.append("- Filas con error (revisalas en el CSV): " + ", ".join(x["insumo"] for x in errores) + ".")
    lineas.append("")
    lineas.append("## Tabla")
    lineas.append("")
    lineas.append("| Insumo | Unidad | Cobertura (dias) | Reposicion (dias) | Faltante | Compra urgente | Merma estimada | Estado |")
    lineas.append("|---|---|---:|---:|---:|---:|---:|---|")
    for x in validos:
        lineas.append(f"| {x['insumo']} | {x['unidad']} | {fmt(x['cobertura'])} | {fmt(x['repo'],0)} | "
                      f"{fmt(x['faltante'])} | {fmt(x['urgente'])} | {fmt(x['merma'])} | {x['estado']} |")
    lineas.append("")
    if urgentes:
        lineas.append("## Que pedir primero")
        lineas.append("")
        for i, x in enumerate(urgentes, 1):
            lineas.append(f"{i}. **{x['insumo']}**: pedir ~{fmt(x['urgente'])} {x['unidad']} hoy "
                          f"(faltante {fmt(x['faltante'])} {x['unidad']}; cobertura {fmt(x['cobertura'])} dias vs "
                          f"{fmt(x['repo'],0)} dias de reposicion).")
        lineas.append("")
    if mermas:
        lineas.append("## Merma: comprar para menos dias")
        lineas.append("")
        for x in mermas:
            lineas.append(f"- **{x['insumo']}**: la cobertura ({fmt(x['cobertura'])} dias) supera la vida util "
                          f"({fmt(x['vida'],0)} dias). Ajusta la compra a ~{fmt(x['vida'],0)} dias; "
                          f"hay ~{fmt(x['merma'])} {x['unidad']} en riesgo.")
        lineas.append("")
    lineas.append("## 3 acciones para los proximos 30 dias")
    lineas.append("")
    if urgentes:
        lineas.append(f"1. Pide hoy los insumos urgentes con las cantidades de arriba (ya incluyen {a.margen*100:.0f}% de margen).")
    else:
        lineas.append("1. Mantene el ritmo de pedidos: no hay faltantes previstos con estos datos.")
    if mermas:
        lineas.append("2. Compra los insumos con merma para menos dias y revisa la bodega dos veces por semana.")
    else:
        lineas.append("2. Revisa la bodega una vez por semana para mantener los datos al dia.")
    lineas.append("3. Actualiza `datos/inventario.csv` cada semana (consumo y bodega) y volve a correr el calculo.")
    lineas.append("")
    lineas.append("> Ejemplo generado por Vera, el agente de inventario de Serenlia. Los numeros salen del CSV; "
                  "si un dato no esta, no se inventa: se pide. Tu encargado revisa y aprueba.")
    lineas.append("")

    texto = "\n".join(lineas)
    salida = pathlib.Path(a.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
