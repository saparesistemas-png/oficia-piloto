# OficIA – Projeto Piloto

**SAPARE SOLUTIONS** | Tecnologia a seu dispor!

Sistema inteligente para oficinas mecânicas com IA (visão, áudio, WhatsApp e orquestração de agentes).

## Como rodar o piloto

1. Abra a pasta `oficia-piloto`
2. Clique duas vezes em **index.html** (ou use um servidor local)
3. Navegue entre as telas pelo menu

### Telas disponíveis

| Arquivo          | Descrição                                      |
|------------------|------------------------------------------------|
| `index.html`     | Portal principal + 6 pilares                   |
| `entrada.html`   | Captura de dados + reconhecimento de placa/IA  |
| `dashboard.html` | Painel de gestão (baias, KPIs, frotas)          |
| `baia.html`      | Estação de trabalho da baia (visão + áudio)    |
| `agentes.html`   | Configuração dos agentes de IA                 |
| `whatsapp.html`  | Simulador de conversa com o cliente            |
| `video.html`     | Apresentação em slides automáticos             |

## Fluxo recomendado para demonstração

1. **index.html** → visão geral
2. **entrada.html** → envie fotos (simula reconhecimento de placa)
3. **dashboard.html** → veja o status das baias
4. Clique na **Baia 02** → abre a estação de trabalho
5. Clique em **Aprovar e Enviar** → vai para o WhatsApp do cliente
6. No WhatsApp, aprove o orçamento

## Observações

- Tudo roda 100% no navegador (HTML + Tailwind CDN + JS)
- Não precisa de backend para o piloto
- Ideal para demonstrações comerciais e testes de fluxo

---
© 2026 SAPARE SOLUTIONS
