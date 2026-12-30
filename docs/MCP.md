# KaizenHunter MCP stdio experimental — v0.2

Adaptador somente leitura, sem dependências Python adicionais, atendendo o **handshake legado MCP 2025-11-25**.

**Importante:** o protocolo MCP de 2026-07-28 mudou sua inicialização e não é suportado por este adaptador. Não alegar compatibilidade total com todos os clientes. Consulte a [especificação MCP](https://modelcontextprotocol.io/specification/2026-07-28/changelog).

## Execução

Requer Python 3.9+ e Git.

```sh
export KAIZEN_REPO_ROOT=/caminho/absoluto/do/projeto
python -m kaizen.mcp_server
```

Adicione o comando acima como servidor MCP **stdio** ao cliente compatível. A saída padrão é reservada ao JSON-RPC. Não há servidor HTTP, credenciais, escrita, subprocesso fornecido pelo agente, nem acesso a projetos fora da raiz configurada.

Ferramentas:
- `kaizen_validate_report`: valida declarações estruturais.
- `kaizen_check_repository`: agrega validação e checagem de evidências locais Git SHA-256.

Ambas aceitam um argumento obrigatório `report` (objeto JSON). `isError: true` indica BLOCK, mas **PASS não autentica** a autoria dos testes, revisões ou autorizações. Os clientes não devem confundir o servidor com sandbox ou mecanismo de autorização; isolamento é responsabilidade do ambiente que executa o servidor.

Próxima etapa: adotar o SDK MCP oficial para protocolo moderno, negociação, conformidade e testes com clientes reais. Até lá: **experimental**.
