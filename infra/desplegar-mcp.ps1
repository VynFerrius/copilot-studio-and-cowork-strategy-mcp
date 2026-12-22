param(
    [Parameter(Mandatory)][string]$ResourceGroup,
    [Parameter(Mandatory)][string]$Location,
    [Parameter(Mandatory)][string]$StrategyUrl,
    [Parameter(Mandatory)][string]$StrategyUser,
    [Parameter(Mandatory)][securestring]$StrategyPassword,
    [Parameter(Mandatory)][string]$StrategyProjectId,
    [Parameter(Mandatory)][string]$StrategyFolderId,
    [string]$AppName = "strategy-finanzas-mcp",
    [string]$EntraTenantId = "",
    [string]$EntraClientId = "",
    [string]$EntraSsoAppIdUri = ""
)
# Despliega el servidor MCP en Azure Container Apps (build en Azure Container Registry, sin Docker local).
# Imprime la URL del MCP y la clave de API para el conector de Copilot Studio.
$ErrorActionPreference = "Stop"
$root = Join-Path $PSScriptRoot "..\mcp-server"
$apiKey = -join ((48..57) + (97..122) | Get-Random -Count 40 | ForEach-Object { [char]$_ })
$pw = [Net.NetworkCredential]::new("", $StrategyPassword).Password

az group create -n $ResourceGroup -l $Location -o none
$acr = ($AppName -replace '[^a-z0-9]', '') + (Get-Random -Maximum 9999)
az acr create -n $acr -g $ResourceGroup -l $Location --sku Basic --admin-enabled true -o none
az acr build -r $acr -t "${AppName}:latest" $root --no-logs -o none
az containerapp env create -n "$AppName-env" -g $ResourceGroup -l $Location --logs-destination none -o none
$acrPw = az acr credential show -n $acr --query "passwords[0].value" -o tsv
$fqdn = az containerapp create -n $AppName -g $ResourceGroup --environment "$AppName-env" `
    --image "$acr.azurecr.io/${AppName}:latest" --registry-server "$acr.azurecr.io" --registry-username $acr --registry-password $acrPw `
    --ingress external --target-port 8000 --min-replicas 1 --max-replicas 2 --cpu 1 --memory 2Gi `
    --secrets "strategy-pw=$pw" "mcp-key=$apiKey" `
    --env-vars STRATEGY_URL=$StrategyUrl STRATEGY_USER=$StrategyUser STRATEGY_PASSWORD=secretref:strategy-pw `
        STRATEGY_PROJECT_ID=$StrategyProjectId STRATEGY_FOLDER_ID=$StrategyFolderId MCP_API_KEY=secretref:mcp-key `
        ENTRA_TENANT_ID=$EntraTenantId ENTRA_CLIENT_ID=$EntraClientId ENTRA_SSO_APP_ID_URI=$EntraSsoAppIdUri ENTRA_SCOPE=strategy.read `
    --query properties.configuration.ingress.fqdn -o tsv
az containerapp update -n $AppName -g $ResourceGroup --set-env-vars "PUBLIC_MCP_URL=https://$fqdn/mcp" -o none
Write-Host "MCP_URL=https://$fqdn/mcp"
Write-Host "MCP_API_KEY=$apiKey   (guárdala: es la clave del conector de Copilot Studio)"
