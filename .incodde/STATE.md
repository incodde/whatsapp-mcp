# WhatsApp MCP · estado de desenvolvimento

Referência inicial em `main`, revisão `177c38d2f3`. Verifique o diff desde essa base antes de assumir que o estado permanece igual.

O guia de instalação fica em [README.md](../README.md). Os testes offline dispensam uma conta vinculada. Verificar alterações de instalação em ambiente descartável.

## Verificação do produto

```sh
python -m unittest test_bridge test_setup test_release test_review
```

Ao mudar o estado do produto, atualize a referência, o que foi verificado e as pendências ainda relevantes. Separe testes locais, integração e publicação.

Revisão opcional baseada em 0bee75100b. Testes locais com dados sintéticos. Piloto isolado validou a leitura de áudio, transcrição e postagem de teste no grupo. Validação de envio externo segue pendente. Nenhuma ativação por padrão.

Serviço contínuo com chave por arquivo, recuperação de histórico recente e fontes de áudio isoladas. Testar reinício e deduplicação no ambiente de destino.
