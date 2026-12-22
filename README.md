# Copilot Studio y Copilot Cowork conectados a Strategy (MCP)

Demo de un **copiloto financiero** que trabaja con los datos certificados de **Strategy One (Mosaic)**:

- **Agente de Copilot Studio**: responde con paneles visuales interactivos (MCP Apps) o texto breve según la pregunta, aplica la política de control presupuestario, envía informes por correo y registra provisiones y acciones correctoras en Strategy, siempre con confirmación.
- **Plugin de Copilot Cowork**: lleva los mismos datos y skills a Cowork para generar Excel, PowerPoint, Word y correos.

Todos los datos son **ficticios** (grupo "Corvalia", 11 sociedades, 14 países).

---

## 1. Qué se ha hecho

```mermaid
flowchart LR
    U[Usuario financiero] --> CS[Agente de Copilot Studio<br/>skills · conocimiento · workflow]
    U --> CW[Copilot Cowork<br/>plugin + skills]
    CS -- x-api-key --> MCP[MCP Strategy Finanzas<br/>Azure Container Apps]
    CW -- SSO Entra ID --> MCP
    MCP -- API REST --> ST[(Strategy One / Mosaic<br/>cubos certificados)]
    CS --> WF[Workflow Enviar informe<br/>Outlook]
```

| Pieza | Contenido |
|---|---|
| **Datos en Strategy** | 11 cubos certificados (≈37.000 filas, ene-2024 a nov-2026): PyG por unidad, región, país y sociedad; clientes; 420 proyectos y su seguimiento mensual; cuentas por cobrar y por pagar; tesorería diaria; gastos de estructura; plantilla; pipeline comercial. Generador y cargador en [`data/`](data). |
| **Servidor MCP** ([`mcp-server/`](mcp-server)) | Python. Lee los cubos con la API REST de Strategy (mstrio-py), los expone como SQL (DuckDB) y publica 24 herramientas: **las 4 del Mosaic MCP nativo de Strategy** (`get_projects`, `get_models`, `get_semantics`, `query`, mismos nombres y formato), consulta y SQL, 6 resúmenes financieros, **6 paneles MCP Apps** y **4 acciones de escritura** con confirmación. Autenticación por clave de API (Copilot Studio) o token de Entra ID (Cowork). |
| **Paneles** ([`mcp-server/ui/`](mcp-server/ui)) | Resumen del grupo, unidad de negocio (puente de EBITDA), proyectos en riesgo (mapa de burbujas), ficha de proyecto, tesorería y cobros, pipeline. KPIs, gráficas SVG, pestañas y botones que continúan la conversación. |
| **Agente** ([`agent/`](agent)) | Instrucciones con modo mixto (panel / texto breve / documento), 6 skills de negocio y el workflow de correo. |
| **Plugin de Cowork** ([`cowork-plugin/`](cowork-plugin)) | Manifiesto v1.28 con conector MCP (`OAuthPluginVault`) y las mismas 6 skills. |

### ¿Por qué un MCP propio si Strategy tiene MCP nativo?

Strategy publica dos MCP nativos (**Mosaic MCP** para consultas SQL de solo lectura y **Agents MCP** para preguntar a sus agentes). Este repo añade un MCP propio porque:

- aporta **paneles visuales**, **cálculos financieros** alineados con la política (semáforos, puente de EBITDA, erosión de margen) y **acciones de escritura**, que el nativo no tiene;
- algunos entornos (por ejemplo, trials compartidos) no permiten dar de alta las URL de retorno de OAuth de Copilot Studio y Microsoft 365.

Para que el cambio sea transparente, este MCP **replica las herramientas del Mosaic MCP nativo** (mismos nombres, parámetros y formato de respuesta). En producción se puede apuntar el agente al nativo para las consultas y mantener este para paneles y acciones.

---

## 2. Caso de uso

**Protagonista:** controller o director financiero de unidad.

- Pregunta *"¿Cómo vamos este año?"* y recibe un panel con ingresos, EBITDA y semáforo por unidad según la política.
- Pulsa una unidad en rojo y ve el **puente de EBITDA** (volumen, margen de ventas, personal), las regiones y los proyectos que explican la desviación.
- Pide el **informe de cierre** para el CFO y lo **envía por correo** tras revisar el borrador.
- **Registra en Strategy** la provisión de un proyecto con pérdida esperada o una acción correctora con responsable y fecha.
- En **Cowork**, pide la presentación del comité o un Excel de proyectos en riesgo con los mismos datos.

**Prompts de prueba (agente):**

1. ¿Cómo vamos este año? *(panel)*
2. ¿Cuánto EBITDA lleva Defensa y Seguridad? *(texto breve)*
3. ¿Por qué Transporte se desvía tanto en 2026? *(panel de unidad)*
4. Enséñame los proyectos en riesgo y la ficha del que más margen pierde.
5. Registra una acción correctora para Transporte en Latinoamérica: renegociar subcontratas, responsable X, fecha 28/02/2027, impacto 2,5 M€.
6. Prepara la alerta para el CFO y envíamela.

---

## 3. Cómo montarlo en Copilot Studio

### 3.1 Strategy
1. Crea un entorno de Strategy One (vale el trial de Strategy One Standard / Mosaic).
2. Crea un usuario de negocio **no administrador** para el MCP, con acceso al proyecto.
3. Genera y carga los datos ficticios:
   ```powershell
   cd data
   pip install mstrio-py pandas
   python generar_datos.py
   $env:STRATEGY_URL="https://<tu-entorno>.cloud.strategy.com/MicroStrategyLibrary"
   $env:STRATEGY_ADMIN_USER="<admin>"; $env:STRATEGY_ADMIN_PASSWORD="<contraseña>"
   $env:STRATEGY_PROJECT_ID="<id proyecto>"; $env:STRATEGY_FOLDER_ID="<id carpeta>"
   python cargar_cubos_strategy.py   # crea y certifica los 11 cubos
   ```

### 3.2 Servidor MCP en Azure
```powershell
./infra/desplegar-mcp.ps1 -ResourceGroup rg-strategy-mcp -Location northeurope `
  -StrategyUrl <url> -StrategyUser <usuario> -StrategyPassword (Read-Host -AsSecureString) `
  -StrategyProjectId <id> -StrategyFolderId <id>
```
Devuelve `MCP_URL` y `MCP_API_KEY`. Pruebas locales: copia `mcp-server/.env.sample`, `cd mcp-server/ui && npm i && npm run build`, y `python server.py`.

### 3.3 Conector y agente
1. Crea el conector MCP (streamable HTTP + clave de API), su conexión y la referencia:
   ```powershell
   ./infra/crear-conector-mcp.ps1 -EnvironmentId <id entorno> -OrgUrl https://<org>.crm.dynamics.com `
     -BackendHost <host del MCP> -ApiKey <MCP_API_KEY>
   ```
2. En Copilot Studio crea un agente y pega [`agent/instrucciones.txt`](agent/instrucciones.txt).
3. Añade las 6 skills de [`agent/skills/`](agent/skills) (una por habilidad).
4. *Tools → Add tool* → el conector MCP creado. Copilot Studio cachea la lista de herramientas por conector: si cambias el catálogo, crea un conector nuevo.
5. Crea el workflow [`agent/workflow-enviar-informe.json`](agent/workflow-enviar-informe.json) (trigger *Skills*, Office 365 Outlook) y añádelo como herramienta.
6. Sube como conocimiento tu política de control presupuestario, calendario de cierre y glosario de métricas.
7. Prueba en el chat de prueba y **publica**. Los paneles MCP Apps se ven en **Microsoft 365 Copilot** y en el chat de prueba; en Teams las respuestas son de texto.

---

## 4. Ponerlo en producción en Cowork

Cowork **no admite clave de API** en conectores MCP: el plugin usa **inicio de sesión único con Microsoft Entra ID** (`OAuthPluginVault`). Cada usuario entra con su identidad y las escrituras quedan registradas con su nombre. El servidor acepta las dos vías a la vez.

### 4.1 App de Entra que protege el MCP
1. App registration (un solo tenant). Expón el scope `strategy.read` (Application ID URI `api://<client-id>`), token v2.
2. *Expose an API → Add a client application*: preautoriza el almacén de tokens de Microsoft 365 `ab3be6b7-f5df-413d-ac2d-abf1e3fd9c0b`.
3. *Authentication → Web*: redirect `https://teams.microsoft.com/api/platform/v1.0/oAuthConsentRedirect`.

### 4.2 Registro de SSO
1. [Teams Developer Portal](https://dev.teams.microsoft.com/tools) → **Microsoft Entra SSO client ID registration** → *New client registration*: Base URL = URL del MCP, Client ID = el de la app anterior, *My organization only*, *Any Teams app*.
2. Rellena **Scope** con `<Application ID URI>/strategy.read`. Sin él, Cowork muestra *Could not verify connection*.
3. Añade el **Application ID URI** (`api://auth-.../<client-id>`) a los *identifierUris* de la app de Entra.
4. Redespliega el MCP con `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID` y `ENTRA_SSO_APP_ID_URI`.

### 4.3 Paquete y publicación
1. Sustituye en [`cowork-plugin/appPackage/manifest.json`](cowork-plugin/appPackage/manifest.json) `TEAMS_APP_ID` (un GUID), `STRATEGY_MCP_URL` y `STRATEGY_SSO_CONFIG_ID` (el *registration ID*), o usa Agents Toolkit con [`m365agents.yml`](cowork-plugin/m365agents.yml).
2. Comprime `manifest.json`, `color.png`, `outline.png`, `skills/` y `tools/` en la raíz del zip. El esquema v1.28 es estricto: `developer.name` ≤ 32 caracteres y `description.short` ≤ 80.
3. Publica:
   - **Para ti:** Cowork → *Sources & Skills* → *Plugins* → *Upload*.
   - **Para la organización:** Microsoft 365 admin center → *Agents* → *Tools* → *Registry* → *Upload*, y asígnalo.

### 4.4 Para un cliente en producción
- **Strategy del cliente** con SSO de Entra; privilegios *Use Mosaic MCP Server* / *Use Agent MCP Server*; modelos certificados; **security filters** por unidad, sociedad o país.
- **MCP nativo de Strategy** conectado directamente (el administrador añade `https://global.consent.azure-apim.net/redirect/*` y `https://teams.microsoft.com/api/platform/v1.0/oAuthRedirect` como callbacks) y este MCP para paneles y acciones, llamando a Strategy **con la identidad del usuario** en lugar de una cuenta técnica.
- **OAuth por usuario** también en Copilot Studio (sustituye la clave de API).
- **Azure:** ingress privado, API Management o Front Door con WAF, Key Vault con identidad administrada, Application Insights.
- **Escrituras** en tablas de write-back del data warehouse, publicadas por Strategy como modelo certificado.
- **Power Platform:** entornos gestionados Dev/Test/Prod, DLP de conectores, soluciones y pipelines, evaluaciones antes de publicar. **Purview** para auditoría y etiquetas de sensibilidad.

---

## Estructura

```
agent/            instrucciones, skills y workflow de correo
cowork-plugin/    manifiesto, skills, descripción de herramientas y Agents Toolkit
data/             generador de datos ficticios y carga de cubos en Strategy
infra/            despliegue del MCP en Azure y creación del conector de Copilot Studio
mcp-server/       servidor MCP (Python) y panel MCP Apps (ui/)
```

> Demo con fines ilustrativos. No contiene datos reales ni credenciales.

