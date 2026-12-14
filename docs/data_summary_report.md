# Data Summary Report — EducaDig ESG

## 1. Fontes de Dados
* **Notícias ESG / Educação (Web Scraping e API):** Manchetes e metadados coletados dinamicamente com Selenium a partir do Observatório do Terceiro Setor e armazenados em `data/raw/noticias_esg.csv`, com possibilidade de inclusão de novos registros via `POST /noticias` e upload/download de CSV na interface Streamlit.
* **Dados Territoriais (API Pública do IBGE):** Consulta em tempo real de informações geográficas e demográficas para contextualização territorial no dashboard.
* **Base Enriquecida (Processamento NLP):** Saída gerada pelo endpoint `POST /processar_lote` em `data/processed/noticias_classificadas.csv`, adicionando polaridade (`POS`, `NEU`, `NEG`), interpretação associada ao ODS 4 e pontuação de confiança.

## 2. Preparação e Qualidade dos Dados
* **Padronização e Limpeza:** Leitura com codificação UTF-8, tratamento de valores ausentes (`fillna("")`) e validação de campos de entrada via `Pydantic` (tamanho mínimo/máximo e tipos).
* **Análise Textual:** Extração de tokens em letras minúsculas, remoção explícita de *stopwords* em português antes da contagem de frequência e da geração da nuvem de palavras, cálculo do Top 10 de termos e recorte complementar pela extensão das manchetes.
* **Observações de Domínio:** Manchetes jornalísticas descritivas tendem a apresentar classificação neutra (`NEU`) no modelo de polaridade treinado em textos curtos de redes sociais, enquanto textos com carga avaliativa explícita tendem a se distribuir entre `POS` e `NEG`.

## 3. Riscos e Limitações dos Dados
* **Dependência de estrutura HTML externa:** Mudanças no layout do portal monitorado podem exigir ajustes nos seletores do scraper Selenium.
* **Volume e viés da amostra:** O recorte coletado reflete o foco editorial da fonte raspada e o período da coleta, devendo ser interpretado como apoio exploratório e não como censo exaustivo.