# Getnet Multi-Agent Support

Sistema multiagente de atendimento ao cliente Getnet, executado 100% localmente com Ollama, sem APIs pagas nem chaves externas.

Vídeo de conclusão do desafio: https://youtu.be/jf8JL0Ljj4c

## Arquitetura

Fluxo de uma mensagem enviada a `POST /chat`:

1. **Router Agent** classifica a mensagem em `knowledge`, `support` ou escalonamento humano.
2. **Knowledge Agent** responde dúvidas gerais com RAG sobre a central de ajuda e o site da Getnet, e usa pesquisa web para informações externas (clima, câmbio).
3. **Customer Support Agent** executa tools sobre dados do cliente (consulta de venda e diagnóstico de terminal).
4. **Escalonamento humano** gera um ticket com protocolo `GTN-...` em `data/tickets.jsonl`.

A classificação e a execução das tools são feitas pela aplicação, não delegadas ao modelo, o que torna o comportamento mais previsível com um modelo pequeno.

**Stack:** Python 3.12, FastAPI, Ollama (`llama3.2:3b`), embeddings `nomic-embed-text`, ChromaDB e `ddgs`.

## Estrutura

- `app/main.py`: API FastAPI (`/`, `/health`, `/chat`)
- `app/agents/`: router, knowledge, support, orchestrator e escalation
- `app/prompts/`: prompts dos agentes
- `app/rag/`: ingestão, store e retriever
- `app/tools/`: pesquisa web e tools de suporte
- `app/static/index.html`: interface de chat
- `tests/`: testes automatizados

## Pré-requisitos

- Python 3.12 (a imagem Docker usa `python:3.12-slim`)
- Docker Desktop
- Ollama instalado no host

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

## Como executar

### 1. Criar a base de conhecimento (uma vez)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.rag.ingest
```

### 2a. Com Docker

```powershell
docker compose up -d --build
```

O container acessa o Ollama do host em `http://host.docker.internal:11434`. Os volumes `./chroma_db` (base vetorial) e `./data` (tickets) persistem entre execuções.

### 2b. Localmente

```powershell
uvicorn app.main:app --reload
```

Acesse `http://localhost:8000` (chat) ou `http://localhost:8000/docs` (Swagger).

## API

```powershell
$body = @{ message = "Como acompanho uma venda?"; user_id = "cliente1988" } | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/chat -Method Post -Body $body -ContentType "application/json; charset=utf-8"
```

Limites: `message` até 2000 caracteres e `user_id` até 100.

## RAG

A ingestão parte de URLs iniciais (central Get Ajuda e páginas de soluções), usa o `sitemap.xml` e segue links permitidos até 60 páginas. O texto é extraído com trafilatura, dividido em chunks de 600 caracteres com sobreposição de 80 e indexado no ChromaDB com embeddings locais.

## Testes

```powershell
python -m pytest -q
```

## Limitações

- O **confidence** do Knowledge Agent é o melhor score de similaridade da busca, não uma medida de correção da resposta.
- O Support Agent usa **dados fictícios** (cliente `cliente1988`, vendas de demonstração).
- O modelo local de 3B pode misturar informações de fontes diferentes e é lento em CPU.
- O conteúdo do RAG depende do site da Getnet no momento da ingestão, onde nota-se oportunidades de melhoria e variedade no conteúdo.