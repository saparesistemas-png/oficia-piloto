# OficIA — Piloto Caraguatatuba

Fonte do piloto publicado em https://oficia-six.vercel.app (projeto Vercel `oficia`, time HENIZA).

Estrutura (espelha a produção):
- `src/api/index.py` — backend FastAPI (SapareHub): diagnóstico `/api/diagnostico`, `/health`, webhooks
- `src/public/index.html` — tela do piloto
- `src/vercel.json` — rotas/build na Vercel (root directory: `src`)
- `src/requirements.txt` — dependências Python

Diagnóstico: regra local de custo (teto R$ 800, env `TETO_FINANCEIRO_PILOTO`) + análise técnica via Gemini free tier
(modelo `gemini-3.5-flash-lite`, env `GEMINI_MODEL`; chave em `GEMINI_API_KEY` nas env vars da Vercel — nunca no código).
