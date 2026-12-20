# WhatsApp MCP · mapa do código

| Entrada | Onde procurar |
| --- | --- |
| [app.py](../app.py) | tool_call encaminha solicitações. send e find_sent tratam envio e reconciliação. |
| [review.py](../review.py) | Fila opcional, áudio, propostas e aprovação. [Configuração](../REVIEW.md) e [testes](../test_review.py). |
| [setup_env.py](../setup_env.py) | Configuração inicial. |
| [deploy/release.py](../deploy/release.py) | Validação de versões estáveis e instalação. |
| [test_bridge.py](../test_bridge.py) | Testes de protocolo e permissões com dados fictícios. |
| [test_release.py](../test_release.py) | Testes offline de atualização. |

## Busca local por símbolo

Para uma busca direta use `git grep -n -F -- 'tool_call'`. Para investigar dependências em um checkout limpo, instale uma vez `pipx install graphifyy==0.9.131` em ambiente de desenvolvimento isolado. Com o executável no PATH, rode na raiz:

```sh
python3 .incodde/check.py --map
graphify def tool_call
graphify callers tool_call
```

O mapa local usa apenas código, sem etapa semântica. Atualize após mudar de revisão ou editar os fontes. Confira chamadas dinâmicas, SQL e permissões no código e nos testes. A pasta graphify-out é descartável e fica fora do Git. Não adicione essa ferramenta às dependências de produção.
