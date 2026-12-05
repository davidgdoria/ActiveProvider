# Activity Provider "Desafio de Programação" (Inven!RA)

Projeto da UC Arquitetura e Padrões de Software (UAb, 2026). Semana 1 do Tópico 4: Web services RESTful que respondem, com dados de exemplo, aos cinco pedidos da Inven!RA.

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
- `executores.py`: `Executor` (Product) e `ExecutorPython`, `ExecutorJavaScript` (ConcreteProducts). Cada executor corre o código num processo filho com limites de CPU, memória e escrita em ficheiros.

As duas linguagens funcionam no Render, que inclui Node.js. Cada executor define o seu limite de memória: 256 MB de memória virtual para Python e 256 MB de heap (`--max-old-space-size`) para Node, que reserva muito mais memória virtual do que usa. Se o servidor não tiver Node.js, o `ExecutorJavaScript` lança `LinguagemIndisponivel` e o serviço responde 503.

O serviço "Provide activity" (`/desafio/<activityID>`) ainda não está implementado nesta fase.

Executar localmente: `pip install -r requirements.txt` e depois `python app.py`.
