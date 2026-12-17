# Activity Provider "Desafio de Programação" (Inven!RA)

Projeto da UC Arquitetura e Padrões de Software (UAb, 2026). Web services RESTful que respondem aos cinco pedidos da Inven!RA (Tópico 4), com um padrão de criação (Factory Method, Tópico 4) e um padrão de estrutura (Decorator, Tópico 5) na validação dos testes.

| Pedido | Método | URL |
|---|---|---|
| Ficheiro de registo | GET | `/` |
| config_url | GET | `/desafio/configuracao` |
| json_params_url | GET | `/desafio/json-params` |
| user_url (deploy) | GET | `/desafio/deploy?activityID=<id>` |
| analytics_list_url | GET | `/desafio/analytics-list` |
| analytics_url | POST | `/desafio/analytics` com `{"activityID": "<id>"}` |
| Validação dos testes (E3) | POST | `/desafio/configuracao/validar` com `{linguagem, nome_funcao, solucao, testes}` |

## Padrão de criação: Factory Method

A validação dos testes na página de configuração usa o Factory Method para criar o executor de código da linguagem configurada:

- `avaliador.py`: `Avaliador` (Creator) com o factory method `criar_executor()`; `AvaliadorPython` e `AvaliadorJavaScript` (ConcreteCreators); `avaliador_para(linguagem)` escolhe o ConcreteCreator.
- `executores.py`: `Executor` (Product) e `ExecutorPython`, `ExecutorJavaScript` (ConcreteProducts), que herdam de `ExecutorProcesso`. Cada executor corre o código num processo filho com limites de CPU, memória e escrita em ficheiros.

As duas linguagens funcionam no Render, que inclui Node.js. Cada executor define o seu limite de memória: 256 MB de memória virtual para Python e 256 MB de heap (`--max-old-space-size`) para Node, que reserva muito mais memória virtual do que usa. Se o servidor não tiver Node.js, o `ExecutorJavaScript` lança `LinguagemIndisponivel` e o serviço responde 503.

## Padrão de estrutura: Decorator

O executor criado pelo Factory Method é embrulhado numa cadeia de decorators que acrescentam responsabilidades sem alterar o código que corre os processos:

- `executores.py`: `Executor` (Component, interface `executar`) e `ExecutorProcesso` (ConcreteComponent), base de `ExecutorPython` e `ExecutorJavaScript`.
- `decoradores.py`: `ExecutorDecorator` (Decorator, guarda `_componente` e reencaminha a chamada) e os ConcreteDecorators:
  - `ExecutorComValidacao`: rejeita código com mais de 20 000 caracteres e listas com 0 ou mais de 50 casos, antes de criar qualquer processo;
  - `ExecutorComCache`: devolve o resultado de uma execução idêntica anterior (`CacheResultados`, LRU de 128 entradas partilhada entre pedidos); só guarda resultados sem erro;
  - `ExecutorComMedicao`: acrescenta `duracao_ms` ao resultado.
- `avaliador.py`: `Avaliador.montar_executor()` monta a cadeia `Validacao → Cache → Medicao → criar_executor()`. O resto do código continua a ver apenas um `Executor`.

O relatório da validação passa a incluir `duracao_ms` e `em_cache`, mostrados na página de configuração.

O serviço "Provide activity" (`/desafio/<activityID>`) ainda não está implementado nesta fase.

Executar localmente: `pip install -r requirements.txt` e depois `python app.py`.
