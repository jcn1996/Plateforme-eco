#!/usr/bin/env bash
# Installe le relais sur Cloudflare (appelé par .github/workflows/jarvis-relais.yml). N'affiche aucun secret.
set -euo pipefail
cd "$(dirname "$0")"
API=https://api.cloudflare.com/client/v4
cf() { curl -sS -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H "Content-Type: application/json" "$@"; }

comptes=$(cf "$API/accounts")
CLOUDFLARE_ACCOUNT_ID=$(jq -r '.result[0].id // empty' <<<"$comptes")
[ -n "$CLOUDFLARE_ACCOUNT_ID" ] || { echo "Cloudflare refuse le jeton : recréez-le avec le modèle « Edit Cloudflare Workers »."; exit 1; }
export CLOUDFLARE_ACCOUNT_ID
echo "::add-mask::$CLOUDFLARE_ACCOUNT_ID"

# Un compte neuf n'a pas encore d'adresse workers.dev : on la crée
sous=$(cf "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/workers/subdomain" | jq -r '.result.subdomain // empty')
if [ -z "$sous" ]; then
  nom="jarvis-$(openssl rand -hex 4)"
  sous=$(cf -X PUT "$API/accounts/$CLOUDFLARE_ACCOUNT_ID/workers/subdomain" --data "{\"subdomain\":\"$nom\"}" | jq -r '.result.subdomain // empty')
  [ -n "$sous" ] || { echo "Adresse workers.dev impossible à créer : ouvrez une fois la page « Workers & Pages » sur Cloudflare, puis relancez."; exit 1; }
fi

npm ci --ignore-scripts --no-audit --no-fund
npx --yes wrangler@4 deploy # ne touche pas au secret ANTHROPIC_API_KEY, posé à la main dans Cloudflare
jq -n '{GEMINI_API_KEY: env.GEMINI_API_KEY, JARVIS_CODE: env.JARVIS_CODE}' | npx --yes wrangler@4 secret bulk

url="https://jarvis-relais.$sous.workers.dev"
for essai in $(seq 12); do
  [ "$(curl -s -m 10 "$url/sante" | jq -r '.pret' 2>/dev/null)" = true ] && { pret=1; break; }
  sleep 10
done
[ -n "${pret:-}" ] || { echo "Le relais est installé mais ne répond pas encore : relancez dans quelques minutes."; exit 1; }
jq -n --arg url "$url" '{url: $url}' > ../config/jarvis_relais.json
echo "Relais prêt."
