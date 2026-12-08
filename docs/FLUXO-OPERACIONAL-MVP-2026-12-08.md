# Blueprint do fluxo operacional mínimo — OficIA

Data: 2026-12-08
Base de referência: `HENIZA/src/services/serviceFlow.ts`, `diagnosisService.ts`, `vehicleMemory.ts`, `storage/StoragePort.ts`.
Branch: `trindia/oficia-piloto-write-check-2026-12-08-2`

## 1. O que já existe na fonte HENIZA

O serviço `serviceFlow.ts` define etapas de entrada, diagnóstico, serviço, conclusão, saída e finalização. Também define evidências fotográficas por etapa, registros de etapa, notas e metadados. O caso guarda placa, chassi, marca, modelo, quilometragem, snapshot do diagnóstico e total do orçamento.

O módulo de diagnóstico aceita descrição e mídias, e possui caminho online e fallback offline. A memória do veículo mantém perfil e eventos técnicos, incluindo códigos e quilometragem. O contrato `StoragePort` separa a aplicação do mecanismo de persistência e prevê casos, fotos, fila de sincronização e histórico do veículo.

## 2. Lacuna funcional prioritária

O fluxo atual não possui uma etapa formal própria para orçamento nem um estado explícito de aprovação do cliente antes do serviço. Embora exista `budgetTotal` e haja módulo separado de aprovação, precisamos integrar os dois em uma jornada única, com registro auditável de versão, itens, valores, decisão e data.

## 3. Fluxo-alvo proposto

1. **Recepção** — oficina, atendente, cliente, veículo, placa/chassi, km, queixa e fotos iniciais.
2. **Inspeção e diagnóstico** — checklist, evidências, scanner/OBD quando disponível, observações e diagnóstico assistido.
3. **Orçamento** — mão de obra, peças, quantidades, preços, descontos, validade e prazo estimado.
4. **Aprovação do cliente** — aprovação, recusa ou pedido de ajuste; guardar quem decidiu, quando e qual versão foi apresentada. Nenhum serviço pago deve avançar sem aprovação registrada, salvo autorização específica documentada.
5. **Execução** — responsável, tarefas, peças utilizadas, apontamentos e evidências antes/depois.
6. **Controle de qualidade** — checklist final, teste, pendências e validação humana.
7. **Entrega** — resumo do serviço, valores finais, km, orientações e confirmação de recebimento.
8. **Histórico** — linha do tempo por veículo e cliente, com acesso limitado à oficina autorizada.

## 4. Regras operacionais

- Orçamento e aprovação devem ser entidades distintas do diagnóstico.
- Alteração de preço ou escopo após aprovação gera nova versão e exige nova decisão do cliente.
- IA produz sugestões explicáveis e identificadas como assistidas; não confirma diagnóstico nem autoriza reparo sozinha.
- O técnico responsável valida os procedimentos e a segurança do serviço.
- Evidências obrigatórias devem ser configuráveis por etapa e tipo de serviço, com justificativa para exceções.
- Operação offline deve identificar dados pendentes de sincronização e evitar duplicidade por chave de idempotência.
- Acesso a cliente, veículo, fotos e ordens deve respeitar o tenant/oficina e o papel do usuário.

## 5. Entidades mínimas a modelar

- Oficina/tenant e usuários/papéis.
- Cliente e consentimentos/contatos necessários.
- Veículo e identificadores.
- Atendimento/ordem de serviço.
- Evidências e checklist.
- Diagnóstico e fontes/nível de confiança.
- Orçamento e versões de orçamento.
- Decisão de aprovação.
- Tarefas/execução e peças/serviços.
- Inspeção final e entrega.
- Eventos de auditoria e fila de sincronização.

## 6. Critérios de aceite do primeiro fluxo

- Criar atendimento e registrar veículo/cliente.
- Registrar queixa e evidências sem perder dados ao recarregar.
- Gerar diagnóstico como sugestão revisável, inclusive com modo de contingência offline claramente sinalizado.
- Montar orçamento itemizado e manter versões.
- Registrar aprovação/recusa com vínculo à versão exata do orçamento.
- Bloquear avanço para execução paga quando não houver aprovação válida.
- Registrar execução, inspeção final e entrega.
- Consultar histórico sem misturar dados de oficinas diferentes.
- Demonstrar o fluxo em celular e em conexão instável.

## 7. Próxima etapa técnica

Antes de portar componentes, mapear as dependências de `OficIA.tsx`, `ServiceFlowPanel.tsx`, `DiagnosisResultFlow.tsx`, `RentalApprovalPanel.tsx`, `serviceFlow.ts`, `diagnosisService.ts`, `vehicleMemory.ts` e `StoragePort`. A implementação deve partir do fluxo-alvo acima, não copiar sem revisão o comportamento atual.
