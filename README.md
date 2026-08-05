# LLMOps Agentic RAG

Agente de documentação técnica sobre **FastAPI** e **CrewAI**: um pipeline multi-agente (pesquisador → escritor → revisor) com busca semântica sobre a documentação indexada, prompts versionados, rastreamento automático de experimentos, avaliação automatizada com Ragas e API REST com FastAPI.

## Arquitetura

```
Knowledge Base (knowledge_base/docs/*.md)
        │
        ▼
Embeddings locais (sentence-transformers) / Vector Store (ChromaDB)
        │
        ▼
Retriever (tool buscar_documentacao)
        │
        ▼
Prompt Registry (agents/<agente>/v{N}/config.yaml + system.md)
        │
        ▼
LLM (Gemini, via CrewAI) — Researcher → Writer → Reviewer (loop de revisão)
        │
        ▼
Evaluation (Ragas: faithfulness, relevância, groundedness, precisão)
        │
        ▼
Inference API (FastAPI) — /chat, /health, /config
        │
        ▼
Swagger / OpenAPI (/docs)
```

Cada execução do pipeline é registrada automaticamente no **Experiment Tracking** (SQLite).

## Requisitos

- Python 3.12
- Uma chave de API do Google Gemini ([Google AI Studio](https://aistudio.google.com/))
- Docker e Docker Compose (opcional, mas é a forma recomendada de rodar)

## Instalação

### Opção A — Docker (recomendado)

```bash
git clone <url-do-repositorio>
cd llmops-agentic-rag
cp .env.example .env
# edite o .env com sua chave de API (veja a seção Configuração)
docker compose up --build
```

A aplicação sobe em `http://localhost:8000`. Na primeira subida, o container indexa automaticamente a base de conhecimento — pode levar alguns minutos (baixa o modelo de embeddings local na primeira vez).

### Opção B — Ambiente local (venv)

```bash
git clone <url-do-repositorio>
cd llmops-agentic-rag
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edite o .env com sua chave de API
uvicorn app.main:app --reload
```

## Configuração

Todas as configurações são lidas do arquivo `.env` na raiz do projeto (veja `.env.example`).

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `GOOGLE_API_KEY` | Sim | — | Chave de API do Google Gemini |
| `GEMINI_LLM_MODEL` | Não | `gemini/gemini-3.1-flash-lite` | Modelo usado pelos agentes (researcher/writer/reviewer) |
| `GEMINI_LLM_JUDGE` | Não | `gemini-3.5-flash-lite` | Modelo usado como juiz na avaliação (Ragas) — separado do modelo dos agentes para não competir pela mesma cota de requisições |
| `TEMPERATURE` | Não | `0.3` | Temperatura do LLM dos agentes |
| `RESEARCHER_PROMPT_VERSION` / `WRITER_PROMPT_VERSION` / `REVIEWER_PROMPT_VERSION` | Não | `v1` | Versão ativa do prompt de cada agente (veja [Gerenciamento dos Prompts](#gerenciamento-dos-prompts)) |
| `TOP_K_DOCUMENTS` | Não | `4` | Quantos trechos o retriever busca por pergunta |
| `MAX_REVIEW_ITERATIONS` | Não | `2` | Máximo de rodadas de escrita/revisão antes de devolver a resposta mesmo sem aprovação |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | Não | `800` / `120` | Parâmetros de chunking da base de conhecimento |

O modelo de embeddings (`intfloat/multilingual-e5-base`) roda localmente — não precisa de API key nem tem limite de requisições.

## Execução

**Docker:**
```bash
docker compose up --build      # primeira vez, ou após mudar código/dependências
docker compose up              # subidas seguintes
docker compose down             # parar e remover os containers (dados em ./data são preservados)
```

**Local:**
```bash
uvicorn app.main:app --reload
```

## Utilização da API

Com a aplicação rodando, a documentação interativa (Swagger) fica em:

```
http://localhost:8000/docs
```

Todos os endpoints são utilizáveis diretamente por ali. Endpoints disponíveis:

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/chat` | Envia uma pergunta ao agente e recebe a resposta revisada (`answer`, `approved`, `iterations`) |
| `GET` | `/health` | Health check simples |
| `GET` | `/config` | Configuração ativa da aplicação (modelo, versões de prompt, parâmetros — sem expor a API key) |

Exemplo via `curl`:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Como faço uma rota assíncrona no FastAPI?"}'
```

## Gerenciamento dos Prompts

Os prompts não estão fixos no código. Cada agente (`researcher`, `writer`, `reviewer`) tem suas versões em:

```
agents/
  researcher/
    v1/
      config.yaml   # role, goal, backstory (definição do Agent no CrewAI)
      system.md     # instruções detalhadas, regras e formato de saída
  writer/
    v1/ ...
  reviewer/
    v1/ ...
```

A versão ativa de cada agente é controlada pelas variáveis `RESEARCHER_PROMPT_VERSION`, `WRITER_PROMPT_VERSION` e `REVIEWER_PROMPT_VERSION` no `.env` — a aplicação carrega a versão configurada automaticamente (`crew/prompt_loader.py`). Para criar uma nova versão, basta duplicar a pasta (ex.: `agents/writer/v2/`) com o novo conteúdo e apontar a variável de ambiente pra ela.

## Execução dos Testes de Avaliação

```bash
python -m eval.run_eval
```

O script roda o pipeline contra o conjunto de perguntas de `eval/dataset.py` (perguntas dentro do escopo da base de conhecimento e perguntas propositalmente fora do escopo, para validar que o agente recusa responder em vez de alucinar) e avalia cada resposta com [Ragas](https://docs.ragas.io/), usando um modelo separado (`GEMINI_LLM_JUDGE`) como juiz:

- **Faithfulness** — a resposta é fiel ao contexto recuperado?
- **Response Relevancy** — a resposta de fato responde à pergunta?
- **Response Groundedness** — a resposta está fundamentada no contexto?
- **Context Precision** — os trechos recuperados são relevantes?

O relatório completo (por pergunta) é salvo em `eval/report.csv`; casos com alguma métrica abaixo de 0.5 são listados no console ao final da execução.

**Nota sobre tempo de execução:** a avaliação completa leva ~20-25 minutos, porque cada métrica do Ragas faz múltiplas chamadas sequenciais ao modelo juiz por pergunta (o gargalo é latência de rede/geração, não limite de requisições). Isso é uma característica normal de avaliação com LLM-juiz, não um defeito da aplicação — veja mais em [Limitações](#limitações-e-possíveis-evoluções).

## Estrutura do Projeto

```
app/                  Configuração (config.py) e API (main.py)
crew/                 Pipeline multi-agente: vector store, embeddings, chunking,
                      prompt loader, tool de busca e orquestração (pipeline.py)
agents/               Prompt registry — config.yaml + system.md por agente/versão
knowledge_base/docs/  Documentação-fonte indexada (Markdown)
tracking/             Experiment tracking (SQLite)
eval/                 Dataset de teste e script de avaliação (Ragas)
data/                 Gerado em tempo de execução: índice vetorial (Chroma) e
                      histórico de experimentos (SQLite) — não versionado
Dockerfile / docker-compose.yml
requirements.txt
.env.example
```

## Limitações e Possíveis Evoluções

- **Comportamento do reviewer em perguntas fora do escopo**: o agente reviewer às vezes oscila (em execuções diferentes) entre aceitar uma resposta de conhecimento geral fora da base e exigir a recusa estrita — um ponto real de inconsistência de prompt a refinar.
- **Tempo da avaliação automatizada**: ~20-25 minutos para o dataset completo, por causa da natureza sequencial de multi-chamada de várias métricas do Ragas. Rodar a avaliação completa é recomendado como etapa final, não a cada iteração de desenvolvimento.

