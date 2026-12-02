# Écrit les valeurs du projet Foundry dans .env (les autres lignes sont conservées).
$endpoint = azd env get-value FOUNDRY_PROJECT_ENDPOINT
$modele = azd env get-value FOUNDRY_MODEL
$lignes = @()
if (Test-Path .env) {
    $lignes = Get-Content .env | Where-Object { $_ -notmatch '^(MODEL_PROVIDER|FOUNDRY_PROJECT_ENDPOINT|FOUNDRY_MODEL)=' }
}
$lignes += "MODEL_PROVIDER=foundry"
$lignes += "FOUNDRY_PROJECT_ENDPOINT=$endpoint"
$lignes += "FOUNDRY_MODEL=$modele"
Set-Content -Path .env -Value $lignes -Encoding utf8
Write-Host "✅ .env mis à jour : MODEL_PROVIDER=foundry, projet $endpoint"
