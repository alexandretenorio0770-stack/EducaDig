# Integração de Modelos e Justificativa Técnica — EducaDig ESG

## 1. Arquitetura Híbrida de IA
O projeto separa duas funções distintas para equilibrar custo, desempenho local e qualidade de geração textual:
1. **Classificação de Polaridade Local (`pysentimiento/bertweet-pt-sentiment`):** Executado localmente via `transformers.pipeline` e carregado no `lifespan` da API FastAPI para rotular textos individuais e lotes (`POS`, `NEU`, `NEG`) com escore de confiança.
2. **Assistente Conversacional com Contexto (`Groq API` — `llama-3.1-8b-instant`):** Combina recuperação lexical por `TfidfVectorizer` e similaridade do cosseno (`cosine_similarity`) sobre a base de notícias, histórico recente da conversa e instrução de sistema/usuário voltada a ESG e ODS 4 para produzir respostas discursivas.

## 2. Comparação com Alternativas
* **vs. Modelos generativos pesados locais (ex.: modelos de 7B–70B parâmetros rodando apenas em CPU):** Modelos generativos maiores exigem bastante memória RAM, disco e tempo de inferência em CPU doméstica, podendo tornar o ambiente lento junto com Streamlit e FastAPI. Manter a classificação em um modelo leve especializado (`bertweet-pt-sentiment`) e delegar a geração longa ao `llama-3.1-8b-instant` via Groq oferece resposta rápida sem sobrecarregar a estação local.
* **vs. Uso exclusivo de APIs pagas sem modelo local:** Depender apenas de API externa para toda classificação de lote aumenta o custo recorrente e o tráfego de rede em processamentos repetidos. O modelo local garante classificação em lote previsível sem custo por requisição.
* **vs. Resposta montada apenas por template/concatenação sem LLM generativo:** Montar respostas apenas colando manchetes recuperadas via TF-IDF atende à busca, mas não sintetiza relações entre evidências, histórico da conversa e implicações para ESG/ODS 4. O prompt estruturado enviado à Groq resolve essa limitação.

## 3. Licenciamento e Considerações de Uso
* **`pysentimiento/bertweet-pt-sentiment`:** Disponibilizado no Hugging Face Hub sob licença **MIT**, permitindo uso acadêmico e de desenvolvimento mediante respeito aos termos da licença e da base de origem.
* **Groq API (`llama-3.1-8b-instant`):** Sujeito aos termos de serviço e políticas de uso da Groq, bem como à licença do modelo Llama 3.1 aplicável ao provedor. A chave `GROQ_API_KEY` deve ser fornecida via variável de ambiente sem ser versionada no repositório.