# MCP-HTTP-01 — Execução remota (experimental, não publicada)

## Arquitetura

- Fonte e CI: GitHub `KozeiroKodak/KaizenHunter`.
- Runner HTTPS: **novo projeto isolado** de Edge Functions (não Eleanor nem PMobile).
- Código: `supabase/functions/kaizen-mcp/index.ts` (TypeScript/Deno, sem chave privada, sem SDK externo).
- Protocolo: JSON-RPC read-only stateless sobre POST HTTPS; `initialize` legado e `server/discover` moderno.
- Ferramenta exposta: `kaizen_validate_report`, **somente validação estrutural**. `PASS` não confirma revisão, origem das evidências, CI, assinaturas, autorização real ou permissão de publicar.
- Não oferece `kaizen_check_repository` remoto porque ele necessita da cópia autorizada do Git local.

## Por que não GitHub Pages?

GitHub Pages entrega somente arquivos estáticos e não executa serviços HTTP dinâmicos. GitHub Actions não fornece processo HTTP 24/7. A URL de MCP precisa vir de um host HTTPS real.

## Limites e gates

1. Antes do deployment, confirmar **projeto de destino, permissões e isolamento** via ferramenta de hospedagem. Não reutilizar projetos do usuário sem seleção e autorização específicas.
2. Aplicar limites de tamanho, quotas/rate limiting de IP e monitoramento do endpoint público. Não permitir payloads gigantes ou abuso de recursos. Não executar shell, Git remoto nem comandos arbitrários.
3. Ensaio real com MCP Inspector/cliente remoto contra endpoint e teste negativo de acesso às outras instâncias.
4. Assinar commit equivalente (o conector GitHub não gera assinatura verificável), reexecutar CI no SHA assinado, mesclar exclusivamente via PR conforme ruleset.
5. Configurar o projeto de destino com a função `kaizen-mcp`, roteamento HTTP e política de autenticação explícita. **Sem deployment automático** a partir deste branch draft.
6. Obter endpoint HTTPS verificado antes de criar `mcp.json` do plugin. Nunca inventar domínio ou registrar uma URL que não exista.
7. Publicação requer aprovação explícita e testes no ambiente implantado.

Documentação de referência:
- https://supabase.com/docs/guides/ai-tools/byo-mcp
- https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages

## Testes do código-fonte

```sh
deno check supabase/functions/kaizen-mcp/index.ts tests/test_mcp_http.ts
deno test tests/test_mcp_http.ts
```

Os testes locais não comprovam compatibilidade com um cliente de rede real; CI e homologação independente permanecem necessárias.

## Rollback

Fechar PR, descartar branch de staging e preservar o commit `main`. Para deployment futuro, manter versão anterior da Edge Function e procedimento de rollback versionado.
