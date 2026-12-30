#!/usr/bin/env python3
"""Tino - compras: borrador del pedido de la semana.

Lee datos/inventario.csv y escribe un borrador de pedido en Markdown (y lo imprime).
Usa las mismas formulas que Vera:
  cobertura = en_bodega / (consumo_semanal/7)
  faltante  = max(0, dias_reposicion - cobertura) * consumo_diario
  compra urgente = faltante * (1 + margen)
  merma    = max(0, cobertura - vida_util_dias) * consumo_diario

El pedido incluye:
  - Lo urgente: lo que hay que pedir hoy para llegar al proximo pedido.
  - Para la semana: lo que se consume desde el proximo pedido hasta el siguiente (7 dias), menos lo que
    queda despues de cubrir el faltante, para completar el ciclo semanal.
  - Merma: insumos donde conviene comprar menos que la semana completa.

Uso:
  python herramientas/pedidos.py
  python herramientas/pedidos.py --datos datos/inventario.csv --salida resultados/pedido-semana.md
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
    ap = argparse.ArgumentParser(description="Tino - borrador de pedido semanal")
    ap.add_argument("--datos", default="datos/inventario.csv")
    ap.add_argument("--salida", default="resultados/pedido-semana.md")
    ap.add_argument("--margen", type=float, default=0.15)
    ap.add_argument("--dias-semana", type=float, default=7.0, help="dias que cubre el pedido semanal")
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

    urgente, semanal, merma_rows, ok_rows, errores = [], [], [], [], []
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
            errores.append(nombre)
            continue
        diario = consumo_sem / 7.0
        cobertura = bodega / diario
        faltante = max(0.0, repo - cobertura) * diario
        compra_urgente = faltante * (1.0 + a.margen)
        merma = max(0.0, cobertura - vida) * diario if vida > 0 else 0.0

        # que queda en bodega cuando llega el pedido urgente (con el margen)
        bodega_post = max(0.0, bodega - repo * diario) + compra_urgente
        # para cubrir los dias que faltan hasta el proximo pedido
        falta_semana = max(0.0, a.dias_semana * diario - bodega_post)
        # si hay merma, no traer mas de lo que dura
        tope_merma = max(0.0, vida * diario - bodega_post) if vida > 0 and merma > 0.01 else None
        if tope_merma is not None:
            falta_semana = min(falta_semana, tope_merma)
        total = compra_urgente + falta_semana
        item = dict(insumo=nombre, unidad=unidad, urgente=compra_urgente, semana=falta_semana, total=total,
                    costo=costo, merma=merma, cobertura=cobertura, repo=repo)
        if faltante > 0.01:
            urgente.append(item)
        elif merma > 0.01:
            merma_rows.append(item)
        elif falta_semana > 0.01:
            semanal.append(item)
        else:
            ok_rows.append(item)

    hoy = datetime.date.today().isoformat()
    L = []
    L.append("# Borrador de pedido de la semana")
    L.append("")
    L.append(f"Generado el {hoy} con `datos/inventario.csv` · margen por demora {a.margen*100:.0f}%.")
    L.append("")
    L.append("> Borrador para que tu encargado lo revise y apruebe. No se envia nada solo.")
    L.append("")
    total_costo = 0.0
    if urgente:
        L.append("## 1. Pedir hoy (urgente)")
        L.append("")
        L.append("| Insumo | Pedir ahora | Unidad | Costo aprox. | Motivo |")
        L.append("|---|---:|---|---:|---|")
        for x in urgente:
            c = x["urgente"] * x["costo"]
            total_costo += c
            L.append(f"| {x['insumo']} | {fmt(x['urgente'])} | {x['unidad']} | ${fmt(c,2)} | "
                     f"cobertura {fmt(x['cobertura'])} d vs {fmt(x['repo'],0)} d de reposicion |")
        L.append("")
    else:
        L.append("## 1. Pedir hoy (urgente)")
        L.append("")
        L.append("Ningun insumo esta en faltante antes del proximo pedido con estos datos.")
        L.append("")
    L.append("## 2. Completar la semana (proximo pedido)")
    L.append("")
    L.append("| Insumo | Pedir esta semana | Unidad | Costo aprox. | Motivo |")
    L.append("|---|---:|---|---:|---|")
    for x in semanal + merma_rows:
        if x["semana"] <= 0.01:
            continue
        c = x["semana"] * x["costo"]
        total_costo += c
        motivo = "merma: comprar solo para los dias que dura" if x in merma_rows else "cubrir la semana"
        L.append(f"| {x['insumo']} | {fmt(x['semana'])} | {x['unidad']} | ${fmt(c,2)} | {motivo} |")
    if not semanal and not merma_rows:
        L.append("| — | — | — | — | nada extra para esta semana |")
    L.append("")
    if ok_rows:
        L.append("## 3. Van sobrados (no pedir todavia)")
        L.append("")
        L.append(", ".join(f"{x['insumo']} ({fmt(x['cobertura'])} dias de cobertura)" for x in ok_rows) + ".")
        L.append("")
    if errores:
        L.append("## Filas con error")
        L.append("")
        L.append("Revisa `consumo_semanal` (debe ser mayor que 0): " + ", ".join(errores) + ".")
        L.append("")
    L.append(f"**Costo estimado del borrador:** ${fmt(total_costo,2)} (solo insumos con `costo_unidad` en el CSV).")
    L.append("")
    L.append("## Pasos")
    L.append("")
    L.append("1. Revisa cantidades y proveedor con tu encargado.")
    L.append("2. Confirma el pedido urgente hoy; el resto cuando corresponda.")
    L.append("3. Despues de recibir la mercaderia, actualiza `en_bodega` en `datos/inventario.csv`.")
    L.append("")
    L.append("> Borrador generado por Tino, el agente de compras de Serenlia. Los numeros salen del CSV; "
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
