---
name: incodde-verify
description: Validar mudanças deste projeto antes de entregar, revisar ou publicar, incluindo testes, documentação e evidência.
---

1. Revise os arquivos e o diff, inclusive novos arquivos. Verifique escopo, segredos, dados pessoais, regressões de autorização e artefatos gerados.
2. Execute o teste afetado e a suíte aplicável de .incodde/STATE.md. Use ambientes isolados, sem enviar mensagens ou alterar dados reais. Registre o motivo de testes bloqueados.
3. Atualize apenas as notas que mudaram. Rode python3 .incodde/check.py e git diff --check. Para mudanças em integrações, confirme também os contratos de entrada e saída.
4. Relate resultado, testes, limitações e estado de publicação. Só publique com autorização e verificações pertinentes aprovadas. Confirme revisão e resultado após publicar.
5. Se o painel informar consumo, compare tarefas equivalentes pelo modelo, esforço, créditos e retrabalho. Não infira economia de tokens pelo tamanho do mapa.
