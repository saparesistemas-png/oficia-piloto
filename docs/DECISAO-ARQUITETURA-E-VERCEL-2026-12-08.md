# Decisão técnica — base do OficIA e configuração Vercel

**Data da verificação:** 2026-12-08  
**Repositórios e projetos consultados:** `oficia-piloto`, `HENIZA`, projetos Vercel `oficia`, `oficia-piloto` e `heniza`.

## Evidências verificadas

1. O repositório `oficia-piloto`, na branch de trabalho `trindia/oficia-piloto-write-check-2026-12-08-2`, contém `README.md`, `index.html` e documentação em `docs/`. O README descreve seis páginas adicionais (`entrada.html`, `dashboard.html`, `baia.html`, `agentes.html`, `whatsapp.html` e `video.html`), mas esses arquivos não aparecem na raiz consultada da branch.
2. O `index.html` é uma página demonstrativa em HTML com Tailwind via CDN. Não é, isoladamente, o produto operacional descrito no README.
3. O repositório `HENIZA` contém uma aplicação React 19 + TypeScript + Vite, dependências de Dexie e Express, estrutura de componentes/serviços/armazenamento/sincronização e configuração Vercel orientada a Vite (`vite build`, saída `dist`).
4. O projeto Vercel `heniza` está configurado como Vite e seu histórico recente de produção aponta para o repositório GitHub `saparesistemas-png/HENIZA`, branch `main`.
5. Os projetos Vercel separados `oficia` e `oficia-piloto` aparecem configurados com framework `fastapi`; ambos têm implantação de produção em estado `READY`. O projeto `oficia-piloto` também tem proteção SSO habilitada para todos os endereços de implantação, exceto domínios personalizados.
6. A consulta dos detalhes das implantações de `oficia` e `oficia-piloto` não apresentou metadados de vínculo Git. Portanto, não há evidência suficiente nesta verificação para afirmar que esses projetos estejam publicando o código React/Vite de `HENIZA`.

## Decisão recomendada

- Tratar `HENIZA` como a fonte atual de lógica e componentes operacionais do OficIA, fazendo extração seletiva e revisão de segurança.
- Tratar `oficia-piloto` como demonstração/protótipo visual, não como base funcional principal.
- Manter `oficia` e `oficia-piloto` sem alterações até confirmar a origem do código, a finalidade de cada projeto e a configuração de build.
- Não mudar framework, repositório conectado, domínio, variáveis de ambiente ou destino de produção sem uma revisão específica e autorização.
- Desenvolver e testar primeiro em branch isolada. Não mesclar em `main` nem publicar em produção nesta etapa.

## Próxima etapa técnica

Inspecionar os pontos de entrada e os módulos de recepção/fluxo/armazenamento em `HENIZA`; selecionar um primeiro fluxo pequeno e isolado para o OficIA. Antes de usar dados reais, estabelecer autenticação segura, isolamento por oficina e política de armazenamento/sincronização. A persistência local pode servir a um protótipo com dados fictícios, mas não substitui segurança e backend multiusuário de produção.

## Limitações desta verificação

Esta análise foi estática e baseada nas listagens/configurações retornadas pelo GitHub e Vercel. Não foram executados build, testes automatizados, testes de interface, nem validação funcional ponta a ponta. Estado `READY` na Vercel confirma que a implantação foi concluída, não que todos os fluxos do produto estejam funcionando.
