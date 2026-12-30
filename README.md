# KaizenHunter — Kaizen Universal (MVP v0.2 experimental)
Governança portátil e melhoria contínua para projetos assistidos por IA.

## Executar
Python 3.9+ e Git; sem dependências Python externas.

```sh
python -m unittest discover -s tests -v
python -m kaizen.cli examples/report-valid.json
python -m kaizen.evidence /caminho/do/report.json --repo /caminho/do/projeto
```

O CLI retorna PASS (exit 0), BLOCK (exit 1) ou erro de entrada (exit 2).
O relatório do segundo validador requer `branch`, `base_sha`, `head_sha` e `evidence` como lista de objetos `{ "path": "...", "sha256": "..." }`. Veja [o contrato de evidências](docs/VERIFICATION.md).

## Princípios
Criatividade livre, execução autorizada, qualidade verificável, rastreabilidade, segurança, isolamento multiagente, rollback e melhoria contínua. O Kaizen automatiza burocracia sem remover os critérios.

## Status e limites
- `kaizen.cli`: valida apenas declarações JSON de escopo, autorização, testes e aprovação.
- `kaizen.evidence`: compara branch, commits e **bytes de arquivos versionados no Git** com SHA-256, incluindo alterações locais.
- Nenhum dos dois prova que testes passaram, autentica autorização humana ou impõe bloqueios externos. Um `PASS` individual **não significa homologação**.
- Ainda não há plugin MCP, política de branch protegida ou mecanismo OTA próprio.

## Próximos passos
Verificação de CI no SHA exato; autorização verificável; política de risco; adaptador MCP; homologação independente. Não enfraquecer regras para acelerar releases.
