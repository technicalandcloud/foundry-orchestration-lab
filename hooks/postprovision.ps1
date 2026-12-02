# Writes the Foundry project values to .env (other lines are kept).
$endpoint = azd env get-value FOUNDRY_PROJECT_ENDPOINT
$model = azd env get-value FOUNDRY_MODEL
$lines = @()
if (Test-Path .env) {
    $lines = Get-Content .env | Where-Object { $_ -notmatch '^(MODEL_PROVIDER|FOUNDRY_PROJECT_ENDPOINT|FOUNDRY_MODEL)=' }
}
$lines += "MODEL_PROVIDER=foundry"
$lines += "FOUNDRY_PROJECT_ENDPOINT=$endpoint"
$lines += "FOUNDRY_MODEL=$model"
Set-Content -Path .env -Value $lines -Encoding utf8
Write-Host "✅ .env updated: MODEL_PROVIDER=foundry, project $endpoint"
