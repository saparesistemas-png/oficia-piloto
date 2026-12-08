# Integração OficIA Recepção → HENIZA ServiceFlow

Data: 2026-12-08  
Branch: `trindia/oficia-piloto-write-check-2026-12-08-2`

## Implementado nesta etapa

A recepção agora oferece a ação **Pacote HENIZA** em cada atendimento. Ela exporta JSON com envelope versionado (`schemaVersion: heniza-service-flow/1`) e um objeto `case` alinhado ao tipo `ServiceFlowCase` de `HENIZA/src/services/serviceFlow.ts`.

Mapeamento:
- `id` mantém o identificador da OS criado na recepção.
- `plate`, `make`, `model` e `km → odometerKm`.
- `currentStage = entrada`.
- `stages.entrada` inicia com fotos vazias e observações.
- Queixa do cliente é preservada em `stages.entrada.notes`.
- Cliente, telefone, ano, combustível e condição de entrada ficam em `stages.entrada.meta`, sem alterar o contrato principal do ServiceFlow.
- `createdAt` e `updatedAt` preservam a data de abertura.

## Compatibilidade e limites

O formato foi conferido contra os tipos e a implementação atuais do HENIZA:
- `ServiceFlowCase` e `StageRecord` em `src/services/serviceFlow.ts`.
- Persistência local e outbox `CASE_UPSERT` em `src/db/outbox.ts`.
- O HENIZA atualmente não expõe um importador para receber este pacote diretamente. Portanto, esta entrega cria uma ponte de dados exportável; não afirma sincronização automática entre os dois projetos.
- O fluxo HENIZA exige evidências fotográficas validadas em cada etapa. O pacote inicia a OS em `entrada` sem fotos; a equipe deverá completar as evidências no fluxo antes de avançar.
- O modelo atual não tem campos de primeira classe para cliente/telefone/ano/combustível; esses dados são preservados em `meta` na etapa de entrada para não quebrar o contrato existente.
- Não foram copiados tokens, autenticação, APIs ou segredos do HENIZA.

## Próximo passo técnico

Criar no HENIZA um importador explícito e validado para `heniza-service-flow/1`, que:
1. valide versão e campos obrigatórios;
2. preserve o ID da OS e rejeite duplicidade/conflito;
3. grave o caso pela camada existente de persistência/outbox (não por escrita direta no localStorage);
4. mantenha `meta` da recepção;
5. não permita avançar etapas sem as fotos validadas exigidas pelo ServiceFlow.

A implementação do importador exige alteração no repositório HENIZA. Esta etapa permaneceu isolada no repositório OficIA, sem alterar a branch principal nem a produção do HENIZA.

## Verificação

O código da recepção foi relido após o commit e contém o botão e o mapeador de exportação. Não foi executado teste de navegador, build ou importação real no HENIZA.
