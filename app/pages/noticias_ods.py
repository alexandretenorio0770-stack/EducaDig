import re
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from wordcloud import WordCloud

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_PROCESSED = RAIZ_PROJETO / "data" / "processed" / "noticias_classificadas.csv"
CAMINHO_RAW = RAIZ_PROJETO / "data" / "raw" / "noticias_esg.csv"

STOPWORDS_PT = {
    "a", "as", "o", "os", "um", "uma", "uns", "umas",
    "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas",
    "por", "para", "com", "sem", "sob", "sobre", "entre", "ate", "até",
    "apos", "após", "e", "ou", "mas", "que", "se", "nao", "não",
    "mais", "menos", "muito", "muita", "muitos", "muitas",
    "ja", "já", "tambem", "também", "so", "só", "como", "quando",
    "onde", "qual", "quais", "quem", "seu", "sua", "seus", "suas",
    "esse", "essa", "esses", "essas", "este", "esta", "estes", "estas",
    "aquele", "aquela", "aqueles", "aquelas", "isso", "isto", "aquilo",
    "ao", "aos", "foi", "sao", "são", "era", "eram", "ser", "estar",
    "ter", "tem", "tinha", "ha", "há", "pelo", "pela", "pelos", "pelas",
    "num", "numa", "nuns", "numas", "pra", "pro", "pros", "pras",
}


def detectar_coluna_texto(df: pd.DataFrame) -> str:
    candidatas = ["titulo", "manchete", "texto", "noticia", "notícia", "title"]
    for col in candidatas:
        if col in df.columns:
            return col
    return df.columns[0]


@st.cache_data
def carregar_noticias_df() -> tuple[pd.DataFrame, str]:
    caminho = CAMINHO_PROCESSED if CAMINHO_PROCESSED.exists() else CAMINHO_RAW
    if not caminho.exists():
        return pd.DataFrame(), ""
    df = pd.read_csv(caminho, encoding="utf-8").fillna("")
    return df, caminho.name


def extrair_tokens_sem_stopwords(textos: list[str]) -> list[str]:
    tokens = []
    for texto in textos:
        palavras = re.findall(r"[a-zà-ú]{3,}", str(texto).lower())
        tokens.extend([p for p in palavras if p not in STOPWORDS_PT])
    return tokens


def renderizar_pagina_noticias():
    st.title("Notícias e Análise Temática (ODS 4 / ESG)")

    df, fonte = carregar_noticias_df()
    if df.empty:
        st.warning("Nenhuma notícia encontrada em `data/processed/` ou `data/raw/`.")
        return

    col_texto = detectar_coluna_texto(df)
    st.caption(f"Base carregada: `{fonte}` | Total de registros: **{len(df)}**")

    # Filtro opcional por sentimento caso a coluna exista
    df_filtrado = df.copy()
    if "sentimento" in df.columns:
        opcoes_sent = ["Todos"] + sorted(df["sentimento"].astype(str).unique().tolist())
        escolha_sent = st.selectbox("Filtrar por polaridade", opcoes_sent)
        if escolha_sent != "Todos":
            df_filtrado = df_filtrado[df_filtrado["sentimento"].astype(str) == escolha_sent]

    textos = df_filtrado[col_texto].astype(str).tolist()
    tokens = extrair_tokens_sem_stopwords(textos)

    # Estatísticas calculadas sobre o texto
    total_palavras_brutas = sum(len(re.findall(r"[a-zà-ú]+", t.lower())) for t in textos)
    total_tokens_validos = len(tokens)
    vocabulario_unico = len(set(tokens))

    c1, c2, c3 = st.columns(3)
    c1.metric("Manchetes exibidas", len(textos))
    c2.metric("Palavras válidas (sem stopwords)", total_tokens_validos)
    c3.metric("Termos únicos (vocabulário)", vocabulario_unico)

    if not tokens:
        st.info("Não há termos suficientes após a remoção das stopwords para gerar estatísticas ou nuvem.")
    else:
        col_esq, col_dir = st.columns([1.1, 1])

        # Top 10 termos calculados sobre o texto já limpo
        with col_esq:
            st.subheader("Top 10 Termos Mais Frequentes")
            top_10 = Counter(tokens).most_common(10)
            df_top = pd.DataFrame(top_10, columns=["Termo", "Frequência"])
            st.dataframe(df_top, use_container_width=True, hide_index=True)
            st.bar_chart(df_top.set_index("Termo"))

        # Nuvem de palavras construída diretamente a partir dos tokens já filtrados
        with col_dir:
            st.subheader("Nuvem de Palavras")
            texto_limpo_para_nuvem = " ".join(tokens)
            wc = WordCloud(
                width=800,
                height=420,
                background_color="white",
                stopwords=STOPWORDS_PT,
                collocations=False,
            ).generate(texto_limpo_para_nuvem)

            fig, ax = plt.subplots(figsize=(8, 4.2))
            ax.imshow(wc, interpolation="bilinear")
            ax.axis("off")
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

    st.divider()

    # Recorte analítico adicional além da contagem de sentimentos
    st.subheader("Recorte Analítico Complementar: Extensão das Manchetes")
    comprimentos = pd.Series([len(t.split()) for t in textos], name="qtd_palavras")
    if not comprimentos.empty:
        faixas = pd.cut(
            comprimentos,
            bins=[0, 8, 15, 200],
            labels=["Curta (até 8 palavras)", "Média (9 a 15 palavras)", "Longa (16+ palavras)"],
        )
        df_faixas = faixas.value_counts().reindex(
            ["Curta (até 8 palavras)", "Média (9 a 15 palavras)", "Longa (16+ palavras)"],
            fill_value=0,
        )
        st.bar_chart(df_faixas)
        st.caption(
            f"Média de extensão das manchetes: **{comprimentos.mean():.1f} palavras** "
            f"(sobre {total_palavras_brutas} palavras brutas analisadas)."
        )

    st.subheader("Manchetes da Base")
    cols_exibir = [col_texto] + [c for c in ["sentimento", "confianca", "fonte", "url"] if c in df_filtrado.columns and c != col_texto]
    st.dataframe(df_filtrado[cols_exibir], use_container_width=True, hide_index=True)


renderizar_pagina_noticias()