# Incodde v1 · WhatsApp MCP

- Comece pela tarefa e por `.incodde/ARCHITECTURE.md`. Leia só os trechos relacionados. Confirme no código qualquer informação que possa ter mudado.
- Reutilize funções e dependências existentes. Faça a menor alteração completa que resolva a causa, mantendo validações, permissões e testes. Evite refatorações paralelas.
- Para uma mudança, siga `.agents/skills/incodde-change/SKILL.md`. Antes de entregar, siga `.agents/skills/incodde-verify/SKILL.md`.
- Use um agente por padrão. Se o usuário pedir paralelismo, divida tarefas independentes por arquivos e reúna os resultados antes de validar.
- Nunca inclua segredos, dados de clientes, dumps ou logs brutos na memória do projeto. Preserve os limites de acesso e a autorização de publicação.
- Verificação rápida do padrão com `python3 .incodde/check.py`. Testes de produto em `.incodde/STATE.md`.

## Incodde v1.1 · modelo e consumo

- Na primeira resposta de cada conversa, indique em uma linha o modelo recomendado e o motivo. Reavalie se a necessidade mudar. Respeite a escolha explícita e mantenha essa indicação fora de entregas a terceiros ou saídas com formato estrito.
- Prefira GPT-6 Luna para busca e tradução simples, GPT-6.2 Sol para trabalho cotidiano, GPT-6.1 Terra para interpretação visual e GPT-6.3 Astra para arquitetura, risco elevado ou mudanças entre sistemas. Priorize o risco. Use o equivalente disponível.
- Quando houver controle autorizado, selecione o modelo e confirme a troca. Sem controle, recomende e prossiga. Pergunte apenas se uma troca necessária exigir ação do usuário ou despesa adicional sem autorização. Nunca inicie outra sessão para trocar o modelo do chat.
- Consulte só as fontes e os MCPs necessários. Se restarem até 20% de contexto observável, avise uma vez, resuma decisões, testes e pendências e use a compactação disponível. Ao retomar, confira o diff. Atualize STATE.md e DECISIONS.md quando mudar o estado ou uma decisão duradoura. Informe apenas consumo medido. Separe contexto, limites do plano e uso por agente.
- No terminal, use `python3 .incodde/route.py "tarefa"` para uma sugestão local por palavras-chave. Com `--start`, abra uma sessão interativa nova somente quando solicitada. A seleção consulta o catálogo do Codex CLI e preserva as permissões. Evite segredos na linha de comando. O rodapé mostra modelo, contexto e limites quando disponíveis. Rode `python3 -I .incodde/test_route.py` para validar sem rede.
