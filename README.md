# Engine Assíncrona para Webcomics Interativas

Protótipo do TGI **Arquitetura Assíncrona e Gerenciamento de Memória no Consumo de Mídia Sob Demanda**, utilizado para comparar o carregamento imediato e sob demanda de imagens em um leitor vertical de webcomics.

## Stack

- Back-end em Python, FastAPI, Uvicorn, Motor, PyMongo e Pydantic 2.
- MongoDB para os metadados. Os arquivos de imagem são servidos pela FastAPI em `/static/`.
- Front-end em HTML, CSS e JavaScript, com paginação e IntersectionObserver.

## Pré-requisitos

- Python 3.12 de 64 bits recomendado. A reprodução dos JPEGs foi validada com Python 3.12.6 no Windows.
- MongoDB Community Server instalado e acessível. O comando `mongod` deve estar no PATH, ou ser chamado pelo caminho da instalação escolhida pelo desenvolvedor.
- Git para clonar e um navegador com IntersectionObserver, como Google Chrome.
- Node.js 18+ para executar a suíte JavaScript. O leitor usa JavaScript diretamente, sem build ou `npm install`.

`requirements.txt` fixa as dependências diretas da aplicação na combinação validada. `requirements-dev.txt` inclui a aplicação e HTTPX para testes com `unittest`. `requirements-experiment.txt` inclui a aplicação e Pillow 12.0.0 para gerar/verificar JPEGs. Instale o arquivo correspondente ao trabalho que pretende executar.

## Executar no Windows

Clone o repositório e crie um ambiente virtual no PowerShell. Todos os comandos seguintes partem da raiz do projeto.

```powershell
git clone https://github.com/Juli-oCosta/async-webcomic-engine.git
cd async-webcomic-engine
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

Se `py` estiver indisponível e `python --version` indicar a versão desejada, use `python -m venv .venv`. Reutilize um ambiente existente quando adequado. Se a ativação estiver bloqueada pelo PowerShell, substitua `python` nos comandos abaixo por `.\.venv\Scripts\python.exe`. Para usar um ambiente chamado `venv`, substitua o diretório no comando. Isso evita depender da ativação ou do Python global.

## MongoDB e configuração

Se o MongoDB já estiver em execução como serviço local, use essa instância. Como alternativa, abra outro PowerShell na raiz e inicie um processo manual em um diretório local de dados, ignorado pelo Git.

```powershell
New-Item -ItemType Directory -Path .\data\mongodb -Force | Out-Null
mongod --dbpath .\data\mongodb --bind_ip 127.0.0.1 --port 27017
```

Mantenha esse terminal aberto. Se `mongod` não estiver no PATH, use `& "CAMINHO_DA_INSTALACAO\bin\mongod.exe"` com os mesmos argumentos. A instalação do servidor é independente dos pacotes Python.

A API usa `mongodb://localhost:27017` e `webcomics_db` por padrão. Ela lê `MONGO_URL` e `MONGO_DB_NAME` do ambiente ou do `.env` na raiz, com prioridade para as variáveis do terminal. Os scripts de cadastro usam a mesma regra para `MONGO_URL`, e o banco é escolhido pelo argumento `--database`, sujeito às verificações de segurança de cada script.

Para criar uma configuração local a partir do exemplo, preservando um `.env` existente:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edite o arquivo conforme sua conexão. `.env` e suas variantes locais ficam ignorados pelo Git. Para definir a configuração apenas no terminal:

```powershell
$env:MONGO_URL = "mongodb://localhost:27017"
$env:MONGO_DB_NAME = "webcomics_db"
```

Com o banco escolhido, inicie a execução normal:

```powershell
python -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

Abra o [leitor](http://127.0.0.1:8765/reader), a [documentação Swagger](http://127.0.0.1:8765/docs) ou o [ping do banco](http://127.0.0.1:8765/api/db-check). Um banco novo terá catálogo vazio. Ctrl+C encerra o servidor. A seção seguinte prepara conteúdo de demonstração.

## Demonstrar o protótipo funcional

Com o MongoDB em execução, prepare o catálogo de demonstração antes de iniciar o servidor. O script grava somente no banco indicado e gera os SVGs da demonstração.

```powershell
# Gera 12 imagens SVG sintéticas e prepara somente o banco de demonstração.
python -B scripts/seed_database.py --database tgi_demo_local

# Estas variáveis valem para o terminal atual; não edite seu banco permanente.
$env:MONGO_URL = "mongodb://localhost:27017"
$env:MONGO_DB_NAME = "tgi_demo_local"
python -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

Abra o [leitor local](http://127.0.0.1:8765/reader). O catálogo abre **O farol e a maré**, com oito páginas no primeiro capítulo, um segundo capítulo vazio e quatro páginas no terceiro. **Caderno em branco** demonstra uma obra sem capítulos. O script usa IDs e imagens determinísticos e substitui seus registros identificados ao ser repetido. Recusa nomes fora de `tgi_demo_*` e bancos existentes sem a identificação da demonstração. Reserve `tgi_demo_local` para essa finalidade.

`frontend/demo/manifest.json` identifica os 12 arquivos e seus hashes. São imagens vetoriais pequenas de demonstração, não uma massa de imagens pesadas para benchmark. As datas dos registros sintéticos são fixas. Não usar essa demonstração como prova de ganho de memória ou latência.

Com esse banco, os modos podem ser conferidos em [convencional](http://127.0.0.1:8765/reader?mode=conventional) e [otimizado](http://127.0.0.1:8765/reader?mode=optimized). Ambos abrem o primeiro capítulo de demonstração. `/reader` mantém o catálogo e a navegação originais.

## Preparar os cenários científicos

O conjunto JPEG fica em `frontend/experiment-v1/`, incluindo `manifest.json`. Esse diretório é gerado localmente e está ignorado pelo Git. Instale o codificador fixado e gere primeiro 50 imagens, verificando a reprodução, e depois amplie para 100.

```powershell
python -m pip install -r requirements-experiment.txt
python -B scripts/prepare_experiment.py generate --count 50
python -B scripts/prepare_experiment.py verify --count 50 --reproduce
python -B scripts/prepare_experiment.py generate --count 100
python -B scripts/prepare_experiment.py verify --count 100 --reproduce
```

O script também aceita `--count 20`. Ele preserva os arquivos existentes e amplia o manifesto. Se já houver 100 arquivos, pedir 50 mantém o conjunto completo e verifica todos os registros existentes. `verify --reproduce` regenera os bytes em memória e compara com os arquivos, sem regravá-los.

O conjunto usa semente 20261110, JPEG de 1200 × 1800 pixels, qualidade 88 e subamostragem 0. Os 100 arquivos validados somam 107.740.994 bytes, aproximadamente 102,75 MiB. O manifesto registra versões do codificador, dimensões, ordem, tamanhos, URLs e SHA-256. A reprodução byte a byte depende também da versão de Python, do Pillow e da biblioteca JPEG. Confira os hashes antes de usar outra plataforma para repetir medições.

O cadastro exige todos os 100 arquivos, mesmo quando a intenção é ler apenas o capítulo de 50 páginas. Ele prepara os três capítulos de uma vez, reutilizando os mesmos arquivos nos prefixos de 20, 50 e 100 páginas.

```powershell
$env:MONGO_URL = "mongodb://localhost:27017"
python -B scripts/prepare_experiment.py seed --database tgi_demo_experiment_v1
$env:MONGO_DB_NAME = "tgi_demo_experiment_v1"
python -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
```

O único nome aceito para esse cadastro é `tgi_demo_experiment_v1`. Um banco vazio recebe uma obra, três capítulos e 170 referências para os 100 JPEGs compartilhados. Reexecutar sobre um banco completo e idêntico retorna `already_verified`, com verificação somente de leitura. Um banco divergente, não identificado ou incompleto é recusado e exige revisão manual. Preserve os arquivos e o banco usados no artigo.

### Acessar os capítulos experimentais

| Páginas | ID do capítulo | Convencional | Otimizado |
| --- | --- | --- | --- |
| 20 | `820000000000000000000014` | [Abrir](http://127.0.0.1:8766/reader?mode=conventional&chapter=820000000000000000000014) | [Abrir](http://127.0.0.1:8766/reader?mode=optimized&chapter=820000000000000000000014) |
| 50 | `820000000000000000000032` | [Abrir](http://127.0.0.1:8766/reader?mode=conventional&chapter=820000000000000000000032) | [Abrir](http://127.0.0.1:8766/reader?mode=optimized&chapter=820000000000000000000032) |
| 100 | `820000000000000000000064` | [Abrir](http://127.0.0.1:8766/reader?mode=conventional&chapter=820000000000000000000064) | [Abrir](http://127.0.0.1:8766/reader?mode=optimized&chapter=820000000000000000000064) |

Inclua `chapter` ao usar o banco experimental. Sem ele, o leitor tenta abrir o ID da demonstração SVG, que pertence a outro banco. Os modos obtêm todos os metadados e montam as mesmas figuras. O convencional atribui todos os `src` após a preparação. O otimizado os atribui por IntersectionObserver, com `rootMargin` de `500px 0px`.

Mantenha o MongoDB e a FastAPI em execução. A porta 8766 é uma convenção dos exemplos e pode ser alterada em `--port`, ajustando também as URLs. Para trocar de banco, encerre o servidor e inicie outro processo com `MONGO_DB_NAME` desejado. Abra um terminal novo ou remova as variáveis com `Remove-Item Env:MONGO_URL, Env:MONGO_DB_NAME -ErrorAction SilentlyContinue` para voltar à configuração do `.env` ou aos padrões.

## Implementado

- `/`: resposta inicial da API.
- `/api/status`: confirma que o processo da API responde; não verifica o banco.
- `/api/db-check`: executa um ping real; retorna 200 em sucesso ou 503 em falha/tempo excedido. A espera do ping é limitada a cinco segundos e a resposta não expõe detalhes internos da conexão.
- `POST /api/comics`: cadastra uma obra validada e retorna 201, com `id` e `mensagem`, preservando o contrato iniciado por Julio.
- Se o driver rejeitar um documento grande demais, o cadastro retorna 413. Esse tratamento não é um limite de tamanho do corpo HTTP: a requisição ainda é recebida e validada antes da tentativa de gravação.
- `GET /api/comics`: retorna uma lista de até 100 obras ordenada por `id`. Aceita `limit` entre 1 e 100 e `after` com o ID da última obra recebida, para continuar a leitura sem carregar o catálogo inteiro. Dados inválidos retornam 422; falhas do banco retornam 503.
- `GET /api/comics/{comic_id}`: retorna uma única obra pelo ID recebido no cadastro ou na listagem, com os mesmos campos de um item do catálogo. Retorna 404 se a obra não existir, 422 se o ID não for um ObjectId de 24 caracteres hexadecimais e 503 se o banco estiver indisponível. Exemplo: `GET /api/comics/507f1f77bcf86cd799439011` (use o ID de uma obra cadastrada).
- `POST /api/comics/{comic_id}/chapters`: cadastra um capítulo de uma obra existente. O corpo contém `chapter_number` (inteiro positivo) e `title` (não vazio). Retorna 201 com o capítulo criado, 404 para obra inexistente, 409 para número repetido na mesma obra, 422 para entrada inválida, 413 para documento grande demais ou 503 para falha de banco/preparação do índice.
- `GET /api/comics/{comic_id}/chapters`: lista metadados de capítulos por número, com `limit` de 1 a 100 e cursor numérico `after`. Distingue obra inexistente (404) de obra sem capítulos (lista vazia).
- `POST /api/chapters/{chapter_id}/pages`: grava uma referência de imagem com número e dimensões, vinculada a capítulo existente; numeração duplicada no capítulo retorna 409.
- `GET /api/chapters/{chapter_id}/pages`: lista páginas em ordem, com `limit` de 1 a 100 e cursor numérico `after`; consulta sempre limitada ao capítulo.
- `/reader` e `/static/...`: leitor e arquivos de `frontend/`. Paginação de metadados, imagens próximas da tela, troca de capítulo e estados vazios/falhas visíveis. Ver [contrato de leitura](docs/API-LEITURA.md).
- Um cliente MongoDB por ciclo de execução da aplicação, compartilhado entre requisições e fechado no encerramento pelo lifespan do FastAPI.
- Schemas de obra, capítulo e página com validação de textos obrigatórios, numeração positiva e datas com fuso horário. Campos desconhecidos são rejeitados para detectar erros de digitação.

As coleções selecionadas são `catalogs`, `chapters` e `pages`. Selecioná-las no driver não cria documentos nem índices no MongoDB.

## Cadastrar um capítulo

Depois de cadastrar uma obra, envie `POST /api/comics/ID_DA_OBRA/chapters` com:

```json
{"chapter_number": 1, "title": "O começo"}
```

O servidor define `comic_id`, `created_at` em UTC e `initial_pages: []`, e devolve esses campos junto com `id`, `chapter_number` e `title`. O vínculo vem da URL. Depois, cadastre páginas por `POST /api/chapters/{chapter_id}/pages`, conforme o [contrato de leitura](docs/API-LEITURA.md).

Capítulos são documentos separados da obra. Antes da primeira gravação por execução da API, é preparado um índice único em `(comic_id, chapter_number)`. Isso impede duplicatas também sob requisições simultâneas; obras diferentes podem ter o mesmo número de capítulo. A primeira gravação pode custar mais pela preparação do índice e deve ficar fora das medições de carga já aquecida. Consulte os [índices únicos do MongoDB](https://www.mongodb.com/docs/manual/core/index-unique/).

Se houver dados antigos duplicados, o MongoDB recusará a criação do índice e a rota retornará 503 até esses dados serem revisados. A aplicação não remove dados automaticamente. Não remova esse índice durante a execução da API.

## Modelagem e Subset Pattern

`ComicSchema` guarda os metadados da obra. `ChapterSchema` referencia a obra por `comic_id` e mantém o campo `initial_pages` iniciado por Julio. A quantidade desse subconjunto ainda será definida com as rotas de capítulos e os testes de leitura: o schema não impõe um limite fixo de três páginas nem uma sequência específica. Cada página exige numeração inteira positiva e referência de imagem não vazia.

`PageSchema` representa uma referência de imagem com número de página. `PageDocumentSchema` acrescenta `chapter_id` para armazenar páginas na coleção separada. As referências podem ser URLs ou caminhos relativos; não representam o conteúdo binário das imagens.

O protótipo armazena as páginas separadamente em `pages`, sem anexar uma lista crescente ao capítulo. O campo `initial_pages` permanece vazio nos capítulos criados pela API: a sincronização do subconjunto não foi implementada nem é necessária para este fluxo. Uma projeção reduz os campos retornados por uma consulta, mas não contorna o limite de 16 MiB do documento armazenado. Consulte o [Subset Pattern do MongoDB](https://www.mongodb.com/docs/manual/data-modeling/design-patterns/group-data/subset-pattern/).

Os cadastros de obras, capítulos e páginas validam os dados com Pydantic. As novas referências têm limite de 2048 caracteres, dimensões explícitas e uma página por documento; as consultas têm limite por requisição. A validação de esquema diretamente no MongoDB e a sincronização do subconjunto permanecem pendentes. O índice único `(chapter_id, page_number)` protege a numeração também sob escrita concorrente. Consulte o contrato para os limites e códigos de resposta.

## Paginação do catálogo

A primeira chamada pode ser `GET /api/comics?limit=20`. Para continuar, use `GET /api/comics?limit=20&after=ID_DA_ULTIMA_OBRA`. O formato continua sendo uma lista JSON. Uma lista vazia indica o fim; se vierem menos itens que o limite, não há mais resultados naquele momento.

O cursor é um ObjectId de 24 caracteres hexadecimais. A consulta usa o índice nativo de `_id`, com ordenação crescente; não é uma ordenação por título. Cadastros feitos durante a navegação podem aparecer nas páginas seguintes. Não se trata de uma fotografia fixa do catálogo.

Nas novas rotas de leitura, os cursores seguem o número do capítulo/página. As respostas incluem `chapter_number_text` ou `page_number_text`, com os dígitos exatos em texto para uso no leitor e em `after`; os campos numéricos e o cadastro int64 anterior foram preservados. Isso evita perda de precisão no JavaScript para números altos. Ver [contrato de leitura](docs/API-LEITURA.md#numeração-exata-no-leitor-r2).

As rotas de cadastro ainda não possuem autenticação: o servidor permanece voltado ao laboratório local do TGI.

## Testes

```powershell
python -m pip install -r requirements-dev.txt -r requirements-experiment.txt
python -m pip check
$env:RUN_MONGO_TESTS = "0"
python -B -m unittest discover -s tests -v
node tests/test_reader_regressions.cjs
```

Os testes unitários usam banco simulado para validar contratos HTTP, paginação, concorrência e schemas. Os sete testes do gerador usam arquivos temporários e verificam expansão, integridade e reprodução. A suíte tem 71 testes Python, dos quais três integrações são ignoradas com `RUN_MONGO_TESTS=0`, e 25 regressões JavaScript. Instalar somente `requirements-dev.txt` permite testar a aplicação, mas os sete testes do gerador serão ignorados se Pillow estiver ausente. Usa-se `unittest`, sem dependência de pytest.

O TestClient do Starlette 1.6.0 aceita HTTPX 0.28.1 por fallback e emite um aviso de depreciação citando `httpx2`. Os testes de concorrência também importam `httpx` diretamente. Essa combinação foi mantida e fixada para reproduzir o ambiente validado. Instalar `httpx2` por conta própria altera o cliente escolhido pelo TestClient.

Para validar também cadastro e leitura reais, com MongoDB em `localhost:27017`:

```powershell
$env:RUN_MONGO_TESTS = "1"
python -B -m unittest discover -s tests -v
Remove-Item Env:RUN_MONGO_TESTS
```

O teste de integração cria um banco temporário com nome aleatório, cadastra 105 obras pela API, verifica a leitura em lotes e remove apenas esse banco ao terminar. Não usa `webcomics_db`.

Também verifica a rejeição de um documento grande demais. O teste unitário de concorrência verifica se duas requisições conseguem aguardar operações de banco simultaneamente, com banco simulado; não mede throughput nem demonstra ganho de desempenho.

Outro teste de integração cadastra capítulos em banco temporário e dispara duas tentativas simultâneas para o mesmo número na mesma obra: uma deve retornar 201 e a outra 409. Também verifica que o mesmo número em outra obra é aceito e que uma obra inexistente não recebe capítulos.

O teste integrado do leitor cobre ordem/paginação de capítulos e páginas, isolamento entre pais, estado vazio e duas tentativas simultâneas de cadastrar a mesma página (201 e 409). Também usa banco temporário aleatório, removido ao terminar. Testes de arquivos estáticos verificam que o leitor responde e que `/static/` não expõe arquivos do repositório fora de `frontend/`. O navegador real é uma etapa de verificação separada de TestClient.

As regressões de numeração exata e recuperação de mensagens do leitor podem ser executadas, com Node.js disponível, por `node tests/test_reader_regressions.cjs`. O script usa o JavaScript real em um DOM/fetch simulado; não é teste de navegador ou de desempenho. Node é usado apenas por esse teste, sem etapa de build ou dependência nova para executar o protótipo.

## Solução de problemas

| Sintoma | Verificação |
| --- | --- |
| `ModuleNotFoundError` ou erro citando `httpx2` | Use o Python do ambiente onde instalou as dependências. Execute `python -m pip install -r requirements-dev.txt -r requirements-experiment.txt` e `python -m pip check`. Confira a combinação fixada, em vez de instalar pacotes de nomes parecidos. |
| Pillow ausente | Instale `requirements-experiment.txt` no mesmo ambiente usado por `prepare_experiment.py`. |
| HTTP 503 ou `ServerSelectionTimeoutError` | Confirme o processo `mongod`, a URI `MONGO_URL`, a porta e eventual autenticação. Consulte `/api/db-check`. `/api/status` verifica somente a API. |
| Catálogo vazio ou capítulo 404 | Confirme o banco selecionado e o cadastro correspondente. No banco experimental, use o ID explícito na URL. |
| Imagem 404 | Gere os arquivos no clone atual. O MongoDB armazena URLs, enquanto os JPEGs ignorados pelo Git precisam existir em `frontend/experiment-v1/`. |
| Manifesto, hashes ou banco divergentes | Preserve a massa original e confira as versões e o banco selecionado. O script interrompe a operação para permitir revisão. |
| Porta ocupada | Escolha outra porta em `--port` e ajuste as URLs do navegador. |
| Ativação bloqueada ou comando `python` errado | Use `.\.venv\Scripts\python.exe` explicitamente. `python -c "import sys; print(sys.executable)"` mostra o interpretador em uso. |

## Limites da reprodução científica

A versão local foi usada nos experimentos do artigo, conforme informado pela equipe. O procedimento acima reproduz a preparação funcional. Replicar medições requer também as versões e condições do protocolo, como navegador, hardware, cache, viewport, CPU e rede. Registre o perfil efetivo do Lighthouse ao medir LCP e TBT. O JS Heap cobre apenas parte da memória do navegador e TBT caracteriza bloqueio laboratorial. Os dois modos mantêm imagens no DOM durante o capítulo, e o efeito sobre memória deve ser sustentado pelos resultados coletados. Consulte o [registro técnico](docs/STATUS_TGI.md).

O Motor foi mantido nesta etapa para preservar a stack atual. Sua [documentação oficial](https://motor.readthedocs.io/en/stable/) recomenda a migração para PyMongo Async; essa mudança deve ser planejada antes de ampliar a camada de persistência.

---
Desenvolvido por Julio Cesar Costa Rodrigues e Victor Hugo Bernardo da Costa.
Ciência da Computação (UNICSUL), 2026.
