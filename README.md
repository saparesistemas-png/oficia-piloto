# OficIA — Piloto Caraguatatuba

Fonte do piloto publicado em https://oficia-six.vercel.app (projeto Vercel `oficia`, time HENIZA).

Estrutura (espelha a produção):
- `src/api/index.py` — backend FastAPI (SapareHub): diagnóstico `/api/diagnostico`, `/health`, webhooks
- `src/public/index.html` — tela do piloto
- `src/vercel.json` — rotas/build na Vercel (root directory: `src`)
- `src/requirements.txt` — dependências Python

Diagnóstico: regra local de custo (teto R$ 800, env `TETO_FINANCEIRO_PILOTO`) + análise técnica via Gemini free tier
(modelo `gemini-3.5-flash-lite`, env `GEMINI_MODEL`; chave em `GEMINI_API_KEY` nas env vars da Vercel — nunca no código).

Foto do scanner: o front comprime a foto (máx. 1600px, JPEG) e envia em base64;
o backend usa a visão do mesmo Gemini para extrair o(s) código(s) DTC da tela
antes do diagnóstico. Sem código legível, retorna erro claro pedindo foto mais
nítida ou código manual.

Auth do piloto: a mesma senha da tela é validada no servidor
(`POST /api/auth/login`, hash SHA-256 em `OFICIA_PILOT_PASSWORD_HASH`) e emite
token de sessão assinado (`OFICIA_SESSION_SECRET`, validade
`OFICIA_SESSION_TTL_DAYS`, padrão 30 dias). `/api/diagnostico` exige
`Authorization: Bearer <token>` quando as duas env vars estão configuradas;
sem elas, mantém o comportamento legado aberto. Rotas internas usam
`SAPARE_API_KEY` (sem valor padrão no código).
