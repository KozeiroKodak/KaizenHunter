# KaizenHunter MCP stdio — experimental v0.2

Adaptador de ferramentas **somente leitura**, sem dependências Python adicionais.

## Versões implementadas

- **MCP 2025-11-25:** handshake legado `initialize`, `tools/list` e `tools/call`.
- **MCP 2026-07-28:** `server/discover`, metadados obrigatórios por request, `resultType=complete`, informações de cache e `tools/list` / `tools/call` stateless.
- Não há suporte a transports HTTP, autenticação HTTP, resources, prompts, subscriptions ou todos os recursos de cliente do MCP. Não declarar compatibilidade universal sem testes com clientes reais.

A implementação foi guiada pela [especificação MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic) e [ferramentas MCP](https://modelcontextprotocol.io/specification/2026-07-28/server/tools).

## Executar localmente

```sh
export KAIZEN_REPO_ROOT=/caminho/absoluto/do/projeto
python -m kaizen.mcp_server
```

Configure o comando como servidor MCP **stdio** no cliente compatível. `stdout` contém exclusivamente JSON-RPC. O processo é criado pelo cliente, com as permissões do usuário local.

## Ferramentas

- `kaizen_validate_report`: valida declarações estruturais.
- `kaizen_check_repository`: agrega validação de relatório e evidências Git SHA-256 contra o `KAIZEN_REPO_ROOT` configurado pelo operador.

Ambas aceitam `report` (objeto JSON). Se alguma validação bloquear, a ferramenta retorna `isError: true`. `PASS` não autentica a autoria dos testes, revisões ou autorizações; **não libera produção**. O adaptador nunca aceita comandos shell fornecidos por agentes, não altera arquivos e não permite escolher outro caminho de repositório através do argumento da ferramenta.

## Segurança e interoperabilidade

O servidor limita o escopo ao caminho autorizado por `KAIZEN_REPO_ROOT`. Esse caminho deve ser fornecido pelo operador confiável e executado com acesso mínimo. O cliente MCP pode possuir outras ferramentas com escrita: **o Kaizen não intercepta essas ferramentas nem atua como sandbox**.

O fluxo moderno exige metadados de versão e capacidades em **cada chamada**, enquanto o fluxo legado oferece handshake antigo. O adaptador ainda requer ensaios de conformidade com SDKs oficiais e clientes reais antes da homologação.

## Testes

```sh
python -m unittest discover -s tests -v
```

Testes incluem inicialização legada, descoberta moderna, listas, chamadas, incompatibilidades de versão, metadados obrigatórios, rejeições de operações desconhecidas e framing stdio.
