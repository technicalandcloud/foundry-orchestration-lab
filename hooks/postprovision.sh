#!/bin/sh
# Writes the Foundry project values to .env (other lines are kept).
set -e
ENDPOINT=$(azd env get-value FOUNDRY_PROJECT_ENDPOINT)
MODEL=$(azd env get-value FOUNDRY_MODEL)
touch .env
grep -v -E '^(MODEL_PROVIDER|FOUNDRY_PROJECT_ENDPOINT|FOUNDRY_MODEL)=' .env > .env.tmp || true
{
  cat .env.tmp
  echo "MODEL_PROVIDER=foundry"
  echo "FOUNDRY_PROJECT_ENDPOINT=$ENDPOINT"
  echo "FOUNDRY_MODEL=$MODEL"
} > .env
rm -f .env.tmp
echo "✅ .env updated: MODEL_PROVIDER=foundry, project $ENDPOINT"
