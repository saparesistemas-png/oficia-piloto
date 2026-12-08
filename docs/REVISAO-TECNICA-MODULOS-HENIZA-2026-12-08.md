# Revisão técnica dos módulos candidatos — OficIA

Data: 2026-12-08
Repositório de trabalho: `saparesistemas-png/oficia-piloto`
Branch: `trindia/oficia-piloto-write-check-2026-12-08-2`
Fonte analisada: repositório `saparesistemas-png/HENIZA`, branch `main`.

## 1. Conclusão executiva

A base funcional mais promissora está no HENIZA, não no piloto HTML. O caminho de menor risco é transformar o piloto em uma aplicação OficIA independente, portando módulos por domínio e mantendo o HENIZA intacto. Não copiar o aplicativo inteiro: a experiência atual mistura gestão geral, módulos de diagnóstico, aprovação para locadoras/seguradoras e funções ainda dependentes de configuração externa.

## 2. O que pode ser reaproveitado

| Módulo | Reuso recomendado | Condição |
|---|---|---|
| `serviceFlow.ts` | Reutilizar conceitos e validações de etapas/evidências. | Refatorar persistência e incluir orçamento/aprovação como etapas formais. |
| `ServiceFlowPanel.tsx` | Reaproveitar partes da interface de recepção, fotos e checklist. | Desacoplar props e serviços; remover dependência do armazenamento legado. |
| `vehicleMemory.ts` | Reutilizar histórico por veículo e recorrência de códigos. | Criar escopo por oficina e política de privacidade/retensão. |
| `StoragePort` + Dexie | Reutilizar como direção arquitetural offline-first. | Testar migrações, sincronização, isolamento por tenant e conflitos. |
| `DiagnosisResultFlow.tsx` | Reaproveitar apresentação de laudo e orçamento sugerido. | Corrigir semântica do botão: confirmação interna do orçamento não é aprovação do cliente. |
| `rentalApproval.ts` / `RentalApprovalPanel.tsx` | Apenas referência de geração/consulta de decisão externa. | O fluxo é voltado a locadora/seguradora; não equivale automaticamente a autorização do consumidor. |
| `OficIA.tsx` | Referência para experiência de diagnóstico multimodal. | Componente acoplado ao estado global, dados de exemplo e vários módulos HENIZA. Não portar integralmente. |

## 3. Lacunas e riscos encontrados no código

### 3.1 Orçamento e autorização do cliente
- `DiagnosisResultFlow.tsx` chama a ação de confirmação e exibe a mensagem “Orçamento aprovado e registrado”. Essa ação é um callback da aplicação; não comprova aceite do cliente.
- `rentalApproval.ts` descreve pedidos para locadora/seguradora. Não assumir que cobre o fluxo jurídico/operacional de aprovação pelo cliente final.
- `ServiceFlowCase` guarda apenas `budgetTotal`, sem entidade de orçamento versionado, itens persistidos, validade ou histórico de alterações.
- `tryAdvance()` valida evidências e diagnóstico, mas não exige aprovação de orçamento para entrar em execução.

### 3.2 Persistência e sincronização
- `serviceFlow.ts` ainda lê e grava cópias no `localStorage`, além de tentar gravar em Dexie/outbox.
- Fotos são serializadas como data URL no objeto de caso e também enviadas à camada local; isso precisa ser revisto para evitar duplicação, consumo de quota e perda em aparelhos modestos.
- `StoragePort` e Dexie são bons pontos de partida, mas a existência da interface não comprova sincronização completa nem resolução de conflitos.

### 3.3 Segurança e multi-oficina
- `onlineSession.ts` guarda token e dados do usuário em `localStorage`; não reutilizar esse mecanismo em produção sem redesenho.
- Todo recurso operacional precisa validar oficina/tenant e papel no servidor, não apenas esconder controles na interface.
- Links de aprovação precisam ser limitados, expirarem, não exporem dados excessivos e registrarem a decisão ligada à versão exata do orçamento.
- A análise anterior também identificou pontos de atenção em credenciais/segredos e proteção de APIs no HENIZA. A autenticação e endpoints devem passar por revisão dedicada antes de qualquer migração.

## 4. Decisão de arquitetura

**Recomendação:** manter o piloto como destino de produto e usar HENIZA como fonte seletiva de componentes e lógica. Criar uma aplicação React/TypeScript enxuta no repositório OficIA, com backend/API próprio e limites claros.

Domínios iniciais:
1. Identidade, oficina e permissões.
2. Clientes e veículos.
3. Atendimentos/ordens.
4. Inspeção e evidências.
5. Diagnóstico assistido.
6. Orçamentos versionados e aprovações.
7. Execução e entrega.
8. Histórico e auditoria.

OricIA e PredicIA devem entrar depois por contratos de integração, sem bloquear o primeiro produto.

## 5. Sequência técnica recomendada

1. Preparar estrutura de aplicação e pipeline de build/teste no repositório OficIA.
2. Implementar domínio e fluxo de recepção/ordem com dados de demonstração isolados.
3. Adicionar persistência local confiável e testes de recuperação após recarga/offline.
4. Implementar orçamento versionado e aprovação do cliente, com bloqueio real no servidor.
5. Adicionar autenticação segura e isolamento multi-oficina antes de dados reais.
6. Integrar diagnóstico assistido e histórico do veículo.
7. Validar experiência móvel, acessibilidade, erros, sincronização e publicação de preview.

## 6. Não fazer nesta fase

- Não copiar autenticação, segredos, APIs ou configurações do HENIZA sem revisão.
- Não incorporar OricIA, PredicIA, Sonora, SimSim ou módulos de gestão de fornecedores sem requisito confirmado.
- Não afirmar que diagnóstico gerado por IA é laudo definitivo.
- Não apagar arquivos nem alterar a branch `main`.
- Não fazer deploy nem alterar domínio nesta etapa.

## 7. Evidência e limite

A revisão foi estática, baseada nos arquivos-fonte consultados. Não foi executado build, teste automatizado ou teste de interface dos repositórios. Os comportamentos em produção ainda precisam ser verificados.
