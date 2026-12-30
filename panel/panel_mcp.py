#!/usr/bin/env python3
"""serenlia-panel - MCP local que pinta cosas en un panel web al lado del chat.

El chat (OpenChamber / OpenCode) llama a las tools de este MCP y un navegador
abierto en http://127.0.0.1:8765/ muestra al instante lo que el agente quiere
ensenar: HTML, formularios que devuelven respuestas al agente y graficos simples.

Tools:
  panel_mostrar     {titulo, html}                     -> muestra HTML en el panel
  panel_formulario  {titulo, campos:[...], boton?}     -> formulario interactivo; las respuestas vuelven por panel_respuestas
  panel_grafico     {titulo, etiquetas[], series[], unidad?} -> grafico de barras simple
  panel_respuestas  {}                                  -> respuestas enviadas por el usuario en el panel
  panel_estado      {}                                  -> que hay mostrado ahora
  panel_limpiar     {}                                  -> limpia el panel

Uso (lo levanta OpenChamber como MCP local por stdio):
  python panel_mcp.py
y abrir en el navegador: http://127.0.0.1:8765/
Solo usa la biblioteca estandar de Python 3.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = int(os.environ.get("PANEL_PORT", "8765"))
LOCK = threading.Lock()
STATE = {
    "kind": "empty",
    "titulo": "Panel de Serenlia",
    "html": "",
    "fields": [],
    "boton": "Enviar",
    "chart": None,
    "respuestas": [],
    "tema": {},
    "v": 0,
}

PANEL_PAGE = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Serenlia · Panel</title>
<style>
  :root{--paper:#f3efe4;--card:#fbf9f2;--ink:#12201b;--muted:#5e6a61;--line:#d7d0bf;--green:#1f5f4b;--lime:#c9ff5e;--red:#a8422c;
    --serif:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;--sans:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;--mono:ui-monospace,"Cascadia Mono",Consolas,monospace}
  *{box-sizing:border-box} body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);line-height:1.5}
  header{display:flex;align-items:center;justify-content:space-between;padding:12px 20px;border-bottom:1.5px solid var(--ink);background:var(--paper);position:sticky;top:0;z-index:5}
  header .b{font-family:var(--serif);font-weight:700;font-size:20px} header .b i{font-style:normal;color:var(--green)}
  header .s{font-family:var(--mono);font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
  main{max-width:900px;margin:0 auto;padding:22px 20px 60px}
  h1{font-family:var(--serif);font-weight:600;font-size:clamp(26px,4vw,38px);line-height:1.06;margin:0 0 16px;letter-spacing:-.015em}
  .vacio{font-family:var(--mono);font-size:13px;color:var(--muted);border:1.5px dashed var(--line);padding:26px;text-align:center}
  .card{background:var(--card);border:1.5px solid var(--ink);box-shadow:6px 7px 0 var(--ink);padding:22px 22px 24px}
  form .f{margin-bottom:14px} form label{display:block;font-family:var(--mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-bottom:5px}
  form input,form textarea,form select{width:100%;padding:11px 12px;border:1.5px solid var(--ink);background:var(--paper);font:16px/1.3 var(--sans);color:var(--ink)}
  form textarea{min-height:80px} .help{font-size:13px;line-height:1.35;color:var(--muted);margin:2px 0 6px} form .chips{display:flex;flex-wrap:wrap;gap:8px}
  form .chip{display:inline-flex;align-items:center;gap:7px;border:1.5px solid var(--ink);padding:8px 13px;cursor:pointer;background:var(--paper);font-size:15px}
  form .chip input{width:auto;margin:0}
  button{font-family:var(--mono);font-size:13px;letter-spacing:.05em;text-transform:uppercase;padding:14px 20px;border:1.5px solid var(--ink);background:var(--ink);color:var(--paper);cursor:pointer}
  button:hover{transform:translateY(-1px)} .ok{font-family:var(--mono);font-size:12px;color:var(--green);margin-top:12px}
  table{width:100%;border-collapse:collapse;margin-top:6px} th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);font-size:15px} th{font-family:var(--mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
  .num{text-align:right;font-family:var(--mono)}
  .chart{display:flex;align-items:flex-end;gap:14px;height:280px;padding-top:20px;overflow-x:auto}
  .col{display:flex;flex-direction:column;align-items:center;gap:8px;min-width:54px;flex:1}
  .bars{display:flex;align-items:flex-end;gap:4px;height:220px}
  .bar{width:22px;background:var(--green);border:1.5px solid var(--ink);min-height:2px;position:relative}
  .bar.b{background:var(--lime)} .bar.c{background:#f2c94c}
  .lab{font-family:var(--mono);font-size:10px;color:var(--muted);text-align:center;word-break:break-word}
  .val{font-family:var(--mono);font-size:11px;font-weight:700}
  .legend{display:flex;gap:16px;flex-wrap:wrap;font-family:var(--mono);font-size:11px;color:var(--muted);margin-bottom:8px}
  .legend i{display:inline-block;width:10px;height:10px;margin-right:5px;border:1px solid var(--ink);vertical-align:middle}
  .live{font-family:var(--mono);font-size:10px;color:var(--green);letter-spacing:.08em}
</style></head><body>
<header><div class="b">Serenlia<i>.</i></div><div class="s"><span class="live" id="live">conectado</span> · panel</div></header>
<main><h1 id="titulo">Panel</h1><div id="cont"></div></main>
<script>
let last = -1, busy = false;
function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function render(st){
  document.getElementById('titulo').textContent = st.titulo || 'Panel';
  const c = document.getElementById('cont');
  if (st.kind === 'empty') { c.innerHTML = '<div class="vacio">Esperando que el agente muestre algo…</div>'; return; }
  if (st.kind === 'html') { c.innerHTML = '<div class="card">' + st.html + '</div>'; return; }
  if (st.kind === 'form') {
    const sent = st.respuestas && st.respuestas.length && st.respuestas[st.respuestas.length - 1]._estado === 'enviado' && st._form_sent;
    let h = '<form id="pf" class="card">';
    (st.fields || []).forEach(f => {
      h += '<div class="f"><label>' + esc(f.etiqueta || f.id) + '</label>';
      if (f.ayuda) h += '<div class="help">' + esc(f.ayuda) + '</div>';
      if (f.tipo === 'opcion') {
        h += '<div class="chips">' + (f.opciones || []).map((o, i) => '<label class="chip"><input type="radio" name="' + esc(f.id) + '" value="' + esc(o) + '"' + (i === 0 ? ' checked' : '') + '>' + esc(o) + '</label>').join('') + '</div>';
      } else if (f.tipo === 'textarea') {
        h += '<textarea name="' + esc(f.id) + '" placeholder="' + esc(f.placeholder || '') + '"></textarea>';
      } else {
        h += '<input name="' + esc(f.id) + '" type="' + esc(f.tipo || 'texto') + '" placeholder="' + esc(f.placeholder || '') + '"' + (f.tipo === 'numero' ? ' step="any"' : '') + '>';
      }
      h += '</div>';
    });
    h += '<button type="submit">' + esc(st.boton || 'Enviar') + '</button><div class="ok" id="sentmsg"></div></form>';
    c.innerHTML = h;
    const f = document.getElementById('pf');
    if (f) f.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const fd = new FormData(f); const values = {};
      for (const [k, v] of fd.entries()) values[k] = v;
      const r = await fetch('/enviar', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(values)});
      if (r.ok) { document.getElementById('sentmsg').textContent = 'Enviado ✓ — el agente ya recibio tus respuestas.'; f.querySelector('button').disabled = true; }
    });
    return;
  }
  if (st.kind === 'chart' && st.chart) {
    const ch = st.chart; const labels = ch.etiquetas || []; const series = ch.series || [];
    const max = Math.max(1, ...series.flatMap(s => (s.valores || []).map(v => Number(v) || 0)));
    const colors = ['var(--green)', 'var(--lime)', '#f2c94c'];
    let h = '<div class="card">';
    if (series.length > 1) h += '<div class="legend">' + series.map((s, i) => '<span><i style="background:' + colors[i % 3] + '"></i>' + esc(s.nombre) + '</span>').join('') + '</div>';
    h += '<div class="chart">' + labels.map((lb, i) => {
      let bars = series.map((s, si) => {
        const v = Number((s.valores || [])[i]) || 0; const pct = Math.round(v / max * 100);
        return '<div class="bar ' + (si === 1 ? 'b' : (si === 2 ? 'c' : '')) + '" style="height:' + pct + '%" title="' + esc(s.nombre) + ': ' + v + '"></div>';
      }).join('');
      const vals = series.map(s => (Number((s.valores || [])[i]) || 0)).join(' / ');
      return '<div class="col"><div class="val">' + esc(vals) + '</div><div class="bars">' + bars + '</div><div class="lab">' + esc(lb) + '</div></div>';
    }).join('') + '</div>' + (ch.unidad ? '<div class="legend" style="margin-top:8px">Unidad: ' + esc(ch.unidad) + '</div>' : '') + '</div>';
    c.innerHTML = h; return;
  }
}
async function poll(){
  if (busy) return;
  try {
    const r = await fetch('/state?ts=' + Date.now()); const st = await r.json();
    document.getElementById('live').textContent = 'conectado';
    if (st.tema) {
      const map = {primario: '--green', acento: '--lime', fondo: '--paper', tinta: '--ink', tarjeta: '--card'};
      Object.keys(map).forEach(k => { if (st.tema[k]) document.documentElement.style.setProperty(map[k], st.tema[k]); });
    }
    if (st.v !== last) { last = st.v; render(st); }
  } catch (e) { document.getElementById('live').textContent = 'sin conexion'; }
}
poll(); setInterval(poll, 1000);
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, PANEL_PAGE, "text/html; charset=utf-8")
        elif path == "/state":
            with LOCK:
                body = json.dumps(STATE, ensure_ascii=False)
            self._send(200, body, "application/json; charset=utf-8")
        elif path == "/ping":
            self._send(200, json.dumps({"ok": True}), "application/json")
        else:
            self._send(404, "no", "text/plain")

    def do_POST(self):
        if self.path.split("?")[0] != "/enviar":
            self._send(404, "no", "text/plain")
            return
        n = int(self.headers.get("Content-Length") or 0)
        try:
            values = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception:
            values = {}
        with LOCK:
            STATE["respuestas"].append(values)
            STATE["v"] += 1
        self._send(200, json.dumps({"ok": True}), "application/json")


def start_http():
    try:
        srv = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        return None  # ya hay una instancia sirviendo el panel
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


# ---------------------------- MCP (JSON-RPC por stdio) ----------------------------
TOOLS = [
    {
        "name": "panel_mostrar",
        "description": "Muestra HTML en el panel lateral del navegador (http://127.0.0.1:8765/). Usalo para tablas, tarjetas, reportes o cualquier vista del agente.",
        "inputSchema": {"type": "object", "properties": {
            "titulo": {"type": "string", "description": "Titulo de la vista"},
            "html": {"type": "string", "description": "HTML interno a mostrar (sin html/body)"}
        }, "required": ["titulo", "html"]}
    },
    {
        "name": "panel_formulario",
        "description": "Muestra un formulario en el panel; cuando el usuario lo envia, las respuestas quedan disponibles en panel_respuestas.",
        "inputSchema": {"type": "object", "properties": {
            "titulo": {"type": "string"},
            "campos": {"type": "array", "items": {"type": "object", "properties": {
                "id": {"type": "string"}, "etiqueta": {"type": "string"},
                "tipo": {"type": "string", "enum": ["texto", "numero", "fecha", "opcion", "textarea"]},
                "opciones": {"type": "array", "items": {"type": "string"}},
                "placeholder": {"type": "string"},
                "ayuda": {"type": "string", "description": "Por que se pide este dato y que gana la persona (se muestra debajo de la etiqueta)"}
            }, "required": ["id", "etiqueta", "tipo"]}},
            "boton": {"type": "string"}
        }, "required": ["titulo", "campos"]}
    },
    {
        "name": "panel_grafico",
        "description": "Muestra un grafico de barras simple en el panel (varias series opcionales).",
        "inputSchema": {"type": "object", "properties": {
            "titulo": {"type": "string"},
            "etiquetas": {"type": "array", "items": {"type": "string"}},
            "series": {"type": "array", "items": {"type": "object", "properties": {
                "nombre": {"type": "string"}, "valores": {"type": "array", "items": {"type": "number"}}
            }, "required": ["nombre", "valores"]}},
            "unidad": {"type": "string"}
        }, "required": ["titulo", "etiquetas", "series"]}
    },
    {
        "name": "panel_respuestas",
        "description": "Devuelve las respuestas que el usuario envio desde el formulario del panel.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "panel_estado",
        "description": "Dice que hay mostrado ahora en el panel y cuantas respuestas recibio.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "panel_tema",
        "description": "Cambia los colores del panel (la plataforma del cliente, no OpenChamber): primario, acento, fondo, tinta, tarjeta. Persiste hasta nuevo aviso.",
        "inputSchema": {"type": "object", "properties": {
            "primario": {"type": "string", "description": "Color principal (hex), ej. #1f5f4b"},
            "acento": {"type": "string", "description": "Color de acento (hex), ej. #c9ff5e"},
            "fondo": {"type": "string", "description": "Color de fondo (hex)"},
            "tinta": {"type": "string", "description": "Color de texto (hex)"},
            "tarjeta": {"type": "string", "description": "Color de tarjetas (hex)"}
        }}
    },
    {
        "name": "panel_limpiar",
        "description": "Limpia el panel.",
        "inputSchema": {"type": "object", "properties": {}}
    },
]


def tool_call(name, args):
    args = args or {}
    with LOCK:
        if name == "panel_mostrar":
            STATE.update(kind="html", titulo=args.get("titulo", "Panel"), html=args.get("html", ""), v=STATE["v"] + 1)
            return {"content": [{"type": "text", "text": f"Mostrado en el panel: {STATE['titulo']}. URL: http://{HOST}:{PORT}/"}]}
        if name == "panel_formulario":
            STATE.update(kind="form", titulo=args.get("titulo", "Formulario"), fields=args.get("campos", []),
                         boton=args.get("boton", "Enviar"), v=STATE["v"] + 1)
            return {"content": [{"type": "text", "text": f"Formulario mostrado en el panel ({len(STATE['fields'])} campos). Cuando el usuario lo envie, leelo con panel_respuestas."}]}
        if name == "panel_grafico":
            STATE.update(kind="chart", titulo=args.get("titulo", "Grafico"),
                         chart={"etiquetas": args.get("etiquetas", []), "series": args.get("series", []), "unidad": args.get("unidad", "")},
                         v=STATE["v"] + 1)
            return {"content": [{"type": "text", "text": f"Grafico mostrado en el panel: {STATE['titulo']}."}]}
        if name == "panel_respuestas":
            return {"content": [{"type": "text", "text": json.dumps(STATE["respuestas"], ensure_ascii=False)}]}
        if name == "panel_estado":
            st = {"kind": STATE["kind"], "titulo": STATE["titulo"], "respuestas": len(STATE["respuestas"])}
            return {"content": [{"type": "text", "text": json.dumps(st, ensure_ascii=False)}]}
        if name == "panel_tema":
            tema = STATE.setdefault("tema", {})
            for k in ("primario", "acento", "fondo", "tinta", "tarjeta"):
                if args.get(k):
                    tema[k] = str(args[k])
            STATE["v"] = STATE["v"] + 1
            return {"content": [{"type": "text", "text": "Tema del panel actualizado: " + json.dumps(tema, ensure_ascii=False)}]}
        if name == "panel_limpiar":
            STATE.update(kind="empty", titulo="Panel de Serenlia", html="", fields=[], chart=None, respuestas=[], v=STATE["v"] + 1)
            return {"content": [{"type": "text", "text": "Panel limpio."}]}
    return {"content": [{"type": "text", "text": f"Tool desconocida: {name}"}], "isError": True}


def mcp_loop():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        mid = msg.get("id")
        method = msg.get("method")
        if mid is None:
            continue  # notificacion
        if method == "initialize":
            result = {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2024-11-05"),
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "serenlia-panel", "version": "0.1.0"}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            p = msg.get("params") or {}
            result = tool_call(p.get("name"), p.get("arguments"))
        elif method == "ping":
            result = {}
        else:
            out = {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "metodo no soportado: " + str(method)}}
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()
            continue
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": result}, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    start_http()
    mcp_loop()
