import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

import pandas as pd
import requests
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from transformers import pipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_RAW = RAIZ_PROJETO / "data" / "raw" / "noticias_esg.csv"
PASTA_PROCESSED = RAIZ_PROJETO / "data" / "processed"
CAMINHO_PROCESSED = PASTA_PROCESSED / "noticias_classificadas.csv"

MODELO_SENTIMENTO = "pysentimiento/bertweet-pt-sentiment"
analisador_nlp = None

MAPA_SENTIMENTOS = {
    "POS": "Positivo (Impacto favorável / Avanço no ODS 4)",
    "NEU": "Neutro (Informativo / Descritivo)",
    "NEG": "Negativo (Alerta / Desafio ou déficit educacional)",
}


def obter_modelo_sentimento():
    global analisador_nlp
    if analisador_nlp is None:
        logger.info("Carregando modelo local de polaridade: %s", MODELO_SENTIMENTO)
        analisador_nlp = pipeline("sentiment-analysis", model=MODELO_SENTIMENTO)
        logger.info("Modelo de polaridade carregado com sucesso.")
    return analisador_nlp


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        obter_modelo_sentimento()
    except Exception as exc:
        logger.error("Falha no startup ao carregar modelo de polaridade: %s", exc)
    yield
    global analisador_nlp
    analisador_nlp = None


app = FastAPI(
    title="EducaDig ESG API",
    description="API local com ETL, classificação de polaridade (BERTweet-PT), busca semântica TF-IDF e assistente LLM (Groq).",
    version="5.0.0",
    lifespan=lifespan,
)


class TextoEntrada(BaseModel):
    texto: str = Field(..., min_length=10, max_length=2000)


class NoticiaNova(BaseModel):
    titulo: str = Field(..., min_length=5, max_length=500)
    fonte: str = Field(default="Observatorio3Setor", max_length=120)
    url: str = Field(default="", max_length=500)


class ResultadoAnalise(BaseModel):
    texto_analisado: str
    tipo_analise: str
    modelo_utilizado: str
    sigla_classificacao: str
    interpretacao: str
    confianca: float


class ResumoLote(BaseModel):
    mensagem: str
    total_processado: int
    distribuicao: dict
    arquivo_salvo: str


class MensagemChat(BaseModel):
    role: str
    content: str


class ChatEntrada(BaseModel):
    pergunta: str = Field(..., min_length=3)
    historico: List[MensagemChat] = []


class ChatResposta(BaseModel):
    resposta: str
    modelo_gerativo: str
    total_noticias_base: int
    noticias_relacionadas: List[str]
    polaridade_consulta: str


def _carregar_base_noticias() -> tuple[pd.DataFrame, Optional[Path]]:
    caminho = CAMINHO_PROCESSED if CAMINHO_PROCESSED.exists() else CAMINHO_RAW
    if not caminho.exists():
        return pd.DataFrame(), None
    return pd.read_csv(caminho, encoding="utf-8").fillna(""), caminho


def _montar_prompt_esg(
    pergunta: str,
    noticias_contexto: List[str],
    historico: List[MensagemChat],
    polaridade_consulta: str,
) -> tuple[str, str]:
    system_prompt = (
        "Você é um analista especialista em ESG (foco no pilar Social e Governança) e ODS 4 "
        "(Educação de Qualidade e Inclusão Digital da Agenda 2030). "
        "Responda sempre em português claro, objetivo e fundamentado nas evidências fornecidas. "
        "Quando não houver evidência suficiente nas notícias recuperadas, deixe isso explícito em vez de inventar fatos. "
        "Conecte os achados a implicações práticas para políticas públicas, escolas e terceiro setor."
    )

    historico_formatado = "\n".join(
        [f"{m.role.upper()}: {m.content}" for m in historico[-6:]]
    ) or "Nenhum turno anterior."

    evidencias_formatadas = "\n".join(
        [f"- {item}" for item in noticias_contexto]
    ) or "Nenhuma notícia recuperada na base."

    user_prompt = (
        f"HISTÓRICO RECENTE DA CONVERSA:\n{historico_formatado}\n\n"
        f"NOTÍCIAS RECUPERADAS VIA BUSCA SEMÂNTICA (TF-IDF):\n{evidencias_formatadas}\n\n"
        f"TOM IDENTIFICADO NA CONSULTA: {polaridade_consulta}\n\n"
        f"PERGUNTA ATUAL DO USUÁRIO:\n{pergunta}\n\n"
        "INSTRUÇÕES DE RESPOSTA:\n"
        "1. Considere o histórico caso a pergunta faça referência a turnos anteriores.\n"
        "2. Sintetize o que as notícias recuperadas mostram sobre o tema.\n"
        "3. Aponte riscos, oportunidades ou próximos passos alinhados ao ODS 4 e ao pilar ESG."
    )
    return system_prompt, user_prompt


def _chamar_llm_generativo(system_prompt: str, user_prompt: str) -> tuple[str, str]:
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key:
        return "", "fallback-sem-groq-key"

    modelo_groq = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {groq_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": modelo_groq,
                "temperature": 0.3,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=30,
        )
        resp.raise_for_status()
        texto = resp.json()["choices"][0]["message"]["content"].strip()
        if texto:
            return texto, f"groq/{modelo_groq}"
    except Exception as exc:
        logger.warning("Falha ao chamar Groq API: %s", exc)

    return "", "fallback-estruturado"


@app.get("/noticias", status_code=status.HTTP_200_OK)
def listar_noticias():
    df, caminho = _carregar_base_noticias()
    if caminho is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nenhuma base de notícias encontrada. Execute o scraping primeiro.",
        )
    return {"fonte": caminho.name, "total": len(df), "dados": df.to_dict(orient="records")}


@app.post("/noticias", status_code=status.HTTP_201_CREATED)
def criar_noticia(item: NoticiaNova):
    titulo_limpo = item.titulo.strip()
    if len(titulo_limpo) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O título da notícia deve conter ao menos 5 caracteres válidos.",
        )
    try:
        CAMINHO_RAW.parent.mkdir(parents=True, exist_ok=True)
        if CAMINHO_RAW.exists():
            df = pd.read_csv(CAMINHO_RAW, encoding="utf-8").fillna("")
        else:
            df = pd.DataFrame(columns=["titulo", "fonte", "url"])

        col_titulo = df.columns[0] if len(df.columns) > 0 else "titulo"
        nova_linha = {col_titulo: titulo_limpo}
        if "fonte" in df.columns or col_titulo == "titulo":
            nova_linha["fonte"] = item.fonte.strip() or "Manual"
        if "url" in df.columns or col_titulo == "titulo":
            nova_linha["url"] = item.url.strip()

        df = pd.concat([df, pd.DataFrame([nova_linha])], ignore_index=True)
        df.to_csv(CAMINHO_RAW, index=False, encoding="utf-8")
        return {
            "mensagem": "Notícia adicionada e persistida no CSV com sucesso.",
            "total_registros": len(df),
            "registro": nova_linha,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Falha ao gravar notícia no CSV: {exc}",
        )


@app.post("/processar_texto", response_model=ResultadoAnalise, status_code=status.HTTP_200_OK)
def processar_texto(payload: TextoEntrada):
    texto_limpo = payload.texto.strip()
    if len(texto_limpo) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O texto precisa ter ao menos 10 caracteres válidos.",
        )
    try:
        modelo = obter_modelo_sentimento()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Falha ao carregar modelo LLM local: {exc}",
        )
    try:
        predicao = modelo(texto_limpo, truncation=True, max_length=512)[0]
        sigla = predicao["label"]
        score = round(float(predicao["score"]), 4)
        return ResultadoAnalise(
            texto_analisado=texto_limpo,
            tipo_analise="Análise de Sentimento / Tom Editorial (ODS 4)",
            modelo_utilizado=MODELO_SENTIMENTO,
            sigla_classificacao=sigla,
            interpretacao=MAPA_SENTIMENTOS.get(sigla, sigla),
            confianca=score,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro interno na classificação: {exc}",
        )


@app.post("/processar_lote", response_model=ResumoLote, status_code=status.HTTP_200_OK)
def processar_lote():
    if not CAMINHO_RAW.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Arquivo data/raw/noticias_esg.csv não encontrado.",
        )
    try:
        modelo = obter_modelo_sentimento()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Falha ao carregar modelo LLM local: {exc}",
        )
    try:
        df = pd.read_csv(CAMINHO_RAW, encoding="utf-8").fillna("")
        if df.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="O CSV bruto está vazio.",
            )
        coluna_texto = df.columns[0]
        textos = df[coluna_texto].astype(str).tolist()
        predicoes = modelo(textos, truncation=True, max_length=512)

        df["sentimento"] = [p["label"] for p in predicoes]
        df["interpretacao"] = [MAPA_SENTIMENTOS.get(p["label"], p["label"]) for p in predicoes]
        df["confianca"] = [round(float(p["score"]), 4) for p in predicoes]

        PASTA_PROCESSED.mkdir(parents=True, exist_ok=True)
        df.to_csv(CAMINHO_PROCESSED, index=False, encoding="utf-8")
        contagem = df["sentimento"].value_counts().to_dict()

        return ResumoLote(
            mensagem="Base enriquecida com sucesso pelo modelo de polaridade.",
            total_processado=len(df),
            distribuicao=contagem,
            arquivo_salvo=str(CAMINHO_PROCESSED.relative_to(RAIZ_PROJETO)),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Falha no processamento em lote: {exc}",
        )


@app.post("/chat_esg", response_model=ChatResposta, status_code=status.HTTP_200_OK)
def chat_esg(payload: ChatEntrada):
    try:
        modelo = obter_modelo_sentimento()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Falha ao carregar modelo LLM local: {exc}",
        )

    df, _ = _carregar_base_noticias()
    noticias_texto: List[str] = []
    if not df.empty:
        coluna_texto = df.columns[0]
        noticias_texto = df[coluna_texto].astype(str).tolist()

    ultimas_perguntas = [m.content for m in payload.historico[-3:] if m.role == "user"]
    consulta_contextual = " ".join(ultimas_perguntas + [payload.pergunta]).strip()

    relacionadas: List[str] = []
    if noticias_texto:
        try:
            vetorizador = TfidfVectorizer()
            matriz_tfidf = vetorizador.fit_transform(noticias_texto + [consulta_contextual])
            similaridades = cosine_similarity(matriz_tfidf[-1], matriz_tfidf[:-1]).flatten()
            indices_top = similaridades.argsort()[::-1]
            relacionadas = [noticias_texto[i] for i in indices_top if similaridades[i] > 0.05][:4]
            if not relacionadas:
                relacionadas = [noticias_texto[i] for i in indices_top[:3]]
        except Exception:
            relacionadas = noticias_texto[:3]

    predicao = modelo(payload.pergunta, truncation=True, max_length=512)[0]
    tom = MAPA_SENTIMENTOS.get(predicao["label"], predicao["label"])

    system_prompt, user_prompt = _montar_prompt_esg(
        pergunta=payload.pergunta,
        noticias_contexto=relacionadas,
        historico=payload.historico,
        polaridade_consulta=tom,
    )
    resposta_llm, provedor_usado = _chamar_llm_generativo(system_prompt, user_prompt)

    if not resposta_llm:
        qtd_turnos = len([m for m in payload.historico if m.role == "user"])
        ref_memoria = (
            f"Considerando {qtd_turnos} turno(s) anterior(es) da conversa, "
            if qtd_turnos > 0
            else ""
        )
        evidencias_txt = "\n".join([f"- {n}" for n in relacionadas]) if relacionadas else "- Nenhuma evidência disponível."
        resposta_llm = (
            f"{ref_memoria}a análise sobre **{payload.pergunta}** (tom da consulta: *{tom}*) "
            f"recuperou {len(relacionadas)} manchete(s) de {len(noticias_texto)} registro(s) na base:\n"
            f"{evidencias_txt}\n\n"
            "Nota: configure a variável de ambiente `GROQ_API_KEY` para gerar respostas via LLM no Groq."
        )

    return ChatResposta(
        resposta=resposta_llm,
        modelo_gerativo=provedor_usado,
        total_noticias_base=len(noticias_texto),
        noticias_relacionadas=relacionadas,
        polaridade_consulta=tom,
    )