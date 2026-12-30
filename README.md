# KaizenHunter — Kaizen Universal (MVP v0.1)
Governança portátil e melhoria contínua para projetos assistidos por IA.

## Executar
Python 3.9+; sem dependências externas.

```sh
python -m unittest discover -s tests -v
python -m kaizen.cli examples/report-valid.json
```

O CLI retorna PASS (exit 0), BLOCK (exit 1) ou erro de entrada (exit 2).

## Princípios
Criatividade livre, execução autorizada, qualidade verificável, rastreabilidade, segurança, isolamento multiagente, rollback e melhoria contínua. O Kaizen automatiza burocracia sem remover os critérios.

## Limitações
Este MVP **não é um plugin MCP** e **não impõe bloqueios fora do próprio CLI**. Valida campos e declarações JSON; não autentica provas, testes, SHAs ou autorizações. Não equivale a proteção de branch, revisão independente ou CI de produção.

## Próximos passos
Verificação real de evidências e Git/CI; política de riscos; mecanismo de autorização; adaptador MCP; homologação antes de release. Regras centrais não podem ser enfraquecidas sem revisão independente.
