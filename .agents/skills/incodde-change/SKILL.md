---
name: incodde-change
description: Planejar e implementar uma correção ou funcionalidade neste projeto, localizando dependências e regras antes de editar.
---

1. Confira a revisão e alterações locais. Defina o resultado observável e um caso de falha. Para mudanças pequenas, siga diretamente à implementação.
2. Consulte a entrada pertinente em .incodde/ARCHITECTURE.md e .incodde/BUSINESS_RULES.md. Para decisões de arquitetura ou retomadas, consulte DECISIONS.md e STATE.md na mesma pasta.
3. Busque o símbolo e seus consumidores. Em análise transversal, se Graphify estiver disponível, rode python3 .incodde/check.py --map e consulte apenas as relações necessárias. Sem a ferramenta, use git grep e os testes. Não carregue o grafo inteiro no contexto.
4. Reproduza a falha com dados sintéticos. Modifique o ponto responsável. Considere escopo, compatibilidade e caminho de erro. Acione incodde-verify.
