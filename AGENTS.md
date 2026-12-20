# Incodde v1 · WhatsApp MCP

- Comece pela tarefa e por `.incodde/ARCHITECTURE.md`. Leia só os trechos relacionados. Confirme no código qualquer informação que possa ter mudado.
- Reutilize funções e dependências existentes. Faça a menor alteração completa que resolva a causa, mantendo validações, permissões e testes. Evite refatorações paralelas.
- Para uma mudança, siga `.agents/skills/incodde-change/SKILL.md`. Antes de entregar, siga `.agents/skills/incodde-verify/SKILL.md`.
- Use um agente por padrão. Se o usuário pedir paralelismo, divida tarefas independentes por arquivos e reúna os resultados antes de validar.
- Nunca inclua segredos, dados de clientes, dumps ou logs brutos na memória do projeto. Preserve os limites de acesso e a autorização de publicação.
- Verificação rápida do padrão com `python3 .incodde/check.py`. Testes de produto em `.incodde/STATE.md`.
