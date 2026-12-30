#!/usr/bin/env python3
"""Aciertos - tablero de prevision vs realidad (para que el cliente vea si el modelo sirve).

Lee datos/pronosticos.csv (lo llena el agente cuando hace el pronostico y cuando llega el dato real)
y escribe resultados/aciertos.md con:
  - tabla por pronostico: predicho, rango, lo que estimo el dueno, real, error, si acerto dentro del rango
  - resumen: % de aciertos dentro del rango, error promedio del modelo y del dueno (corazonada)

Columnas del CSV:
  id, fecha_pronostico, periodo, item, metrica, predicho, rango_inf, rango_sup, estimacion_duena, real

Reglas de honestidad:
  - El pronostico se anota ANTES de que pase el periodo (fecha_pronostico <= inicio del periodo).
  - Si real esta vacio, el pronostico queda pendiente: no cuenta como acierto todavia.
  - Con 1 semana no se afirma nada; con 4-8 semanas ya se ve el patron.

Uso:
  python herramientas/aciertos.py
  python herramientas/aciertos.py --datos datos/pronosticos.csv --salida resultados/aciertos.md
"""
from __future__ import annotations

import argparse
import csv
import datetime
import math
import pathlib
import sys


def num(v):
    try:
        s = str(v or "").strip().replace(",", ".")
        if s == "":
            return None
        x = float(s)
        return x if math.isfinite(x) else None
    except ValueError:
        return None


def fmt(v, dec=1):
    if v is None:
        return "—"
    if dec == 0:
        return f"{v:,.0f}"
    return f"{v:,.{dec}f}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Tablero de prevision vs realidad")
    ap.add_argument("--datos", default="datos/pronosticos.csv")
    ap.add_argument("--salida", default="resultados/aciertos.md")
    a = ap.parse_args()
    ruta = pathlib.Path(a.datos)
    if not ruta.exists():
        print(f"No encuentro {ruta}. Crea el archivo con las columnas del encabezado.", file=sys.stderr)
        return 1
    with ruta.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    pend, evalr = [], []
    for r in rows:
        if not (r.get("item") or "").strip():
            continue
        pred = num(r.get("predicho"))
        real = num(r.get("real"))
        inf = num(r.get("rango_inf"))
        sup = num(r.get("rango_sup"))
        est = num(r.get("estimacion_duena"))
        item = dict(id=(r.get("id") or "").strip(), fecha=(r.get("fecha_pronostico") or "").strip(),
                    periodo=(r.get("periodo") or "").strip(), item=(r.get("item") or "").strip(),
                    metrica=(r.get("metrica") or "").strip(), pred=pred, inf=inf, sup=sup, est=est, real=real)
        if real is None or pred is None:
            pend.append(item)
            continue
        err = abs(pred - real)
        err_pct = (err / abs(real) * 100.0) if real else None
        hit = (inf is not None and sup is not None and inf <= real <= sup)
        err_est = abs(est - real) if est is not None else None
        item.update(err=err, err_pct=err_pct, hit=hit, err_est=err_est)
        evalr.append(item)

    L = []
    L.append("# Previsión vs realidad — ¿el modelo achunta?")
    L.append("")
    L.append(f"Actualizado el {datetime.date.today().isoformat()} con `{ruta.name}`.")
    L.append("")
    if evalr:
        hits = sum(1 for x in evalr if x["hit"])
        mape = [x["err_pct"] for x in evalr if x["err_pct"] is not None]
        ests = [x["err_est"] for x in evalr if x["err_est"] is not None]
        mape_est = []
        for x in evalr:
            if x["est"] is not None and x["real"]:
                mape_est.append(abs(x["est"] - x["real"]) / abs(x["real"]) * 100.0)
        L.append("## Resumen")
        L.append("")
        L.append(f"- Pronósticos cerrados (ya pasó el periodo): **{len(evalr)}**")
        L.append(f"- Acertó dentro del rango: **{hits} de {len(evalr)}** ({hits/len(evalr)*100:.0f}%)")
        if mape:
            L.append(f"- Error promedio del modelo: **{sum(mape)/len(mape):.1f}%**")
        if mape_est:
            L.append(f"- Error promedio de la corazonada del dueño: **{sum(mape_est)/len(mape_est):.1f}%**")
            if mape and sum(mape) < sum(mape_est):
                L.append("- Lectura: por ahora el modelo se equivoca **menos** que la corazonada.")
            elif mape:
                L.append("- Lectura: por ahora la corazonada se equivoca **menos** que el modelo; todavía no conviene confiar en el modelo solo.")
        if len(evalr) < 4:
            L.append("- Ojo: con 1 a 3 semanas es anécdota; con 4 a 8 semanas ya se ve el patrón.")
        L.append("")
        L.append("## Tabla")
        L.append("")
        L.append("| Periodo | Ítem | Métrica | Dijo el modelo | Rango | Dijo el dueño | Real | Error | ¿Acertó? |")
        L.append("|---|---|---|---:|---|---:|---:|---:|---|")
        for x in evalr:
            rng = f"{fmt(x['inf'])}–{fmt(x['sup'])}" if x["inf"] is not None and x["sup"] is not None else "—"
            L.append(f"| {x['periodo']} | {x['item']} | {x['metrica']} | {fmt(x['pred'])} | {rng} | {fmt(x['est'])} | "
                     f"{fmt(x['real'])} | {fmt(x['err'])} ({fmt(x['err_pct'])}%) | {'Sí' if x['hit'] else 'No'} |")
        L.append("")
    else:
        L.append("Todavía no hay pronósticos con resultado real. Cuando pase la primera semana, se completa la columna `real` y aparece la tabla.")
        L.append("")
    if pend:
        L.append("## Pendientes (el periodo todavía no cerró)")
        L.append("")
        L.append("| Periodo | Ítem | Métrica | Dijo el modelo | Rango | Dijo el dueño |")
        L.append("|---|---|---|---:|---|---:|")
        for x in pend:
            rng = f"{fmt(x['inf'])}–{fmt(x['sup'])}" if x["inf"] is not None and x["sup"] is not None else "—"
            L.append(f"| {x['periodo']} | {x['item']} | {x['metrica']} | {fmt(x['pred'])} | {rng} | {fmt(x['est'])} |")
        L.append("")
    L.append("> El pronóstico se anota antes de que pase el periodo; el resultado real se completa después, sin tocarlo. "
              "Así cualquiera puede ver si el modelo sirve. Si no achunta, se dice.")
    L.append("")
    texto = "\n".join(L)
    salida = pathlib.Path(a.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
