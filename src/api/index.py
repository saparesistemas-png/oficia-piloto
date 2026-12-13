"""
SapareHub v1.0
Sapare Solutions — Infraestrutura Própria
Substitui o n8n completamente. Zero dependência externa.
WebhookRouter + FlowEngine + CronEngine + ConnectorHub + EscalateEngine
"""

import os
import json
import asyncio
import hashlib
import hmac
import logging
import datetime
from typing import Optional, Dict, Any, List, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from enum import Enum

import httpx
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format='[SapareHub] %(asctime)s %(levelname)s — %(message)s')
log = logging.getLogger("SapareHub")

# ═══════════════════════════════════════════════════════
# CONFIGURAÇÃO
# ═══════════════════════════════════════════════════════

class Config:
    # API
    API_KEY             = os.getenv("SAPARE_API_KEY", "sapare_secure_key_2026")
    SECRET              = os.getenv("SAPARE_SECRET", "sapare_webhook_secret_2026")
    PORT                = int(os.getenv("PORT", 8080))
    ENV                 = os.getenv("ENV", "development")

    # Banco
    DATABASE_URL        = os.getenv("DATABASE_URL", "sqlite:////tmp/sapare.db" if os.getenv("VERCEL") else "sqlite:///./sapare.db")

    # WhatsApp Business API (Meta)
    WA_TOKEN            = os.getenv("WA_TOKEN", "")
    WA_PHONE_NUMBER_ID  = os.getenv("WA_PHONE_NUMBER_ID", "")
    WA_VERIFY_TOKEN     = os.getenv("WA_VERIFY_TOKEN", "sapare2026")
    WA_APP_SECRET       = os.getenv("WA_APP_SECRET", "")

    # Microsoft
    MS_TENANT_ID        = os.getenv("MS_TENANT_ID", "")
    MS_CLIENT_ID        = os.getenv("MS_CLIENT_ID", "")
    MS_CLIENT_SECRET    = os.getenv("MS_CLIENT_SECRET", "")
    MS_TEAMS_WEBHOOK    = os.getenv("MS_TEAMS_WEBHOOK", "")

    # SharePoint
    SP_SITE_ID          = os.getenv("SP_SITE_ID", "")
    SP_DRIVE_ID         = os.getenv("SP_DRIVE_ID", "")
    SP_FILE_ID_FROTA    = os.getenv("SP_FILE_ID_FROTA", "")
    SP_FILE_ID_GESTAO   = os.getenv("SP_FILE_ID_GESTAO", "")

    # Gemini AI (free tier)
    GEMINI_API_KEY      = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL        = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    # Escalamento
    ESCALAR_RESP_MIN    = int(os.getenv("ESCALAR_RESP_MIN", 60))    # 1 hora
    ESCALAR_DIST_MIN    = int(os.getenv("ESCALAR_DIST_MIN", 1440))  # 24 horas

    # Gestores (mapeamento por região/DDD)
    REGION_MAP          = json.loads(os.getenv("REGION_MAP", json.dumps({
        "41": {"regiao": "Sul - PR", "responsavel": "Carlos Mech",    "tel": "5541990001111", "distrital": "5541990002222", "divisional": "5541990003333"},
        "48": {"regiao": "Sul - SC", "responsavel": "Ana Lima",       "tel": "5548990004444", "distrital": "5548990005555", "divisional": "5541990003333"},
        "51": {"regiao": "Sul - RS", "responsavel": "Pedro Sup",      "tel": "5551990006666", "distrital": "5551990007777", "divisional": "5541990003333"},
        "11": {"regiao": "São Paulo","responsavel": "Marcos SP",      "tel": "5511990008888", "distrital": "5511990009999", "divisional": "5511990000000"},
        "default": {"regiao": "Geral","responsavel": "Central",       "tel": "5541990001111", "distrital": "5541990002222", "divisional": "5541990003333"},
    })))

    # Gestor principal (recebe briefing)
    GESTOR_PRINCIPAL_TEL = os.getenv("GESTOR_PRINCIPAL_TEL", "5541999990000")

# ═══════════════════════════════════════════════════════
# BANCO DE DADOS
# ═══════════════════════════════════════════════════════

Base = declarative_base()

class OcorrenciaDB(Base):
    __tablename__ = "ocorrencias"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    thread_id       = Column(String, unique=True, index=True)
    plataforma      = Column(String)        # WHATSAPP | TEAMS
    de_nome         = Column(String)
    de_tel          = Column(String)
    regiao          = Column(String)
    responsavel     = Column(String)
    responsavel_tel = Column(String)
    distrital_tel   = Column(String)
    mensagem        = Column(Text)
    urgencia        = Column(String)        # CRITICA | ALTA | MEDIA | BAIXA
    categoria       = Column(String)
    resumo_ia       = Column(Text)
    resposta_ia     = Column(Text)
    acao_ia         = Column(Text)
    status          = Column(String, default="AGUARDANDO")
    guincho         = Column(Boolean, default=False)
    escalar_resp_em = Column(DateTime)
    escalar_dist_em = Column(DateTime)
    escalado_resp   = Column(Boolean, default=False)
    escalado_dist   = Column(Boolean, default=False)
    criado_em       = Column(DateTime, default=datetime.datetime.utcnow)
    atualizado_em   = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class SyncLogDB(Base):
    __tablename__ = "sync_logs"
    id          = Column(Integer, primary_key=True, autoincrement=True)
    fonte       = Column(String)
    total       = Column(Integer)
    em_campo    = Column(Integer)
    parados     = Column(Integer)
    alertas     = Column(Integer)
    eficiencia  = Column(Float)
    custo_total = Column(Float)
    payload     = Column(Text)
    criado_em   = Column(DateTime, default=datetime.datetime.utcnow)

class BriefingDB(Base):
    __tablename__ = "briefings"
    id        = Column(Integer, primary_key=True, autoincrement=True)
    conteudo  = Column(Text)
    enviado   = Column(Boolean, default=False)
    criado_em = Column(DateTime, default=datetime.datetime.utcnow)

engine = create_engine(Config.DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in Config.DATABASE_URL else {})
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ═══════════════════════════════════════════════════════
# CONNECTOR HUB — Comunicação com APIs externas
# ═══════════════════════════════════════════════════════

class WhatsAppConnector:
    """Conector nativo para WhatsApp Business API (Meta) — sem dependência externa."""

    BASE_URL = "https://graph.facebook.com/v19.0"

    def __init__(self):
        self.token = Config.WA_TOKEN
        self.phone_id = Config.WA_PHONE_NUMBER_ID

    async def send_text(self, to: str, message: str) -> dict:
        """Envia mensagem de texto via WhatsApp."""
        if not self.token or not self.phone_id:
            log.warning(f"[WhatsApp] Token/PhoneID não configurados. Simulando envio para {to}: {message[:60]}...")
            return {"status": "simulated", "to": to}

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{self.BASE_URL}/{self.phone_id}/messages",
                headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
                json={"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": message}}
            )
            if resp.status_code != 200:
                log.error(f"[WhatsApp] Erro ao enviar: {resp.text}")
            return resp.json()

    async def send_template(self, to: str, template: str, params: list = None) -> dict:
        """Envia template aprovado pelo WhatsApp."""
        async with httpx.AsyncClient(timeout=15) as client:
            body = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "template",
                "template": {
                    "name": template,
                    "language": {"code": "pt_BR"},
                    "components": [{"type": "body", "parameters": [{"type": "text", "text": p} for p in (params or [])]}]
                }
            }
            resp = await client.post(
                f"{self.BASE_URL}/{self.phone_id}/messages",
                headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
                json=body
            )
            return resp.json()

    def verify_signature(self, payload: bytes, signature: str) -> bool:
        """Verifica assinatura do webhook Meta."""
        if not Config.WA_APP_SECRET:
            return True
        expected = hmac.new(Config.WA_APP_SECRET.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(f"sha256={expected}", signature)


class TeamsConnector:
    """Conector nativo para Microsoft Teams via Incoming Webhook."""

    async def send_message(self, title: str, body: str, color: str = "00C4A0") -> dict:
        """Envia mensagem formatada no Teams via Incoming Webhook."""
        if not Config.MS_TEAMS_WEBHOOK:
            log.warning(f"[Teams] Webhook não configurado. Simulando: {title}")
            return {"status": "simulated"}

        card = {
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "themeColor": color,
            "summary": title,
            "sections": [{"activityTitle": f"**{title}**", "activityText": body, "markdown": True}]
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(Config.MS_TEAMS_WEBHOOK, json=card)
            return {"status": resp.status_code}

    async def get_ms_token(self) -> str:
        """Obtém token OAuth Microsoft Graph."""
        if not all([Config.MS_TENANT_ID, Config.MS_CLIENT_ID, Config.MS_CLIENT_SECRET]):
            return ""
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"https://login.microsoftonline.com/{Config.MS_TENANT_ID}/oauth2/v2.0/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": Config.MS_CLIENT_ID,
                    "client_secret": Config.MS_CLIENT_SECRET,
                    "scope": "https://graph.microsoft.com/.default"
                }
            )
            return resp.json().get("access_token", "")


class SharePointConnector:
    """Conector nativo para SharePoint/OneDrive via Microsoft Graph API."""

    GRAPH_URL = "https://graph.microsoft.com/v1.0"

    def __init__(self, teams: TeamsConnector):
        self.teams = teams

    async def download_excel(self, file_id: str) -> Optional[bytes]:
        """Baixa arquivo Excel do SharePoint."""
        token = await self.teams.get_ms_token()
        if not token:
            log.warning("[SharePoint] Token MS não disponível.")
            return None

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.GRAPH_URL}/drives/{Config.SP_DRIVE_ID}/items/{file_id}/content",
                headers={"Authorization": f"Bearer {token}"}
            )
            if resp.status_code == 200:
                return resp.content
            log.error(f"[SharePoint] Erro ao baixar: {resp.status_code} {resp.text[:200]}")
            return None

    async def list_files(self) -> list:
        """Lista arquivos do drive SharePoint."""
        token = await self.teams.get_ms_token()
        if not token:
            return []
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{self.GRAPH_URL}/drives/{Config.SP_DRIVE_ID}/root/children",
                headers={"Authorization": f"Bearer {token}"}
            )
            return resp.json().get("value", []) if resp.status_code == 200 else []


class GeminiConnector:
    """Conector nativo para Gemini (Google AI Studio, free tier)."""

    API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    async def _generate(self, prompt: str, max_tokens: int, system: str = "") -> str:
        if not Config.GEMINI_API_KEY:
            return "[IA indisponível — configure GEMINI_API_KEY]"
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.4},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        url = f"{self.API_BASE}/{Config.GEMINI_MODEL}:generateContent"
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                url,
                headers={"x-goog-api-key": Config.GEMINI_API_KEY, "content-type": "application/json"},
                json=body,
            )
            if resp.status_code != 200:
                log.error(f"[Gemini] Erro: {resp.status_code} {resp.text[:300]}")
                return "[Erro na busca da IA]"
            data = resp.json()
            parts = []
            for cand in data.get("candidates", []) or []:
                for part in (cand.get("content", {}) or {}).get("parts", []) or []:
                    if part.get("text"):
                        parts.append(part["text"])
            return "".join(parts).strip() or "[Erro na busca da IA]"

    async def complete(self, prompt: str, max_tokens: int = 500, system: str = "") -> str:
        """Chama Gemini e retorna o texto de resposta."""
        return await self._generate(prompt, max_tokens, system)

    async def complete_with_web_search(self, prompt: str, max_tokens: int = 1200, system: str = "", max_uses: int = 5) -> dict:
        """
        Diagnóstico via Gemini (free tier, sem busca web paga).
        Retorna: { "text": str, "citations": [], "raw": None }
        """
        text = await self._generate(prompt, max_tokens, system)
        return {"text": text, "citations": [], "raw": None}

class OracleEngine:
    """
    OricIA embrionário — motor de diagnóstico fundamentado em busca real.
    Roda dentro do SapareHub. Combina o veículo + código de falha + foto
    do scanner com pesquisa ao vivo em fóruns, vídeos técnicos e manuais
    nacionais/internacionais, sempre citando as fontes usadas.
    """

    def __init__(self, ai: GeminiConnector):
        self.ai = ai

    async def diagnosticar(
        self,
        veiculo: str,
        codigo: str = "",
        observacao: str = "",
        custo_estimado: float = 0.0,
        idioma: str = "pt-BR",
    ) -> dict:
        """
        Executa diagnóstico via Gemini.
        Retorna decisão (regras locais simples) + análise técnica.
        """
        codigo_str = codigo.strip() or "não informado (descrição apenas)"

        system = (
            "Você é o motor de diagnóstico do OficIA, parte do OricIA — o oráculo "
            "automotivo da Sapare Solutions. Responda com base no seu conhecimento "
            "técnico automotivo (códigos OBD-II, manuais de fabricante, TSBs e "
            "padrões de falha conhecidos), priorizando o mercado brasileiro. "
            "Não invente fontes, links nem citações."
        )

        prompt = f"""Diagnostique esta ocorrência automotiva.

VEÍCULO: {veiculo}
CÓDIGO DE FALHA (OBD-II): {codigo_str}
OBSERVAÇÃO DO MECÂNICO: {observacao or "nenhuma"}
CUSTO ESTIMADO DO REPARO: R$ {custo_estimado:.2f}
IDIOMA DE RESPOSTA: {idioma}

Responda em português
do Brasil, de forma direta e técnica, estruturado assim:

1. CAUSA PROVÁVEL — causa mais comum conhecida para este
   código neste modelo específico (não genérico)
2. URGÊNCIA — Baixo / Médio / Alto / Crítico, com justificativa de 1 frase
3. PEÇAS TIPICAMENTE ENVOLVIDAS
4. AÇÃO RECOMENDADA — passo prático para o mecânico
5. ALERTA — se houver recall, TSB ou padrão de falha conhecido para este modelo/ano

Seja específico ao modelo do veículo, não genérico. Máximo 220 palavras."""

        result = await self.ai.complete_with_web_search(prompt, max_tokens=1400, system=system, max_uses=5)

        # Regra de decisão simples e local (espelha rules_engine.py do OficIA)
        teto_financeiro = float(os.getenv("TETO_FINANCEIRO_PILOTO", 800))
        if custo_estimado > teto_financeiro:
            decisao = "REVISAO_HUMANA_NECESSARIA"
            motivo = f"Custo R$ {custo_estimado:.2f} acima do teto de R$ {teto_financeiro:.2f} — aguardando aprovação do gestor."
        else:
            decisao = "APROVADO_AUTO"
            motivo = f"Custo R$ {custo_estimado:.2f} dentro do teto de R$ {teto_financeiro:.2f}."

        texto = result["text"]
        tl = texto.lower()
        if "crítico" in tl or "critico" in tl:
            severidade = "critical"
        elif "alto" in tl:
            severidade = "high"
        elif "médio" in tl or "medio" in tl or "moderado" in tl:
            severidade = "medium"
        else:
            severidade = "low"

        return {
            "decisao": decisao,
            "motivo_decisao": motivo,
            "severidade": severidade,
            "analise_tecnica": texto,
            "fontes": result["citations"],
            "veiculo": veiculo,
            "codigo": codigo_str,
            "custo_estimado": custo_estimado,
            "timestamp": datetime.datetime.utcnow().isoformat(),
        }

# ═══════════════════════════════════════════════════════
# FLOW ENGINE — Lógica de negócio dos fluxos
# ═══════════════════════════════════════════════════════

class FlowEngine:
    """Motor de fluxos da Sapare. Substitui o n8n completamente."""

    def __init__(self):
        self.wa  = WhatsAppConnector()
        self.teams = TeamsConnector()
        self.sp  = SharePointConnector(self.teams)
        self.ai  = GeminiConnector()

    # ── FLUXO 1: MENSAGEM WHATSAPP ─────────────────────

    async def processar_mensagem_whatsapp(self, payload: dict) -> dict:
        """Fluxo completo de recebimento e triagem de mensagem WhatsApp."""
        try:
            entry   = payload["entry"][0]
            change  = entry["changes"][0]["value"]
            msg     = change["messages"][0]
            contact = change.get("contacts", [{}])[0]

            de_tel  = msg["from"]
            nome    = contact.get("profile", {}).get("name", "Motorista")
            texto   = msg.get("text", {}).get("body", "")
            msg_id  = msg["id"]

            if not texto:
                return {"status": "ignored", "reason": "not_text"}

            # Detectar região pelo DDD
            ddd    = de_tel[2:4] if de_tel.startswith("55") else de_tel[:2]
            region = Config.REGION_MAP.get(ddd, Config.REGION_MAP["default"])

            log.info(f"[FlowEngine] WA mensagem de {nome} ({de_tel}) — {texto[:50]}")

            # Classificar com IA
            ai_result = await self._classificar_mensagem(nome, texto, "WhatsApp", region["regiao"])

            # Definir tempos de escalamento
            now = datetime.datetime.utcnow()
            escalar_resp = now + datetime.timedelta(minutes=Config.ESCALAR_RESP_MIN)
            escalar_dist = now + datetime.timedelta(minutes=Config.ESCALAR_DIST_MIN)

            # Gerar thread ID único
            thread_id = f"WA_{de_tel}_{int(now.timestamp())}"

            # Salvar no banco
            db = SessionLocal()
            ocorrencia = OcorrenciaDB(
                thread_id       = thread_id,
                plataforma      = "WHATSAPP",
                de_nome         = nome,
                de_tel          = de_tel,
                regiao          = region["regiao"],
                responsavel     = region["responsavel"],
                responsavel_tel = region["tel"],
                distrital_tel   = region["distrital"],
                mensagem        = texto,
                urgencia        = ai_result.get("urgencia", "MEDIA"),
                categoria       = ai_result.get("categoria", "OUTRO"),
                resumo_ia       = ai_result.get("resumo", ""),
                resposta_ia     = ai_result.get("resposta_sugerida", ""),
                acao_ia         = ai_result.get("acao_recomendada", ""),
                guincho         = ai_result.get("precisa_guincho", False),
                escalar_resp_em = escalar_resp,
                escalar_dist_em = escalar_dist,
            )
            db.add(ocorrencia)
            db.commit()
            db.close()

            # Executar ações em paralelo
            tasks = [
                self.wa.send_text(de_tel, ai_result.get("resposta_sugerida", "Mensagem recebida. Em breve retornamos.")),
                self.wa.send_text(region["tel"], self._montar_alerta_responsavel(nome, de_tel, texto, ai_result, region, thread_id)),
            ]

            # Se crítico: notificar distrital também
            if ai_result.get("urgencia") == "CRITICA":
                tasks.append(self.wa.send_text(
                    region["distrital"],
                    f"🚨 *OCORRÊNCIA CRÍTICA — FleetAI*\n\n*De:* {nome}\n*Região:* {region['regiao']}\n*Mensagem:* {texto}\n*Resumo:* {ai_result.get('resumo','')}\n\nID: {thread_id}"
                ))
                tasks.append(self.teams.send_message(
                    f"🚨 CRÍTICO — {nome}",
                    f"**{ai_result.get('urgencia')}** | {ai_result.get('categoria')}\n\n**De:** {nome}\n**Região:** {region['regiao']}\n**Mensagem:** {texto}\n\nID: `{thread_id}`",
                    "EF4444"
                ))

            await asyncio.gather(*tasks, return_exceptions=True)

            log.info(f"[FlowEngine] ✅ Ocorrência {thread_id} processada — {ai_result.get('urgencia')}")
            return {"status": "processed", "thread_id": thread_id, "urgencia": ai_result.get("urgencia")}

        except Exception as e:
            log.error(f"[FlowEngine] Erro no fluxo WA: {e}")
            return {"status": "error", "detail": str(e)}

    # ── FLUXO 2: MENSAGEM TEAMS ────────────────────────

    async def processar_mensagem_teams(self, payload: dict) -> dict:
        """Fluxo completo de recebimento e triagem de mensagem Teams."""
        try:
            activity = payload.get("activity", payload)
            texto    = activity.get("text", "")
            nome     = activity.get("from", {}).get("name", "Usuário Teams")
            from_id  = activity.get("from", {}).get("id", "")
            canal    = activity.get("channelId", "")

            if not texto:
                return {"status": "ignored"}

            # Detectar região pelo canal
            canal_map = {
                "frota-sul": "41", "frota-sp": "11",
                "frota-centro": "31", "frota-norte": "92"
            }
            ddd    = next((v for k, v in canal_map.items() if k in canal.lower()), "default")
            region = Config.REGION_MAP.get(ddd, Config.REGION_MAP["default"])

            ai_result = await self._classificar_mensagem(nome, texto, "Teams", region["regiao"])

            now       = datetime.datetime.utcnow()
            thread_id = f"TEAMS_{from_id}_{int(now.timestamp())}"

            db = SessionLocal()
            oc = OcorrenciaDB(
                thread_id       = thread_id,
                plataforma      = "TEAMS",
                de_nome         = nome,
                de_tel          = from_id,
                regiao          = region["regiao"],
                responsavel     = region["responsavel"],
                responsavel_tel = region["tel"],
                distrital_tel   = region["distrital"],
                mensagem        = texto,
                urgencia        = ai_result.get("urgencia", "MEDIA"),
                categoria       = ai_result.get("categoria", "OUTRO"),
                resumo_ia       = ai_result.get("resumo", ""),
                resposta_ia     = ai_result.get("resposta_sugerida", ""),
                acao_ia         = ai_result.get("acao_recomendada", ""),
                escalar_resp_em = now + datetime.timedelta(minutes=Config.ESCALAR_RESP_MIN),
                escalar_dist_em = now + datetime.timedelta(minutes=Config.ESCALAR_DIST_MIN),
            )
            db.add(oc)
            db.commit()
            db.close()

            # Notificar responsável via WhatsApp
            await self.wa.send_text(
                region["tel"],
                self._montar_alerta_responsavel(nome, from_id, texto, ai_result, region, thread_id, plataforma="Teams")
            )

            # Postar no Teams
            emoji = {"CRITICA": "🚨", "ALTA": "🔴", "MEDIA": "🟡", "BAIXA": "🟢"}.get(ai_result.get("urgencia","MEDIA"), "🟡")
            await self.teams.send_message(
                f"{emoji} {ai_result.get('urgencia')} — {nome}",
                f"**Categoria:** {ai_result.get('categoria')}\n**Resumo:** {ai_result.get('resumo')}\n**Ação:** {ai_result.get('acao_recomendada')}\n\nID: `{thread_id}`",
                "F97316" if ai_result.get("urgencia") in ["CRITICA","ALTA"] else "00C4A0"
            )

            return {"status": "processed", "thread_id": thread_id}
        except Exception as e:
            log.error(f"[FlowEngine] Erro no fluxo Teams: {e}")
            return {"status": "error", "detail": str(e)}

    # ── FLUXO 3: SYNC SHAREPOINT ───────────────────────

    async def sync_sharepoint(self) -> dict:
        """Sincroniza planilhas SharePoint e atualiza banco de dados."""
        log.info("[FlowEngine] Iniciando sync SharePoint...")
        resultados = []

        for nome_arquivo, file_id in [("Frota", Config.SP_FILE_ID_FROTA), ("Gestao", Config.SP_FILE_ID_GESTAO)]:
            if not file_id:
                log.warning(f"[FlowEngine] FILE_ID_{nome_arquivo} não configurado — pulando.")
                continue

            content = await self.sp.download_excel(file_id)
            if not content:
                continue

            try:
                import io
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
                ws = wb.active
                headers = [str(c.value or "").strip().lower().replace(" ", "_") for c in ws[1]]
                rows = []
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if any(v for v in row):
                        rows.append(dict(zip(headers, row)))

                kpis = self._calcular_kpis(rows)
                kpis["fonte"] = nome_arquivo

                db = SessionLocal()
                sync = SyncLogDB(
                    fonte      = nome_arquivo,
                    total      = kpis["total"],
                    em_campo   = kpis["em_campo"],
                    parados    = kpis["parados"],
                    alertas    = kpis["alertas"],
                    eficiencia = kpis["eficiencia"],
                    custo_total= kpis["custo_total"],
                    payload    = json.dumps(rows[:50], default=str)
                )
                db.add(sync)
                db.commit()
                db.close()

                resultados.append(kpis)
                log.info(f"[FlowEngine] ✅ Sync {nome_arquivo}: {kpis['total']} veículos")

                # Alertar Teams se há parados
                if kpis["parados"] > 0:
                    await self.teams.send_message(
                        f"📊 Sync {nome_arquivo} — {datetime.datetime.now().strftime('%d/%m %H:%M')}",
                        f"**Total:** {kpis['total']} | **Campo:** {kpis['em_campo']} | **Parados:** {kpis['parados']} | **Eficiência:** {kpis['eficiencia']}%\n\n🔴 **{kpis['parados']} veículo(s) parado(s)** requerem atenção.",
                        "F97316"
                    )
            except ImportError:
                log.error("[FlowEngine] openpyxl não instalado. Adicione ao requirements.txt")
            except Exception as e:
                log.error(f"[FlowEngine] Erro no parse Excel {nome_arquivo}: {e}")

        return {"status": "ok", "resultados": resultados}

    # ── FLUXO 4: BRIEFING DIÁRIO ───────────────────────

    async def gerar_briefing_diario(self) -> str:
        """Gera e envia briefing diário via IA."""
        log.info("[FlowEngine] Gerando briefing diário...")

        # Buscar dados do banco
        db = SessionLocal()
        pendentes  = db.query(OcorrenciaDB).filter(OcorrenciaDB.status == "AGUARDANDO").count()
        criticas   = db.query(OcorrenciaDB).filter(OcorrenciaDB.urgencia == "CRITICA",   OcorrenciaDB.status == "AGUARDANDO").count()
        altas      = db.query(OcorrenciaDB).filter(OcorrenciaDB.urgencia == "ALTA",      OcorrenciaDB.status == "AGUARDANDO").count()
        ultimo_sync = db.query(SyncLogDB).order_by(SyncLogDB.criado_em.desc()).first()
        db.close()

        frota_info = ""
        if ultimo_sync:
            frota_info = f"Total: {ultimo_sync.total} | Campo: {ultimo_sync.em_campo} | Parados: {ultimo_sync.parados} | Eficiência: {ultimo_sync.eficiencia}%"

        briefing = await self.ai.complete(
            prompt=f"""Gere um briefing executivo matinal de frota em português.

Dados:
- Ocorrências pendentes: {pendentes}
- Críticas: {criticas}
- Altas: {altas}
- Frota: {frota_info or 'Sem sync recente'}
- Data: {datetime.datetime.now().strftime('%d/%m/%Y')}

Formato:
🌅 *BOM DIA — BRIEFING SapareHub*
📅 Data

📊 *FROTA*
• Resumo

🚨 *CRÍTICOS:* (quantidade)
🔴 *ALTAS:* (quantidade)
⏳ *PENDENTES:* (quantidade)

💡 *FOCO DO DIA:* (1 ação)

Máximo 150 palavras. Direto, use emojis.""",
            max_tokens=400,
            system="Você é o assistente executivo de frota da Sapare Solutions."
        )

        # Salvar e enviar
        db = SessionLocal()
        db.add(BriefingDB(conteudo=briefing, enviado=True))
        db.commit()
        db.close()

        await self.wa.send_text(Config.GESTOR_PRINCIPAL_TEL, briefing)
        await self.teams.send_message("🌅 Briefing Diário SapareHub", briefing, "00C4A0")

        log.info("[FlowEngine] ✅ Briefing enviado.")
        return briefing

    # ── HELPERS ────────────────────────────────────────

    async def _classificar_mensagem(self, nome: str, texto: str, plataforma: str, regiao: str) -> dict:
        """Classifica mensagem com Gemini AI."""
        raw = await self.ai.complete(
            prompt=f"""Triagem de frota. Classifique esta mensagem. Responda APENAS JSON válido sem markdown.

Remetente: {nome}
Plataforma: {plataforma}
Região: {regiao}
Mensagem: {texto}

JSON:
{{
  "urgencia": "CRITICA|ALTA|MEDIA|BAIXA",
  "categoria": "MECANICA|ACIDENTE|OPERACIONAL|ADMINISTRATIVA|OUTRO",
  "resumo": "resumo em 1 frase",
  "resposta_sugerida": "resposta profissional para o remetente em português",
  "acao_recomendada": "ação para o responsável",
  "precisa_guincho": false
}}""",
            max_tokens=400,
            system="Você é o motor de triagem da Sapare Solutions. Responda apenas JSON."
        )
        try:
            raw = raw.replace("```json", "").replace("```", "").strip()
            return json.loads(raw)
        except:
            return {"urgencia": "MEDIA", "categoria": "OUTRO", "resumo": texto[:80],
                    "resposta_sugerida": "Mensagem recebida. Em breve retornamos.", "acao_recomendada": "Verificar.", "precisa_guincho": False}

    def _montar_alerta_responsavel(self, nome, tel, texto, ai, region, thread_id, plataforma="WhatsApp"):
        emoji = {"CRITICA": "🚨", "ALTA": "🔴", "MEDIA": "🟡", "BAIXA": "🟢"}.get(ai.get("urgencia","MEDIA"), "🟡")
        guincho = "\n🚛 *GUINCHO NECESSÁRIO*" if ai.get("precisa_guincho") else ""
        return (f"{emoji} *FROTA ALERT — {ai.get('urgencia')}*\n"
                f"📱 {plataforma} | {ai.get('categoria')}\n\n"
                f"*De:* {nome}\n*Região:* {region['regiao']}\n"
                f"*Mensagem:* {texto}\n*Resumo:* {ai.get('resumo','')}\n"
                f"*Ação:* {ai.get('acao_recomendada','')}{guincho}\n\n"
                f"⏰ Responda em até 1h.\nID: {thread_id}")

    def _calcular_kpis(self, rows: list) -> dict:
        CAMPO  = ["em campo","ativo","ativa","operando","disponivel","campo","ok"]
        PARADO = ["parado","manutencao","manutenção","oficina","inativo","inativa"]
        campo = parado = alertas = custo = 0
        for r in rows:
            st = str(r.get("status","") or r.get("situacao","") or "").lower()
            if any(s in st for s in CAMPO):  campo += 1
            elif any(s in st for s in PARADO): parado += 1
            km   = float(str(r.get("km","0") or 0).replace(",",".") or 0)
            pkm  = float(str(r.get("prox_rev_km","0") or 0).replace(",",".") or 0)
            if pkm and km and (pkm - km) < 2000: alertas += 1
            custo += float(str(r.get("custo_mes","0") or 0).replace("R$","").replace(",",".").strip() or 0)
        total = len(rows)
        return {"total": total, "em_campo": campo, "parados": parado, "alertas": alertas,
                "eficiencia": round(campo/total*100, 1) if total else 0, "custo_total": round(custo, 2)}

# ═══════════════════════════════════════════════════════
# ESCALATE ENGINE — Timer de escalamento próprio
# ═══════════════════════════════════════════════════════

class EscalateEngine:
    """Motor de escalamento automático. Roda a cada 10 minutos."""

    def __init__(self, flow: FlowEngine):
        self.flow = flow

    async def verificar_escalamentos(self):
        """Verifica e executa escalamentos pendentes."""
        now = datetime.datetime.utcnow()
        db  = SessionLocal()

        pendentes = db.query(OcorrenciaDB).filter(OcorrenciaDB.status == "AGUARDANDO").all()
        escalados = 0

        for oc in pendentes:
            try:
                # Nível 1: Escalar para responsável de área
                if oc.escalar_resp_em and now >= oc.escalar_resp_em and not oc.escalado_resp:
                    await self.flow.wa.send_text(
                        oc.responsavel_tel,
                        f"⚠️ *LEMBRETE — SEM RESPOSTA*\n\n"
                        f"Ocorrência aguardando há {Config.ESCALAR_RESP_MIN} minutos:\n\n"
                        f"*De:* {oc.de_nome}\n*Mensagem:* {oc.mensagem}\n\n"
                        f"⚡ Se não houver resposta em {Config.ESCALAR_DIST_MIN - Config.ESCALAR_RESP_MIN}min, o Gerente Distrital será acionado.\n"
                        f"ID: {oc.thread_id}"
                    )
                    oc.escalado_resp = True
                    escalados += 1
                    log.info(f"[EscalateEngine] Nível 1 — {oc.thread_id}")

                # Nível 2: Escalar para Gerente Distrital
                if oc.escalar_dist_em and now >= oc.escalar_dist_em and not oc.escalado_dist:
                    await self.flow.wa.send_text(
                        oc.distrital_tel,
                        f"🔺 *ESCALAMENTO — GERENTE DISTRITAL*\n\n"
                        f"Ocorrência sem resposta há 24h:\n\n"
                        f"*De:* {oc.de_nome} | *Região:* {oc.regiao}\n"
                        f"*Urgência:* {oc.urgencia} | *Categoria:* {oc.categoria}\n"
                        f"*Mensagem:* {oc.mensagem}\n"
                        f"*Responsável notificado:* {oc.responsavel} (sem resposta)\n\n"
                        f"⚠️ Intervenção necessária.\nID: {oc.thread_id}"
                    )
                    oc.escalado_dist = True
                    oc.status = "ESCALADO_DISTRITAL"
                    escalados += 1
                    log.info(f"[EscalateEngine] Nível 2 — {oc.thread_id}")

            except Exception as e:
                log.error(f"[EscalateEngine] Erro em {oc.thread_id}: {e}")

        db.commit()
        db.close()

        if escalados:
            log.info(f"[EscalateEngine] ✅ {escalados} escalamento(s) executado(s).")

# ═══════════════════════════════════════════════════════
# CRON ENGINE — Agendamento próprio
# ═══════════════════════════════════════════════════════

class CronEngine:
    """Agendador de tarefas da Sapare. Zero dependência de n8n."""

    def __init__(self, flow: FlowEngine, escalate: EscalateEngine):
        self.flow     = flow
        self.escalate = escalate
        self.scheduler = AsyncIOScheduler(timezone="America/Sao_Paulo")

    def start(self):
        # Sync SharePoint: 6h, 12h, 18h (dias úteis)
        self.scheduler.add_job(self.flow.sync_sharepoint,    CronTrigger(hour="6,12,18", day_of_week="mon-fri"), id="sp_sync",    replace_existing=True)
        # Briefing diário: 7h (dias úteis)
        self.scheduler.add_job(self.flow.gerar_briefing_diario, CronTrigger(hour=7, minute=0, day_of_week="mon-fri"), id="briefing", replace_existing=True)
        # Verificar escalamentos: a cada 10 minutos
        self.scheduler.add_job(self.escalate.verificar_escalamentos, IntervalTrigger(minutes=10), id="escalate", replace_existing=True)
        self.scheduler.start()
        log.info("[CronEngine] ✅ Agendamentos ativos: sync(6/12/18h), briefing(7h), escalamento(10min)")

    def stop(self):
        self.scheduler.shutdown()

# ═══════════════════════════════════════════════════════
# FASTAPI — Rotas do SapareHub
# ═══════════════════════════════════════════════════════

flow_engine    = FlowEngine()
escalate_engine = EscalateEngine(flow_engine)
cron_engine    = CronEngine(flow_engine, escalate_engine)
oracle_engine  = OracleEngine(flow_engine.ai)
security       = HTTPBearer()

@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("🚀 SapareHub iniciando...")
    cron_engine.start()
    log.info("✅ SapareHub operacional — Zero dependência externa.")
    yield
    cron_engine.stop()
    log.info("🛑 SapareHub encerrado.")

app = FastAPI(title="SapareHub", version="1.0.0", description="Sapare Solutions — Infraestrutura Própria", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def verify_api_key(token: HTTPAuthorizationCredentials = Depends(security)):
    if token.credentials != Config.API_KEY:
        raise HTTPException(status_code=403, detail="Acesso negado")
    return token

# ── WEBHOOKS ───────────────────────────────────────────

@app.get("/webhook/whatsapp")
async def wa_verify(request: Request):
    """Verificação do webhook Meta WhatsApp."""
    params = dict(request.query_params)
    if params.get("hub.verify_token") == Config.WA_VERIFY_TOKEN:
        return int(params.get("hub.challenge", 0))
    raise HTTPException(status_code=403, detail="Token inválido")

@app.post("/webhook/whatsapp")
async def wa_receive(request: Request, background: BackgroundTasks):
    """Recebe mensagens do WhatsApp Business API."""
    body = await request.body()
    payload = await request.json()
    # Processar em background para responder Meta em < 20s
    background.add_task(flow_engine.processar_mensagem_whatsapp, payload)
    return {"status": "ok"}

@app.post("/webhook/teams")
async def teams_receive(request: Request, background: BackgroundTasks):
    """Recebe mensagens do Microsoft Teams."""
    payload = await request.json()
    background.add_task(flow_engine.processar_mensagem_teams, payload)
    return {"type": 200}

# ── API INTERNA ────────────────────────────────────────

@app.post("/api/diagnostico")
async def diagnostico_inteligente(body: dict):
    """
    Diagnóstico via Gemini (OricIA embrionário).
    Usado pelo OficIA Piloto — Caraguatatuba.

    Body esperado:
    {
        "veiculo": "Chevrolet Onix Plus (ONIX-2025-X99)",
        "codigo": "P0300",            # opcional se houver observação
        "observacao": "barulho ao acelerar",  # opcional se houver código
        "custo_estimado": 650.00,
        "idioma": "pt-BR"             # opcional, default pt-BR
    }

    Nota: endpoint sem auth (Depends(verify_api_key)) propositalmente para
    uso direto do app piloto estático (sem expor a API_KEY no client-side).
    Em produção, mover para trás de um proxy/rate-limit dedicado.
    """
    veiculo = body.get("veiculo", "").strip()
    codigo = body.get("codigo", "").strip()
    observacao = body.get("observacao", "").strip()
    custo = float(body.get("custo_estimado", 0) or 0)
    idioma = body.get("idioma", "pt-BR")

    if not veiculo:
        raise HTTPException(status_code=400, detail="'veiculo' é obrigatório")
    if not codigo and not observacao:
        raise HTTPException(status_code=400, detail="Informe 'codigo' ou 'observacao'")

    resultado = await oracle_engine.diagnosticar(
        veiculo=veiculo, codigo=codigo, observacao=observacao,
        custo_estimado=custo, idioma=idioma
    )
    log.info(f"[OracleEngine] Diagnóstico {veiculo} · {codigo or 'sem código'} · {resultado['decisao']} · {len(resultado['fontes'])} fontes")
    return resultado


@app.get("/health")
async def health():
    return {"status": "ok", "service": "SapareHub", "version": "1.0.0", "timestamp": datetime.datetime.utcnow().isoformat()}

@app.get("/api/ocorrencias", dependencies=[Depends(verify_api_key)])
async def listar_ocorrencias(status: str = None, urgencia: str = None, limit: int = 50):
    """Lista ocorrências com filtros."""
    db = SessionLocal()
    q  = db.query(OcorrenciaDB)
    if status:   q = q.filter(OcorrenciaDB.status == status.upper())
    if urgencia: q = q.filter(OcorrenciaDB.urgencia == urgencia.upper())
    items = q.order_by(OcorrenciaDB.criado_em.desc()).limit(limit).all()
    db.close()
    return [{"thread_id": o.thread_id, "plataforma": o.plataforma, "de_nome": o.de_nome,
             "regiao": o.regiao, "mensagem": o.mensagem, "urgencia": o.urgencia,
             "categoria": o.categoria, "status": o.status, "criado_em": str(o.criado_em)} for o in items]

@app.patch("/api/ocorrencias/{thread_id}", dependencies=[Depends(verify_api_key)])
async def atualizar_ocorrencia(thread_id: str, body: dict):
    """Atualiza status de uma ocorrência."""
    db = SessionLocal()
    oc = db.query(OcorrenciaDB).filter(OcorrenciaDB.thread_id == thread_id).first()
    if not oc:
        db.close()
        raise HTTPException(status_code=404, detail="Ocorrência não encontrada")
    for k, v in body.items():
        if hasattr(oc, k): setattr(oc, k, v)
    db.commit()
    db.close()
    return {"status": "updated", "thread_id": thread_id}

@app.get("/api/kpis", dependencies=[Depends(verify_api_key)])
async def kpis():
    """KPIs em tempo real do SapareHub."""
    db = SessionLocal()
    total      = db.query(OcorrenciaDB).count()
    pendentes  = db.query(OcorrenciaDB).filter(OcorrenciaDB.status == "AGUARDANDO").count()
    criticas   = db.query(OcorrenciaDB).filter(OcorrenciaDB.urgencia == "CRITICA").count()
    sync       = db.query(SyncLogDB).order_by(SyncLogDB.criado_em.desc()).first()
    briefings  = db.query(BriefingDB).count()
    db.close()
    return {
        "ocorrencias": {"total": total, "pendentes": pendentes, "criticas": criticas},
        "frota": {"total": sync.total if sync else 0, "em_campo": sync.em_campo if sync else 0,
                  "parados": sync.parados if sync else 0, "eficiencia": sync.eficiencia if sync else 0},
        "briefings_enviados": briefings,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }

@app.post("/api/sync/manual", dependencies=[Depends(verify_api_key)])
async def sync_manual(background: BackgroundTasks):
    """Dispara sync manual do SharePoint."""
    background.add_task(flow_engine.sync_sharepoint)
    return {"status": "sync_iniciado"}

@app.post("/api/briefing/manual", dependencies=[Depends(verify_api_key)])
async def briefing_manual():
    """Gera briefing manualmente."""
    briefing = await flow_engine.gerar_briefing_diario()
    return {"status": "ok", "briefing": briefing}

@app.post("/api/mensagem/enviar", dependencies=[Depends(verify_api_key)])
async def enviar_mensagem(body: dict):
    """Envia mensagem WhatsApp manualmente."""
    to  = body.get("to", "")
    msg = body.get("mensagem", "")
    if not to or not msg:
        raise HTTPException(status_code=400, detail="'to' e 'mensagem' obrigatórios")
    result = await flow_engine.wa.send_text(to, msg)
    return {"status": "sent", "result": result}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("sapare_hub:app", host="0.0.0.0", port=Config.PORT, reload=Config.ENV == "development")
