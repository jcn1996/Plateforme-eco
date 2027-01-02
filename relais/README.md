# Parler à Jarvis : installation (une seule fois, environ 15 minutes, gratuit)

Trois informations à créer, puis à coller dans GitHub. Ne les mettez nulle part ailleurs : ni dans un fichier, ni dans une conversation.

1. **La clé de l'IA.** Sur https://aistudio.google.com/apikey, connectez-vous avec un compte Google, « Créer une clé API », copiez-la. N'activez pas la facturation : sans elle, rien ne peut être facturé.
2. **Le jeton du relais.** Créez un compte gratuit sur https://dash.cloudflare.com/sign-up et validez l'e-mail. Puis https://dash.cloudflare.com/profile/api-tokens → « Create Token » → modèle « Edit Cloudflare Workers » → « Use template ». Choisissez votre compte dans « Account Resources » et « All zones » dans « Zone Resources », puis « Continue to summary », « Create Token », et copiez-le.
3. **Votre code personnel.** Inventez une phrase d'au moins 8 caractères, que vous n'utilisez nulle part ailleurs. Le téléphone la demandera une fois.

Dans le dépôt GitHub : **Settings → Secrets and variables → Actions → New repository secret**, trois fois :

| Nom (exactement) | Valeur |
| --- | --- |
| `GEMINI_API_KEY_JARVIS` | la clé de l'étape 1 (ne touchez pas à `GEMINI_API_KEY`, celle des agents) |
| `CLOUDFLARE_API_TOKEN` | le jeton de l'étape 2 |
| `JARVIS_CODE` | votre code personnel |

Enfin **Actions → « Jarvis (relais de conversation) » → Run workflow**. Quelques minutes après la coche verte, le bouton « 🎙 Parler à Jarvis » apparaît sur l'accueil.

## Claude

Dans Cloudflare : **Workers → votre relais → Settings → Variables and Secrets**, secret `ANTHROPIC_API_KEY` (déjà en place ; les mises à jour du relais n'y touchent pas). Sans lui, Gemini répond et Jarvis le signale.

Claude ne répond qu'aux avis, aux analyses et aux portefeuilles partagés (Haiku), et à « analyse approfondie » (Sonnet) ; Gemini, gratuit, répond au reste.

Le plafond de 0,10 $ par jour se règle dans `relais/wrangler.toml` (`PLAFOND_JOUR`). Pour une seconde protection, fixez aussi une limite de dépense dans la console Claude.

## À savoir

- Avec l'offre gratuite, Google peut utiliser les questions et les réponses pour améliorer ses produits. Ne dictez rien de confidentiel : tout ce que vous dites à voix haute est transcrit par Cloudflare (Workers AI, quota gratuit distinct), ou par Google en secours ; le texte de la question va à Google quand Gemini répond (question simple sur des données publiques), jamais quand il s'agit de vos portefeuilles. Vos portefeuilles ne sont jamais envoyés à Google. Claude n'en reçoit les noms et les poids en % que si vous activez « Partager avec Claude ».
- Quota gratuit de Google atteint : Claude répond à sa place dans la limite du plafond. Si la voix de synthèse est épuisée, celle du téléphone lit la réponse, et Google n'est plus sollicité pour la voix pendant 10 minutes.
- Changer de code ou de clé : modifiez le secret, puis relancez le workflow.
- Modèles et voix : `relais/wrangler.toml`. Modèles Claude et tarifs : `relais/claude.js`.
