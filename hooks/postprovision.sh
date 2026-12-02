#!/bin/sh
# Écrit les valeurs du projet Foundry dans .env (les autres lignes sont conservées).
set -e
ENDPOINT=$(azd env get-value FOUNDRY_PROJECT_ENDPOINT)
MODELE=$(azd env get-value FOUNDRY_MODEL)
touch .env
grep -v -E '^(MODEL_PROVIDER|FOUNDRY_PROJECT_ENDPOINT|FOUNDRY_MODEL)=' .env > .env.tmp || true
{
  cat .env.tmp
  echo "MODEL_PROVIDER=foundry"
  echo "FOUNDRY_PROJECT_ENDPOINT=$ENDPOINT"
  echo "FOUNDRY_MODEL=$MODELE"
} > .env
rm -f .env.tmp
echo "✅ .env mis à jour : MODEL_PROVIDER=foundry, projet $ENDPOINT"
