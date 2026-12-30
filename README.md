# Serenlia · Kit para instalar tu agente vos mismo

Este repositorio trae **tres agentes de entrada** para un restaurante, listos para OpenCode / OpenChamber, con sus herramientas de cálculo y datos de ejemplo:

| Agente | Rol | Archivo | Herramienta | Datos que usa |
|---|---|---|---|---|
| **Vera** | Inventario | `.opencode/agents/vera.md` | `herramientas/inventario.py` | `datos/inventario.csv` |
| **Tino** | Compras | `.opencode/agents/tino.md` | `herramientas/pedidos.py` | `datos/inventario.csv` |
| **Rita** | Producción | `.opencode/agents/rita.md` | `herramientas/produccion.py` | `datos/platos.csv` |

Los tres trabajan igual: **el agente calcula y prepara; tu encargado revisa, decide y aprueba**. No reemplazan a nadie de tu equipo.

Los números siempre salen de tus archivos CSV. Si falta un dato, el agente lo pide: no lo inventa.

---

## Antes de empezar: qué necesitás

- Una computadora con **OpenCode** o **OpenChamber** instalado.
- Una **API key propia** de un proveedor de modelos (ver paso 2). La calidad del modelo cambia la calidad de las respuestas.
- 10 minutos y los datos básicos de tu restaurante.

---

## Los pasos, en orden

### 1. Instalá OpenCode (o OpenChamber)

- **OpenCode** (terminal): descargalo desde https://opencode.ai o instalalo con `npm install -g opencode-ai`.
- **OpenChamber** (interfaz gráfica): descargalo desde https://openchamber.ai.

### 2. Conectá tu API key

Abrí OpenCode en una terminal y escribí:

```text
/connect
```

Elegí un proveedor y pegá tu key. Después elegí el modelo:

```text
/models
```

**Qué proveedor usar (recomendación de Serenlia):**

- **DeepSeek** (recomendado): creá tu key en https://platform.deepseek.com y cargá saldo. Es barato y da buena calidad para estas tareas. Modelo sugerido: la familia `deepseek-chat` / `deepseek-reasoner`.
- **OpenRouter** (https://openrouter.ai): tiene modelos gratuitos y pagos; sirve para probar. Los gratuitos suelen tener límites y pueden equivocarse más.
- **Google AI Studio** (https://aistudio.google.com/apikey): key gratuita con límites; los modelos Gemini andan bien.
- **En OpenChamber:** Configuración → Proveedores → conectá el mismo proveedor; después abrí esta carpeta como proyecto.

> Usá **tu propia key**. No compartas la key de otra persona ni la de Serenlia: cada uno paga su consumo y puede revocarla cuando quiera.

### 3. Descargá este kit y abrí la carpeta

Opción A (sin git): botón verde **Code → Download ZIP**, descomprimí la carpeta.

Opción B (con git):

```bash
git clone https://github.com/FranzSavant/serenlia-agentes.git
```

Abrí OpenCode dentro de esa carpeta:

```bash
cd serenlia-agentes
opencode
```

(En OpenChamber: abrí la carpeta como proyecto.)

### 4. Cargá tus datos

Hay dos plantillas. **Los archivos ya traen un ejemplo simulado: reemplazalo por tus datos.**

#### Si te tocó Vera (Inventario) o Tino (Compras): `datos/inventario.csv`

Abrilo con Excel, Google Sheets o un editor de texto. Una fila por insumo:

| Columna | Qué poner |
|---|---|
| `insumo` | Nombre del producto (ej.: Carne de res) |
| `unidad` | lb, unidad, galón, kg… |
| `consumo_semanal` | Cuánto usás por semana, en promedio |
| `en_bodega` | Cuánto tenés hoy en bodega |
| `dias_reposicion` | Cuántos días tarda tu proveedor desde que pedís hasta que llega |
| `vida_util_dias` | Cuántos días dura el insumo antes de echarse a perder |
| `costo_unidad` | Cuánto cuesta una unidad (opcional; sirve para estimar el costo del pedido) |

Ejemplo de una fila:

```csv
Carne de res,lb,600,120,3,5,4.00
```

#### Si te tocó Rita (Producción): `datos/platos.csv`

| Columna | Qué poner |
|---|---|
| `plato` | Nombre del plato |
| `ventas_semana` | Cuántos platos vendés por semana |
| `insumo_principal` | El insumo que más usa ese plato |
| `cantidad_por_plato` | Cuánto de ese insumo lleva una porción |
| `unidad` | lb, unidad, kg… |

Ejemplo de una fila:

```csv
Carne asada,300,Carne de res,0.60,lb
```

### 5. Hablale a tu agente

Con OpenCode abierto en la carpeta, elegí el agente en la lista de agentes (o escribí `@vera`, `@tino`, `@rita`):

- **Vera:** "Armá mi plan de 30 días."
- **Tino:** "Armá el borrador del pedido de la semana."
- **Rita:** "Armá el plan de producción de la semana."

El agente corre su herramienta (Python, sin instalar nada extra) y te responde con lo importante. Además deja el resultado en `resultados/`:

- `resultados/plan-30-dias.md` (Vera)
- `resultados/pedido-semana.md` (Tino)
- `resultados/produccion-semana.md` (Rita)

Para hacerlo a mano, sin agente:

```bash
python herramientas/inventario.py
python herramientas/pedidos.py
python herramientas/produccion.py
```

### Panel al lado del chat (interfaz de dos vías)

El kit trae el MCP `serenlia-panel` (configurado en `opencode.json` de esta carpeta). Levanta un panel web en **http://127.0.0.1:8765/** que se abre en el **panel de navegador de OpenChamber** (botón del globo, arriba a la derecha; o "Move panel to → right" si querés fijarlo a la derecha). El agente pinta ahí el formulario de datos y los gráficos, y las respuestas que enviás en el panel le vuelven al agente.

- Si el panel no carga: pedile al agente que muestre algo en el panel (eso arranca el MCP) y recargá la página.
- Tools del agente: `panel_mostrar`, `panel_formulario`, `panel_grafico`, `panel_respuestas`, `panel_estado`, `panel_tema`, `panel_limpiar` (detalle en `panel/README.md`).
- **El panel es la plataforma que se puede personalizar** (colores con `panel_tema`, tipo de reporte mensual, disposición); OpenChamber es el chat y no se modifica (su tema se cambia en Configuración → Apariencia).

### Previsión vs realidad: ¿cómo sé si funciona?

El agente anota su pronóstico **antes** de que pase el periodo en `datos/pronosticos.csv` (cuánto se va a vender, cuánto va a faltar, cuánto pedir), con un rango y, si vos lo dijiste, tu propia estimación. Cuando pasa la semana, completa el dato real y corre `python herramientas/aciertos.py`: el tablero `resultados/aciertos.md` muestra dijo el modelo, dijo el dueño, pasó de verdad, error y si acertó dentro del rango. Con 1 a 3 semanas es anécdota; con 4 a 8 semanas ya se ve el patrón. Si el modelo se equivoca más que tu corazonada, el tablero lo dice.

**La prueba de 8 semanas:** cargá tus datos, dejá que el agente anote sus pronósticos cada semana y compará con lo real. A las 8 semanas vos mismo ves si te sirve. Si no, lo desinstalás; si sí, escribinos por WhatsApp para implementarlo con tu historial completo, reportes por WhatsApp y tareas programadas.

### 6. Mantenelo al día

- Cada semana actualizá `consumo_semanal`, `en_bodega` (y `ventas_semana` si es Rita) y volvé a pedirle al agente.
- Si querés un reporte diario, pedile a OpenCode una tarea programada que corra el comando de tu agente cada mañana; o corré el script vos mismo.
- Si querés que sea un reporte por WhatsApp o un agente con más permisos, eso ya es la **instalación con Serenlia** (diagnóstico + implementación).

---

## Qué calcula cada herramienta

- `cobertura_dias = en_bodega / (consumo_semanal / 7)`
- `faltante = max(0, dias_reposicion - cobertura_dias) * consumo_diario`
- `compra_urgente = faltante * (1 + margen)` (margen por defecto: 15%)
- `merma = max(0, cobertura_dias - vida_util_dias) * consumo_diario`
- Rita: `preparar_dia = techo((ventas_semana / 7) * (1 + colchón))`, colchón por defecto 10%; necesidad de insumo = `ventas_semana * cantidad_por_plato`.

Los scripts son Python 3 y usan solo la biblioteca estándar. Se pueden leer y adaptar.

## Permisos

Los archivos de `.opencode/agents/` vienen con permisos acotados: el agente puede leer la carpeta y correr **solo** su herramienta de Python. No tiene escritura, web ni shell libre. Si tu versión de OpenCode pide otro formato de permisos, mirá el ejemplo de tu instalación y mantené la misma idea: solo lectura + su herramienta.

## ¿Te trabaste?

Si querés, escribinos por WhatsApp o respondé el mensaje con el que te llegó este kit y te damos una mano. También podemos **instalarlo nosotros** (diagnóstico + implementación) si preferís no tocar nada.

---

*Serenlia · agentes de IA a medida · gente y agentes trabajando juntos.*
