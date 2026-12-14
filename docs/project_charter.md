# Project Charter — EducaDig ESG

## 1. Visão Geral e Problema de Negócio
Organizações do terceiro setor, gestores públicos e equipes de sustentabilidade corporativa (ESG) enfrentam dificuldade para acompanhar, de forma contínua e estruturada, a situação de conectividade, infraestrutura digital e inclusão escolar na educação básica. As informações costumam ficar dispersas em portais de notícias, relatórios setoriais e bases territoriais públicas, o que atrasa a identificação de demandas urgentes e de iniciativas bem-sucedidas.

O **EducaDig ESG** aborda esse problema por meio de uma aplicação *data-driven* local e multipágina que integra coleta automatizada de notícias via Selenium, consulta de dados territoriais oficiais via API do IBGE, mineração de texto, classificação de polaridade com modelo local (`pysentimiento/bertweet-pt-sentiment`), busca semântica via TF-IDF e um assistente conversacional apoiado por LLM generativo via Groq (`llama-3.1-8b-instant`).

## 2. Alinhamento com ESG e Agenda 2030 (ODS 4)
* **ODS 4 (Educação de Qualidade):** Apoia o monitoramento de temas ligados à inclusão digital, infraestrutura escolar, equidade no acesso e políticas educacionais.
* **Pilar Social (S):** Ajuda a identificar lacunas educacionais e iniciativas relevantes para orientar ações sociais, parcerias e investimentos direcionados.
* **Pilar de Governança (G):** Promove rastreabilidade por meio de schemas `Pydantic`, persistência estruturada em arquivos CSV, tratamento explícito de erros HTTP (`400`, `404`, `422`, `500`, `503`) e testes automatizados com `pytest`.

## 3. Escopo e Entregáveis
* **Coleta e Persistência:** Raspagem de notícias sobre o tema na base bruta (`data/raw/noticias_esg.csv`), cadastro via `POST /noticias` e leitura via `GET /noticias`.
* **Processamento e IA:** Classificação individual (`POST /processar_texto`) e em lote (`POST /processar_lote`) gerando `data/processed/noticias_classificadas.csv`, além de consulta conversacional (`POST /chat_esg`) combinando recuperação TF-IDF, histórico da sessão e prompt estruturado para a Groq API.
* **Interface e Documentação:** Dashboard multipágina em Streamlit (`st.navigation`), orquestração com `Procfile`, `requirements.txt` em UTF-8 e artefatos metodológicos em `docs/`.

## 4. Metas e Métricas de Sucesso
* **Cobertura de dados:** Manter base inicial coletada e enriquecida disponível no repositório para execução imediata na correção local.
* **Latência e estabilidade:** Carregar o modelo de polaridade uma única vez no ciclo de vida (`lifespan`) da API FastAPI e responder requisições dentro de prazos compatíveis com uso interativo.
* **Replicabilidade:** Permitir a execução local completa a partir do `README.md` e do `requirements.txt` sem caminhos absolutos fixos da máquina de desenvolvimento.