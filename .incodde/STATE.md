# WhatsApp MCP · estado de desenvolvimento

Referência inicial em `main`, revisão `177c38d2f3`. Verifique o diff desde essa base antes de assumir que o estado permanece igual.

O guia de instalação fica em [README.md](../README.md). Os testes offline dispensam uma conta vinculada. Verificar alterações de instalação em ambiente descartável.

## Verificação do produto

```sh
python -m unittest test_bridge test_setup test_release
```

Ao mudar o estado do produto, atualize a referência, o que foi verificado e as pendências ainda relevantes. Separe testes locais, integração e publicação.
