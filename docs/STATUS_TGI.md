# Status técnico do TGI-2

## Visão geral

**Arquitetura Assíncrona e Gerenciamento de Memória no Consumo de Mídia Sob Demanda.** O protótipo usa Python, FastAPI, Uvicorn, Pydantic, MongoDB via Motor e HTML/CSS/JavaScript para ler webcomics na vertical. O objetivo experimental é comparar estratégias de carregamento de imagens em condições equivalentes. O prazo original do Full Paper de 12 a 16 páginas no template SBC foi **13/11/2026**, com fundamentação, metodologia, implementação, testes, resultados, limitações e considerações finais.

## Preparação para publicação em 24/11/2026

- A equipe informou que a versão local foi utilizada nos experimentos do artigo e solicitou preparar a instalação para publicação manual na `main`. Os resultados científicos e as condições completas dessas execuções devem ser incorporados pela equipe. Os registros de 04/11 e 10/11 abaixo documentam as verificações anteriores.
- Após a revisão, a equipe autorizou o Codex a criar um commit e publicar diretamente na `origin/main`, preservando o histórico por avanço direto. A seleção inclui documentação, dependências, gerador, configuração de conexão e testes. Imagens geradas, bancos, credenciais e ambientes virtuais ficam fora do commit.
- `requirements.txt` fixa FastAPI 0.141.1, Starlette 1.6.0, Uvicorn 0.52.4, Motor 3.7.1, PyMongo 4.17.0, python-dotenv 1.2.3 e Pydantic 2.13.4, presentes no ambiente `venv` validado. `requirements-dev.txt` acrescenta HTTPX 0.28.1. `requirements-experiment.txt` inclui a aplicação e preserva Pillow 12.0.0. Dependências transitivas continuam sendo resolvidas pelo pip.
- A inspeção de `venv` e `.venv` mostrou versões diferentes. `.venv` estava sem `httpx` e `httpx2`. O TestClient do Starlette instalado aceita `httpx` por fallback e emite um aviso de depreciação. A suíte importa `httpx` diretamente. A combinação fixada foi instalada e testada em um ambiente temporário novo, preservando os dois ambientes locais da equipe.
- Os scripts de cadastro agora leem `MONGO_URL` do ambiente ou do `.env` na raiz, com prioridade para o ambiente, como a API. O padrão continua `mongodb://localhost:27017`, e o destino é escolhido por `--database`, com as restrições de cada script. Os testes de segurança também verificam a conexão configurável. Os algoritmos, os parâmetros e os IDs da massa foram preservados.
- O README documenta instalação no Windows, MongoDB manual ou serviço, catálogo SVG, expansão JPEG de 50 para 100, exigência de 100 imagens para cadastrar os três capítulos, URLs, testes e diagnóstico de dependências. `.gitignore` cobre variantes de `.env`, ambientes virtuais, caches, temporários, dados locais e JPEGs. `.env.example` permanece versionável.
- Validação em Python 3.12.6, Windows, com instalação limpa dos três arquivos de dependências. `pip check` sem conflitos. `unittest discover` com `RUN_MONGO_TESTS=0` teve 71 descobertos, 68 aprovados e 3 integrações ignoradas. A suíte JavaScript teve 25 aprovados. `verify --count 100 --reproduce` conferiu todos os JPEGs, totalizando 107.740.994 bytes, sem gravar imagens. Um processo Uvicorn temporário usando esse ambiente respondeu HTTP 200 na API, no leitor, nas entradas dos modos e em um JPEG, e foi encerrado após a verificação.
- O MongoDB em localhost estava indisponível nesta sessão. O cadastro real e os três testes que criam/removem bancos temporários ficaram sem reexecução. Nenhum banco foi criado ou alterado. As verificações de geração dos testes usam diretórios temporários, e a verificação integral compara os arquivos científicos existentes. A repetição dos resultados de desempenho depende ainda das condições e versões do protocolo.

## Estado atual

### Verificado no código

- `backend/main.py` expõe o catálogo, os cadastros de obra e capítulo, a verificação de disponibilidade da API e o ping do banco. Também serve `/reader` e monta `frontend/` em `/static`. `backend/database.py` gerencia um cliente assíncrono por ciclo de vida da aplicação e prepara índices únicos de capítulos e páginas antes das respectivas gravações.
- `backend/reading.py` lista capítulos e páginas em ordem por pai com `limit` e cursor exclusivo `after`, além de cadastrar referências de imagens e dimensões. O catálogo pagina por ObjectId. `backend/models.py` valida os dados e preserva os campos numéricos da API, com campos textuais exatos nas respostas de leitura para o JavaScript. As imagens são referenciadas em documentos separados na coleção `pages`. O campo legado `initial_pages` nasce vazio e fica fora da listagem de capítulos.
- No fluxo original de `/reader`, `frontend/index.html` e `frontend/css/style.css` estruturam catálogo, seleção de capítulos e leitura vertical. `frontend/js/observer.js` solicita obras e capítulos em lotes de 20 e começa cada capítulo com quatro metadados de páginas. O observador da sentinela pede mais metadados com margem vertical de 400 px. O observador das imagens atribui `src` com margem vertical de 500 px. Sem `IntersectionObserver`, cada imagem começa a carregar ao ser inserida no lote e o botão permite pedir mais páginas.
- As URLs `/reader?mode=conventional` e `/reader?mode=optimized` abrem diretamente o capítulo de demonstração **A luz da ilha**. `chapter=<ObjectId>` seleciona outro capítulo, identificado pelo ID quando difere do padrão. A interface experimental reutiliza o HTML do leitor com layout de uma coluna, título compacto, rótulo do modo e mensagens de erro. Os modos consultam metadados em lotes de até 100, usando o cursor decimal exato, e montam todas as figuras na ordem recebida antes de ativar as imagens. O convencional atribui `src` a todas imediatamente. O otimizado usa o observador de imagens com margem vertical de 500 px. Ambos reservam as dimensões das páginas no layout. Uma falha de metadados permite repetir a preparação completa.
- As figuras permanecem no DOM durante a leitura do capítulo. Ao trocar obra ou capítulo, o leitor aborta buscas de metadados de páginas, desconecta os observadores e limpa as figuras. A troca de obra também cancela a busca anterior de capítulos. No `pagehide`, o leitor aborta as buscas de metadados e desconecta os observadores. A atribuição de `img.src` é gerida pelo navegador. O código não implementa descarte de imagens fora da tela nem garante liberação imediata de memória. Há estados vazios, progresso e tentativas de recuperação de falhas.
- `scripts/seed_database.py` gera os SVGs e o manifesto e prepara índices e registros sintéticos em um banco de demonstração. Os 12 SHA-256 dos arquivos locais conferiram com `frontend/demo/manifest.json`. A massa atual serve à demonstração funcional.
- Em 10/11/2026, `scripts/prepare_experiment.py` gerou 100 JPEGs de 1200 × 1800, com semente 20261110, qualidade 88, subamostragem 0 e formas, gradientes e texturas. Os arquivos ficam em `frontend/experiment-v1/`, ignorado pelo Git. O manifesto registra ordem, URL, dimensões, bytes, SHA-256 e versões Pillow/JPEG. Cada carga usa o mesmo prefixo dos arquivos. A geração foi ampliada em 20, 50 e 100 imagens, com verificação e regeneração byte a byte em cada etapa, usando Python 3.12.6 e Pillow 12.0.0.
- O banco novo `tgi_demo_experiment_v1` contém uma obra, três capítulos e 170 referências de páginas para os 100 arquivos compartilhados. O cadastro usa IDs determinísticos e índices únicos, aceita apenas esse banco e recusa dados existentes divergentes. Uma reexecução sobre o banco completo apenas verifica os dados. Uma interrupção durante o cadastro exige revisão e autorização antes de reparar um banco incompleto. A comparação dos documentos de `tgi_demo_local` antes e depois confirmou que foram preservados.

### Acesso à massa experimental local

| Páginas | ID do capítulo | Bytes das imagens |
| --- | --- | --- |
| 20 | `820000000000000000000014` | 21.490.924 |
| 50 | `820000000000000000000032` | 53.831.347 |
| 100 | `820000000000000000000064` | 107.740.994 |

Os 100 arquivos únicos somam 107.740.994 bytes, aproximadamente 102,75 MiB, com tamanhos entre 1.034.779 e 1.138.720 bytes por imagem. O manifesto fica em `frontend/experiment-v1/manifest.json`. A textura aumenta o tamanho codificado e deve ser descrita como escolha sintética de carga. A representatividade em relação a webcomics reais ainda precisa ser discutida no artigo.

Comandos na raiz para reproduzir em um ambiente já preparado, mantendo a ampliação gradual:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-experiment.txt
.\venv\Scripts\python.exe -B scripts/prepare_experiment.py generate --count 20
.\venv\Scripts\python.exe -B scripts/prepare_experiment.py verify --count 20 --reproduce
.\venv\Scripts\python.exe -B scripts/prepare_experiment.py generate --count 50
.\venv\Scripts\python.exe -B scripts/prepare_experiment.py verify --count 50 --reproduce
.\venv\Scripts\python.exe -B scripts/prepare_experiment.py generate --count 100
.\venv\Scripts\python.exe -B scripts/prepare_experiment.py verify --count 100 --reproduce
.\venv\Scripts\python.exe -B scripts/prepare_experiment.py seed --database tgi_demo_experiment_v1
$env:MONGO_URL = "mongodb://localhost:27017"
$env:MONGO_DB_NAME = "tgi_demo_experiment_v1"
.\venv\Scripts\python.exe -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
```

A porta 8765 já estava ocupada durante a validação, então a instância experimental foi iniciada na porta 8766. Use `http://127.0.0.1:8766/reader?mode=conventional&chapter=ID` e `http://127.0.0.1:8766/reader?mode=optimized&chapter=ID`, substituindo ID pela tabela. A dependência Pillow é exclusiva do gerador. Recursos com hashes divergentes são recusados. A expansão atualiza apenas o manifesto derivado e acrescenta JPEGs, preservando os bytes já gerados.

### Informado pela equipe

- No Windows, a equipe validou manualmente a inicialização da FastAPI, o Swagger, a conexão assíncrona ao MongoDB, a consulta de obras e a exibição de imagens no leitor. Usa MongoDB iniciado manualmente, ambiente virtual `venv`, banco de demonstração `tgi_demo_local` e porta 8765 para a aplicação. Veja o [README](../README.md) para o procedimento geral e ajuste o nome do ambiente virtual ao ambiente já existente.

### Git e documentação

- Em 04/11/2026, `main` e a referência local `origin/main` apontavam para `62e50d4`. `origin/HEAD` aponta para `origin/main`. `origin` está configurado para o [repositório público no GitHub](https://github.com/Juli-oCosta/async-webcomic-engine). A consulta direta por Git ao remoto falhou por conectividade, então a igualdade se refere às referências locais.
- Em 10/11/2026, após `fetch`, foi criada a branch local `codex/massa-experimental-local` a partir de `origin/main` em `d23a1db`, que já inclui os modos experimentais. As alterações locais dos SVGs foram preservadas. A branch de design do outro integrante foi mantida. O trabalho de geração e cadastro permanece sem commit ou push.
- O status inicial sinalizou 12 SVGs no diretório `frontend/demo/`. O diff não mostrou alterações de conteúdo, o Git emitiu avisos LF/CRLF e os hashes conferiram com o manifesto. Registre a versão e os hashes dos recursos antes das medições.
- O README local e o [contrato de leitura](API-LEITURA.md) descrevem as rotas e a paginação implementadas. No README, o exemplo de cadastro de capítulo ainda fala em cadastro de páginas como etapa futura, embora já exista `POST /api/chapters/{chapter_id}/pages`. O README usa `.venv` como exemplo, enquanto o ambiente existente usa `venv`. A página pública consultada ainda exibia um README que tratava o leitor e as rotas de páginas como planejados. A descrição pública apresenta ganho de RAM e desempenho como estabelecidos. Essas afirmações ainda precisam de evidência experimental. `docs/benchmarks/BENCHMARKS.MD` está vazio.

## Decisões metodológicas

- A comparação isola o momento da atribuição de `src`. A aquisição completa de metadados, o DOM, o conteúdo e a retenção das figuras são comuns aos dois modos.
- LCP e TBT são obrigatórios nas auditorias Lighthouse de abertura, separadas da coleta observada de tráfego e memória. Confirmar qual elemento determinou o LCP e se a primeira imagem está visível na viewport inicial. Registrar versão, perfil e parâmetros efetivos do Lighthouse e distinguir throttling simulado de restrições aplicadas durante a execução. TBT descreve bloqueio na abertura e não substitui INP.
- Fixe obra, capítulo, URLs e bytes das imagens, versões de software, viewport, ambiente, política de cache e roteiro de rolagem. Inclua cenários de leitura parcial e completa e registre repetições e variabilidade. Defina janela de medição e unidade de cada métrica antes das rodadas.
- Meça separadamente heap JavaScript, memória do navegador com escopo de processos explícito e bytes transferidos. Imagens podem ocupar memória decodificada fora do heap. Menor tráfego inicial, menor pico de memória e menor memória ao final são hipóteses distintas. O back-end assíncrono é comum aos dois modos, portanto a comparação não isola seu efeito.

## Testes

Executados para a implementação dos modos, da raiz, com as dependências já disponíveis:

| Comando | Resultado | Cobertura |
| --- | --- | --- |
| `node tests/test_reader_regressions.cjs` | 25 passaram, 0 falharam | DOM, `fetch` e observador simulados. Cobre equivalência de páginas, ordem, preparação completa, cursor exato, atribuição de `src`, recuperação de falhas e entrada original. |
| `venv/Scripts/python.exe -B -m unittest discover -s tests -v` com `RUN_MONGO_TESTS=0` | 64 descobertos, 61 passaram, 3 ignorados | Schemas, contratos HTTP, paginação, concorrência simulada, índices, precisão e arquivos estáticos. |

Na implementação da massa em 10/11, a suíte JavaScript manteve 25 aprovados. A suíte Python passou a 71 descobertos, 68 aprovados e 3 integrações ignoradas. `tests/test_experiment.py` acrescenta sete testes de expansão, reprodução, integridade, configuração do codificador, isolamento do banco e metadados. Esses testes usam arquivos temporários e banco simulado.

A validação real na porta 8766 confirmou HTTP 200 nas seis URLs do leitor e em todas as 100 URLs JPEG, com SHA-256 dos bytes HTTP igual ao manifesto. A API retornou 20, 50 e 100 páginas em ordem, compatíveis com os schemas, incluindo resposta vazia após a página 100. O cadastro repetido retornou `already_verified`, sem novas gravações nem duplicações. A geração e a validação HTTP não medem o consumo em navegador. Pilotos de estabilidade no Chrome e benchmarks seguem pendentes.

Uma verificação adicional por `TestClient`, com o MongoDB real em `tgi_demo_local`, leu as duas URLs do leitor, confirmou as oito páginas do primeiro capítulo e as quatro do terceiro e obteve HTTP 200 para todos os SVGs. Foram usadas apenas requisições GET. Os três testes de integração que criam e removem bancos temporários ficaram desativados.

Em **04/11/2026**, a equipe verificou manualmente os dois modos no Google Chrome, na aba **Network** do DevTools, com cache desativado. No convencional, as oito imagens do capítulo de demonstração foram requisitadas inicialmente, sem rolagem. No otimizado, duas foram requisitadas inicialmente e as demais conforme a rolagem. As imagens foram exibidas corretamente nos dois modos. A verificação foi funcional e observou o comportamento das requisições. Medições controladas de memória e desempenho seguem pendentes.

## Pendências

1. Validar o roteiro de instalação a partir de um clone da `main` publicada, incluindo o gerador, seu teste e `requirements-experiment.txt`.
2. Registrar as versões, condições, evidências e resultados das medições realizadas pela equipe, sem inferir resultados a partir dos testes funcionais deste registro.
3. Em outro computador, instalar o MongoDB e executar o roteiro do README, conferindo os hashes dos JPEGs antes de repetir medições.

## Riscos técnicos

- As figuras acumulam ao percorrer um capítulo. O lazy loading pode adiar downloads e decodificação, mas a diferença ao fim da leitura pode ser pequena. Cache e coleta de lixo podem alterar as medições entre rodadas.
- Os SVGs pequenos da demonstração podem esconder custos de transferência e decodificação típicos do conjunto experimental. Cache, velocidade de rolagem, viewport, origem das imagens e ordem das rodadas podem confundir o efeito observado.
- A paginação da API não oferece um snapshot. Escritas durante os testes podem alterar o conteúdo percorrido. Um lote cheio pode exigir uma consulta adicional para detectar o fim. Use dados fixos e registre as solicitações de metadados separadamente das imagens.
- Testes com banco ou navegador simulados cobrem comportamento funcional sob condições controladas. Os dados coletados em navegador real devem sustentar as conclusões sobre desempenho.

## Histórico de alterações

| Data | Alteração e validação |
| --- | --- |
| 04/11/2026 | Inventário técnico e criação de `AGENTS.md` e deste registro. Reproduzidas as suítes JavaScript e Python com integração MongoDB desativada. Registradas as divergências documentais e a proposta de isolar o momento do carregamento das imagens. |
| 04/11/2026 | Implementados os dois modos no leitor e registrada a metodologia aprovada. 25 regressões JavaScript passaram. Python teve 61 aprovados e 3 ignorados. O conteúdo de demonstração foi verificado por HTTP em leitura contra o MongoDB local. |
| 04/11/2026 | A equipe confirmou no Chrome a exibição das imagens e o comportamento das requisições nos dois modos, com cache desativado. |
| 10/11/2026 | Criados gerador isolado, dependência experimental, exclusão dos recursos no Git e sete testes. Gerados e reproduzidos 100 JPEGs em etapas, cadastrados capítulos de 20/50/100 em banco novo e verificados por HTTP. JavaScript teve 25 aprovados e Python 68 aprovados com 3 integrações ignoradas. |
| 24/11/2026 | Preparação da instalação e documentação para publicação. Dependências diretas fixadas e validadas em ambiente limpo. Configuração de MONGO_URL estendida aos cadastros com testes de segurança. JavaScript teve 25 aprovados, Python 68 aprovados e 3 integrações ignoradas. Os 100 JPEGs conferiram byte a byte. MongoDB indisponível para reexecução do cadastro real. |
| 24/11/2026 | Publicação direta na `main` autorizada pela equipe. Referências remotas atualizadas e base local confirmada igual a `origin/main` em `d23a1db` antes do novo commit. |

Acrescente uma linha após cada tarefa significativa e atualize as seções afetadas com decisões, testes, limitações e novas pendências.

## Próxima tarefa recomendada

Usar o README para validar a preparação a partir da `main` publicada em outro computador com MongoDB disponível e complementar o registro com as condições e evidências científicas mantidas pela equipe.
