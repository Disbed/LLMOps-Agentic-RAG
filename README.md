# LLMOps Agentic RAG

Agente de documentação técnica sobre **FastAPI** e **CrewAI**: um pipeline multi-agente (pesquisador → escritor → revisor) com RAG, prompts versionados, rastreamento automático de experimentos, avaliação automatizada com Ragas e API REST com FastAPI.

## Arquitetura




![Fluxograma de funcionamento](/fluxo_rag_agentes_pcg.png)


Cada execução do pipeline é registrada automaticamente no **Experiment Tracking** (SQLite).

## Requisitos

- Python 3.12
- Uma chave de API do Google Gemini ([Google AI Studio](https://aistudio.google.com/))
- Docker e Docker Compose

## Instalação

### — Docker 


```bash
git clone <url-do-repositorio>
cd llmops-agentic-rag
cp .env.example .env
# edite o .env com sua chave de API (veja a seção Configuração)
docker compose up --build
```

A aplicação sobe em `http://localhost:8000`. Na primeira subida, o container indexa automaticamente a base de conhecimento — pode levar alguns minutos (baixa o modelo de embeddings local na primeira vez).


## Configuração

Todas as configurações são lidas do arquivo `.env` na raiz do projeto (veja `.env.example`).

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `GOOGLE_API_KEY` | Sim | — | Chave de API do Google Gemini |
| `GEMINI_LLM_MODEL` | Sim | `gemini/gemini-3.1-flash-lite` | Modelo usado pelos agentes (researcher/writer/reviewer) |
| `GEMINI_LLM_JUDGE` | Sim | `gemini-3.5-flash-lite` | Modelo usado como juiz na avaliação (Ragas) — separado do modelo dos agentes para não competir pela mesma cota de requisições |
| `TEMPERATURE` | Sim | `0.3` | Temperatura do LLM dos agentes |
| `RESEARCHER_PROMPT_VERSION` / `WRITER_PROMPT_VERSION` / `REVIEWER_PROMPT_VERSION` | Sim | `v1` | Versão ativa do prompt de cada agente (veja [Gerenciamento dos Prompts](#gerenciamento-dos-prompts)) |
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
| `GET` | `/trace` | Mostra o fluxo de execução dos agentes na última pergunta
| `POST` | `/config` | Atualizar as configurações do modelo e versão do prompt em tempo real
| `GET` | `/prompt-versions` | Trás as versões disponiveis do prompt
| `GET` | `/experiments` | Mostra o historico dos experimentos feitos durante o desenvolvimento
| `GET` | `/eval-report` | Métricas da avaliação do RAGAS feita da última vez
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

O relatório completo (por pergunta) é salvo em `eval/report.csv`;

**Nota sobre tempo de execução:** a avaliação completa leva ~10-15 minutos, porque cada métrica do Ragas faz múltiplas chamadas sequenciais ao modelo juiz por pergunta.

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
- **Tempo da avaliação automatizada**: ~10-15 minutos para o dataset completo, por causa da natureza sequencial de multi-chamada de várias métricas do Ragas. Rodar a avaliação completa é recomendado como etapa final, não a cada iteração de desenvolvimento.
- **Banco de Dados na Nuvem** : O Agente utiliza um banco de dados local, o que consome memoria, e em casos de muitos arquivos isso pode trazer uma latência maior no momento da busca, implementar ele em um banco vetorial na Nuvem reduziria o gasto computacional local.
- 

