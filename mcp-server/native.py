"""Herramientas compatibles con el Mosaic MCP nativo de Strategy (mismos nombres, parámetros y formato de respuesta).

get_projects -> get_models -> get_semantics -> query. Los modelos se consultan como "<proyecto>"."<modelo>"
y las columnas con los nombres de Mosaic (minúsculas, entre comillas dobles). Solo lectura.
"""
import re
from mcp.types import ToolAnnotations

RO = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def register(mcp, load, state, md, DESC):
    def meta():
        load()
        return state["meta"]

    def project():
        return next(iter(meta().values()))["proyecto"]

    @mcp.tool(annotations=RO, description="Lists the projects you have access to. Usually the first call, to find where your data lives. (Compatible con Strategy Mosaic MCP.)")
    def get_projects() -> str:
        return f"Available Projects (1):\n\n- {project()}"

    @mcp.tool(annotations=RO, description="Lists the certified models and datasets in a project, with names and descriptions. (Compatible con Strategy Mosaic MCP.)")
    def get_models(project_name: str = "") -> str:
        p = project()
        lines = [f"- Name: `{m['cubo']}` | Type: Other Model | Description: {DESC[t]}" for t, m in meta().items()]
        return f"Available Models under \"{p}\" ({len(lines)}):\n" + "\n".join(lines)

    @mcp.tool(annotations=RO, description="Returns a model's full definition: every attribute and metric with data types. Read it before querying so the SQL uses real column names. (Compatible con Strategy Mosaic MCP.)")
    def get_semantics(project: str, model: str) -> str:
        m = next((x for x in meta().values() if x["cubo"].lower() == model.strip().strip('`"').lower()), None)
        if not m:
            return f"Model '{model}' not found. Call get_models first."
        attrs = [f"- **{c}** ({_t(t)})" for c, t in m["nativas"] if not t.startswith("float")]
        mets = [f"- **{c}** ({_t(t)})" for c, t in m["nativas"] if t.startswith("float")]
        return (f"## Schema: {m['proyecto']}. Table: {m['cubo']}\n### Attributes\n" + "\n".join(attrs) + "\n### Metrics\n" + "\n".join(mets)
                + f'\n\nQuery as "{m["proyecto"]}"."{m["cubo"]}" and wrap column names in double quotes.')

    @mcp.tool(annotations=RO, description='Runs a read-only SQL query against the project\'s models and returns the results. Reference models as "<project>"."<model>" and wrap column names in double quotes. Write and DDL statements are rejected. (Compatible con Strategy Mosaic MCP.)')
    def query(project: str, query: str) -> str:
        if not re.match(r"^\s*(with|select)\b", query, re.I) or re.search(r"\b(insert|update|delete|merge|drop|create|alter|attach|copy|pragma|install|load|export|read_csv|read_parquet)\b", query, re.I):
            return "MOSAIC_SQL_WRITE_REJECTED: only read-only SELECT queries are allowed."
        try:
            cur = load().cursor().execute(query)
            out = md(cur)
            return out
        except Exception as e:
            return f"Query error: {e}"


def _t(t):
    return {"int64": "bigint", "float64": "double", "object": "varchar", "str": "varchar"}.get(t, "timestamp(0)" if t.startswith("datetime") else t)


