# Inventário de projetos-fonte para evolução do OficIA

Data da análise: 2026-12-08
Destino de trabalho: `saparesistemas-png/oficia-piloto`
Branch: `trindia/oficia-piloto-write-check-2026-12-08-2`

## Objetivo

Identificar componentes reaproveitáveis dos repositórios do titular, sem copiar código indiscriminadamente, sem misturar produtos independentes e sem apagar projetos.

## 1. Fontes avaliadas

| Repositório | Evidência observada | Classificação para OficIA |
|---|---|---|
| `HENIZA` | Aplicação React/TypeScript com módulos OficIA, OricIA, PredicIA, GlassIA; serviços de diagnóstico, OBD, OCR, fluxo de serviço, memória do veículo; armazenamento offline-first, outbox e APIs. | **Fonte principal de funcionalidades**. Reaproveitar seletivamente o módulo OficIA, fluxo de serviço, serviços e contratos de dados após revisão de segurança e dependências. |
| `oficia-piloto` | Página de apresentação HTML e README; README cita telas que não aparecem na raiz consultada. | **Base de demonstração**, não base funcional suficiente para o produto. Preservar como piloto e evoluir em branch. |
| `Gest_for` | Aplicação React/TypeScript com visitas, fornecedores, checklists, planos de ação, veículos de oficina e armazenamento local/offline. | **Fonte secundária**. Avaliar apenas componentes de checklist, fornecedores, visita e plano de ação se houver necessidade operacional concreta. Não incorporar o produto inteiro. |
| `sapare-hub` | Serviço Python/FastAPI com conectores de WhatsApp Business e Microsoft Teams, registro de ocorrências e automações. | **Referência de integração**, não importar ainda. Revisar autenticação, configuração, dados e comportamento de fallback antes de qualquer reutilização. |
| `whatsapp-openai-bot` | Estrutura Next.js com dependência OpenAI; README ainda é o texto padrão de projeto Next.js. | **Baixa prioridade**. Não há evidência documental suficiente de integração WhatsApp funcional. |
| `fastapi` | README e estrutura correspondem ao starter oficial de exemplo FastAPI para Vercel. | **Não reaproveitar como produto**; apenas referência de estrutura se a arquitetura backend exigir. |
| `neural-orientation-agent` | Agente de orientação cognitiva com CLI e endpoint de chat. | **Fora do escopo OficIA**. Não incorporar. |
| `Sonora` | Produto independente de estúdio musical, já classificado no portfólio Heniza TECH. | **Manter separado**. Não incorporar ao OficIA. |

## 2. Componentes com maior potencial de reaproveitamento em HENIZA

- `src/components/OficIA.tsx`: interface e orquestração da experiência OficIA.
- `src/services/serviceFlow.ts`: fluxo de atendimento com etapas, evidências e validações.
- `src/services/diagnosisService.ts` e `src/services/faultEngine.ts`: apoio ao diagnóstico; validar precisão, fontes e limites.
- `src/services/obdLive.ts` e `src/components/ObdLivePanel.tsx`: leitura e apresentação de dados OBD, condicionadas ao hardware compatível.
- `src/services/evidenceOcr.ts` e `src/components/MultimodalMediaCapture.tsx`: captura e leitura assistida de evidências.
- `src/services/vehicleMemory.ts` e `src/components/VehicleMemoryPanel.tsx`: histórico técnico por veículo.
- `src/storage/StoragePort.ts`, implementações Dexie/SQLite, `src/db/outbox.ts` e `src/sync`: base para persistência local e sincronização offline-first.
- `api/approval.ts` e `src/services/rentalApproval.ts`: referência para fluxo de aprovação, após revisão de segurança e adequação ao orçamento da oficina.

## 3. Bloqueios de segurança antes de portar código

A inspeção estática encontrou sinais que exigem correção antes de reaproveitar autenticação ou APIs de HENIZA:

- Credencial administrativa de bootstrap definida no código-fonte.
- Segredo de assinatura com caminhos de fallback inadequados para produção.
- Sessão de autenticação mantida no armazenamento do navegador.
- Endpoints de conhecimento e outras APIs precisam de revisão sistemática de autenticação, autorização por oficina e validação de entrada.
- Persistência e aprovação precisam de isolamento por oficina/tenant, trilha de auditoria e controle de acesso.

Não reproduzir credenciais, tokens ou segredos em documentação. Tratar qualquer segredo que tenha sido publicado no histórico do repositório como potencialmente comprometido; planejar rotação e limpeza segura separadamente.

## 4. Arquitetura-alvo recomendada

- OficIA como aplicação operacional autônoma.
- Domínio de oficina: clientes, veículos, recepção, inspeção, diagnóstico assistido, orçamento, aprovação, ordem de serviço, execução e entrega.
- Persistência com suporte offline e sincronização confiável, sem depender de localStorage para dados operacionais sensíveis.
- Backend com autenticação segura e isolamento multi-oficina.
- Integrações desacopladas: WhatsApp, catálogo/fornecedores e leitura OBD.
- Contratos de integração preparados para OricIA (conhecimento) e PredicIA (probabilidade/estatística), ativados posteriormente.

## 5. Ordem de trabalho

1. Mapear os módulos e dependências de HENIZA que serão portados.
2. Ler os arquivos completos selecionados e registrar suas dependências e limites.
3. Definir o modelo de dados e fluxo de ponta a ponta do OficIA.
4. Implementar a estrutura funcional na branch de trabalho, sem tocar em `main`.
5. Executar build, testes e revisão de segurança.
6. Publicar preview e validar antes de qualquer merge ou mudança de produção.

## 6. Limites desta análise

Este inventário é baseado na estrutura de arquivos e inspeção estática de código. Não comprova que todos os recursos funcionem em produção. Não houve exclusão, movimentação, alteração de permissões, deploy ou mudança na branch principal.
