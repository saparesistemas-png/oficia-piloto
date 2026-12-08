# OficIA — Diagnóstico inicial do repositório

Data: 2026-12-08
Repositório: saparesistemas-png/oficia-piloto
Branch de trabalho: trindia/oficia-piloto-write-check-2026-12-08-2

## 1. Estado observado

- O repositório contém `index.html` e `README.md`.
- O `index.html` apresenta a página inicial do OficIA com seis pilares e links para outras telas.
- O README descreve sete telas: `index.html`, `entrada.html`, `dashboard.html`, `baia.html`, `agentes.html`, `whatsapp.html` e `video.html`.
- Na listagem da raiz consultada em 2026-12-08, apenas `index.html` e `README.md` foram encontrados. Os outros seis arquivos descritos no README não estão presentes nessa raiz.
- O README declara que o piloto roda inteiramente no navegador, sem backend.
- O HTML usa Tailwind via CDN e contém conteúdo de apresentação. A presença de uma interface não comprova que reconhecimento de placas, diagnóstico por IA, WhatsApp ou operação em tempo real estejam implementados.

## 2. Riscos e lacunas a validar

1. Links para páginas que não existem no repositório.
2. Funcionalidades anunciadas como automáticas ou inteligentes sem integração demonstrada.
3. Ausência aparente de backend, persistência e autenticação neste piloto.
4. Ausência de testes automatizados e de critérios de aceite documentados.
5. Necessidade de validar responsividade, acessibilidade e comportamento em dispositivos móveis.

## 3. Direção do produto

OficIA deve ser desenvolvido primeiro como auxiliar operacional inteligente para oficinas, com fluxo funcional independente. A arquitetura deve permitir futura integração com OricIA (base de conhecimento) e PredicIA (probabilidade e estatística), sem exigir que esses módulos estejam ativos no primeiro lançamento.

## 4. Sequência proposta

### Etapa 1 — Inventário e confiabilidade
- Mapear todos os arquivos, rotas, dependências e integrações existentes.
- Distinguir funcionalidades reais, simulações e itens planejados.
- Corrigir links quebrados e alinhar a documentação ao produto real.
- Definir um fluxo operacional mínimo demonstrável.

### Etapa 2 — Fluxo operacional mínimo
- Cadastro/recepção do veículo e cliente.
- Registro de queixa e inspeção com evidências.
- Ordem de serviço e encaminhamento para execução.
- Orçamento com itens, valores e aprovação explícita do cliente.
- Histórico e acompanhamento do status.

### Etapa 3 — Segurança e dados
- Definir persistência e backend adequados antes de armazenar dados reais.
- Implementar autenticação e isolamento por oficina/empresa.
- Proteger dados pessoais e registros de veículos.
- Não armazenar credenciais ou segredos no código-fonte.

### Etapa 4 — Inteligência e integrações
- Adicionar IA como apoio, com resultados identificados como sugestões e validação humana.
- Integrar WhatsApp apenas com provedor/API autorizados.
- Preparar contratos de integração com OricIA e PredicIA, sem acoplamento prematuro.

### Etapa 5 — Qualidade e lançamento
- Testes funcionais, segurança, acessibilidade e mobile.
- Monitoramento, backups e documentação operacional.
- Piloto controlado com oficinas antes da expansão.

## 5. Regra de execução

Trabalhar em branches, preservar a versão existente e revisar cada mudança antes de integrar à branch principal. Não excluir projetos ou funcionalidades sem inventário, backup e autorização específica.

## 6. Próxima ação técnica

Inspecionar o HTML e os caminhos referenciados, mapear a estrutura efetiva do projeto e definir o primeiro fluxo funcional com base no que já existe. Este diagnóstico não afirma que as funcionalidades anunciadas já estejam implementadas.
