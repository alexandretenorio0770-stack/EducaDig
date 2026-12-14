# EducaDig ESG

Aplicação *data-driven* multipágina desenvolvida em Python para monitorar temas relacionados à inclusão digital, infraestrutura educacional e **ODS 4 (Educação de Qualidade)** sob a ótica **ESG**, combinando coleta automatizada de notícias, consulta territorial (IBGE), análise de polaridade com modelo local, busca semântica com TF-IDF e assistente conversacional com Groq API.

## Estrutura do Repositório

```text
EducaDig/
├── Procfile
├── README.md
├── requirements.txt
├── main.py
├── app/
│   └── pages/
│       ├── panorama.py
│       ├── noticias.py
│       ├── gestao.py
│       ├── consumoAPI.py
│       └── assistente_ia.py
├── src/
│   ├── api_fastapi.py
│   ├── scraping_dynamic.py
│   └── api.py
├── data/
│   ├── raw/
│   │   └── noticias_esg.csv
│   └── processed/
│       └── noticias_classificadas.csv
├── docs/
│   ├── project_charter.md
│   ├── data_summary_report.md
│   ├── llm_integration.md
│   └── declaracao_uso_ia.md
└── tests/
    └── test_api.py
```

## Preparação do Ambiente Local

Acesse a pasta raiz do projeto e crie/ative o ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instale as dependências listadas em `requirements.txt` (salvo em UTF-8):

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configure a variável de ambiente da API da Groq antes de iniciar o backend:

```powershell
\$env:GROQ_API_KEY="sua_chave_groq_aqui"
```

## Execução da Aplicação

### Opção 1: Execução conjunta via Procfile

```powershell
.\.venv\Scripts\python.exe -m honcho start
```

### Opção 2: FastAPI e Streamlit em terminais separados

Na primeira subida, o modelo `pysentimiento/bertweet-pt-sentiment` será baixado do Hugging Face Hub (caso ainda não esteja em cache) e carregado no startup (*lifespan*) da API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api_fastapi:app --host 127.0.0.1 --port 8000
```

Em um segundo terminal, inicie o frontend Streamlit:

```powershell
.\.venv\Scripts\python.exe -m streamlit run main.py
```

## Principais Rotas da API (`src/api_fastapi.py`)

* **`GET /noticias`**: Retorna as notícias carregadas da base (`data/processed/noticias_classificadas.csv` ou `data/raw/noticias_esg.csv`).
* **`POST /noticias`**: Valida e persiste uma nova notícia em `data/raw/noticias_esg.csv`.
* **`POST /processar_texto`**: Classifica um texto individual com `pysentimiento/bertweet-pt-sentiment` (`POS`, `NEU`, `NEG`), confiança e interpretação ODS 4.
* **`POST /processar_lote`**: Processa a base bruta em lote e salva o resultado em `data/processed/noticias_classificadas.csv`.
* **`POST /chat_esg`**: Recupera notícias similares via `TfidfVectorizer` e `cosine_similarity`, monta o prompt com contexto e histórico e consulta o modelo `llama-3.1-8b-instant` na Groq API.

## Testes e Observações de Deploy

Para executar os testes automatizados:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

O projeto prioriza a execução local completa porque combina Selenium/WebDriver, modelo *transformers* em PyTorch e dois processos (`uvicorn` e `streamlit`), o que costuma exceder limites de memória e recursos de planos gratuitos de hospedagem em nuvem.

Artefatos metodológicos e de governança estão disponíveis em `docs/project_charter.md`, `docs/data_summary_report.md`, `docs/llm_integration.md` e `docs/declaracao_uso_ia.md`.

---

### 6. Fechamento no GitHub e Envio do PDF no Moodle

1. **Verifique se não sobraram pastas duplicadas de versões antigas (`TP1`/`TP2`) na raiz** e rode o envio final:
   ```powershell
   git status
   git add .
   git commit -m "chore: finaliza artefatos TDSP, README e ajustes da entrega final do PB"
   git push origin main
   ```

## Declaração de Integridade Acadêmica e Uso de IA

Em conformidade com as diretrizes do Projeto de Bloco, registra-se que ferramentas de Inteligência Artificial Generativa (**Google Gemini**) foram utilizadas como apoio técnico para pesquisa de modelos pré-treinados leves na Hugging Face, estruturação dos endpoints FastAPI/Pydantic, implementação da busca vetorial TF-IDF e revisão da documentação TDSP. Todo o código e os artefatos foram integrados, testados e validados localmente pelo autor.