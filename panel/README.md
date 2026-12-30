# serenlia-panel · MCP para el panel lateral

Interfaz de dos vías para Serenlia: **el chat a la izquierda y un navegador a la derecha** con la aplicación del cliente ya cargada (formularios, gráficos, reportes, tablas). El agente pinta en ese panel con este MCP y el usuario le responde desde el panel.

- **Panel:** `http://127.0.0.1:8765/` (abrilo en el panel de navegador de OpenChamber, o en cualquier navegador).
- **MCP:** `panel_mcp.py` (stdio, JSON-RPC 2.0, solo biblioteca estándar de Python 3). Levanta el servidor HTTP y el MCP en el mismo proceso.

## Tools

| Tool | Qué hace |
|---|---|
| `panel_mostrar {titulo, html}` | Muestra HTML en el panel (tarjetas, tablas, reportes). |
| `panel_formulario {titulo, campos[], boton?}` | Formulario con campos texto/numero/fecha/opcion/textarea; el usuario envía y las respuestas quedan para el agente. |
| `panel_grafico {titulo, etiquetas[], series[], unidad?}` | Gráfico de barras simple (varias series). |
| `panel_respuestas {}` | Devuelve las respuestas enviadas por el usuario. |
| `panel_estado {}` | Qué hay mostrado y cuántas respuestas llegaron. |
| `panel_tema {primario?, acento?, fondo?, tinta?, tarjeta?}` | Cambia los colores del panel (la plataforma del cliente, no OpenChamber) y persiste. |
| `panel_limpiar {}` | Limpia el panel. |

## Cómo se conecta (config de OpenCode / OpenChamber)

En `~/.config/opencode/opencode.json` (o en la config del proyecto), dentro de `mcp`:

```json
"serenlia-panel": {
  "type": "local",
  "command": ["python", "C:\\Users\\usuario\\Desktop\\Atlas\\OBRA\\Leo\\Leo-GTD\\Accionable\\Activos\\Serenlia\\panel-mcp\\panel_mcp.py"],
  "enabled": true
}
```

Después, en OpenChamber: abrí el panel de navegador (o una pestaña) en `http://127.0.0.1:8765/`. El agente que tenga la tool `panel_*` disponible (por ejemplo los agentes de Serenlia en `.opencode/agents/`) la usa para mostrar y el usuario responde en el panel.

## Relación con Playwright

Playwright sigue siendo la herramienta para navegar sitios de terceros y hacer pruebas de punta a punta. Este MCP es el **puente propio** entre el chat y la vista del cliente: no simula clics, expone datos y formularios directo al panel y devuelve las respuestas de forma estructurada.

## Variables

- `PANEL_PORT` (por defecto `8765`). Si el puerto ya está ocupado, el MCP sigue funcionando y usa la instancia que ya está sirviendo el panel.
