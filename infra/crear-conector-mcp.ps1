param(
    [Parameter(Mandatory)][string]$EnvironmentId,
    [Parameter(Mandatory)][string]$OrgUrl,
    [Parameter(Mandatory)][string]$BackendHost,
    [string]$Nombre = "Strategy Finanzas (MCP demo)",
    [string]$ReferenceName = "new_strategyfinanzasmcp",
    [Parameter(Mandatory)][string]$ApiKey
)
# Crea el conector personalizado MCP (streamable HTTP + clave de API), su conexion y la referencia de conexion.
$ErrorActionPreference = "Stop"
$apiKey = $ApiKey

$tok = az account get-access-token --resource https://service.powerapps.com/ --query accessToken -o tsv
if ($LASTEXITCODE -ne 0 -or -not $tok) { throw "Sin token de Power Apps." }
$H = @{ Authorization = "Bearer $tok" }
$base = "https://api.powerapps.com/providers/Microsoft.PowerApps/apis"
$filtro = "api-version=2016-11-01&`$filter=environment eq '$EnvironmentId'"

$spec = [ordered]@{
    swagger = "2.0"
    info = [ordered]@{ title = $Nombre; description = "Servidor MCP de solo lectura sobre los cubos certificados de Strategy (PyG, proyectos, tesoreria y cobros; datos ficticios)."; version = "1.0.0" }
    host = $BackendHost
    basePath = "/"
    schemes = @("https")
    consumes = @("application/json")
    produces = @("application/json")
    paths = [ordered]@{
        "/mcp" = [ordered]@{
            post = [ordered]@{
                summary = "Strategy Finanzas MCP"
                description = "Consultas de solo lectura a Strategy: PyG vs presupuesto, proyectos en riesgo, tesoreria y cuentas por cobrar."
                operationId = "InvokeMCP"
                "x-ms-agentic-protocol" = "mcp-streamable-1.0"
                responses = [ordered]@{ "200" = @{ description = "Success" } }
            }
        }
    }
    securityDefinitions = [ordered]@{ api_key = [ordered]@{ type = "apiKey"; in = "header"; name = "x-api-key" } }
    security = @(@{ api_key = @() })
}
$parametros = @{
    api_key = @{ type = "securestring"; uiDefinition = @{ displayName = "Clave de API"; description = "Clave del servidor MCP de Strategy"; tooltip = "Clave de API"; constraints = @{ tabIndex = 2; clearText = $false; required = "true" } } }
}
$props = @{
    description = "Servidor MCP de solo lectura sobre Strategy (datos financieros ficticios)."
    iconBrandColor = "#FA6E1E"; capabilities = @(); environment = @{ name = $EnvironmentId }
    backendService = @{ serviceUrl = "https://$BackendHost/" }
    openApiDefinition = $spec; connectionParameters = $parametros
}
function Send([string]$Method, [string]$Url, $Body) {
    $json = $Body | ConvertTo-Json -Depth 40
    Invoke-RestMethod $Url -Method $Method -Headers $H -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($json))
}

$existente = (Invoke-RestMethod "$base`?$filtro" -Headers $H).value | Where-Object { $_.properties.displayName -eq $Nombre } | Select-Object -First 1
if ($existente) {
    $api = $existente.name
    Send Patch "$base/$api`?$filtro" @{ properties = $props } | Out-Null
    Write-Host "Conector actualizado: $api"
} else {
    $api = (Send Post "$base`?$filtro" @{ properties = $props + @{ displayName = $Nombre } }).name
    Write-Host "Conector creado: $api"
}

$conexiones = (Invoke-RestMethod "$base/$api/connections?$filtro" -Headers $H).value
$conexion = $conexiones | Where-Object { $_.properties.displayName -eq $Nombre } | Select-Object -First 1
$conexionId = if ($conexion) { $conexion.name } else { [guid]::NewGuid().ToString("N") }
$r = Send Put "$base/$api/connections/$conexionId`?$filtro" @{ properties = @{
    displayName = $Nombre
    environment = @{ id = "/providers/Microsoft.PowerApps/environments/$EnvironmentId"; name = $EnvironmentId }
    connectionParameters = @{ api_key = $apiKey } } }
$estado = $r.properties.statuses[0].status
Write-Host "Conexion $($r.name): $estado"
if ($estado -ne "Connected") { throw "La conexion no esta en estado Connected." }

$dvTok = az account get-access-token --resource $OrgUrl --query accessToken -o tsv
$DH = @{ Authorization = "Bearer $dvTok"; Accept = "application/json"; "OData-Version" = "4.0" }
$dv = "$OrgUrl/api/data/v9.2"
$cr = (Invoke-RestMethod "$dv/connectionreferences?`$select=connectionreferenceid&`$filter=connectionreferencelogicalname eq '$ReferenceName'" -Headers $DH).value | Select-Object -First 1
$body = @{ connectionreferencedisplayname = $Nombre; connectorid = "/providers/Microsoft.PowerApps/apis/$api"; connectionid = $r.name } | ConvertTo-Json
if ($cr) {
    Invoke-RestMethod "$dv/connectionreferences($($cr.connectionreferenceid))" -Method Patch -Headers $DH -ContentType "application/json" -Body $body | Out-Null
} else {
    $body = @{ connectionreferencelogicalname = $ReferenceName; connectionreferencedisplayname = $Nombre; connectorid = "/providers/Microsoft.PowerApps/apis/$api"; connectionid = $r.name } | ConvertTo-Json
    Invoke-RestMethod "$dv/connectionreferences" -Method Post -Headers $DH -ContentType "application/json" -Body $body | Out-Null
}
Write-Host "CONNECTOR_API=$api"
Write-Host "CONNECTION_ID=$($r.name)"
Write-Host "CONNECTION_REFERENCE=$ReferenceName"

