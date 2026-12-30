# KaizenHunter — Kaizen Universal (v0.2 experimental)

**Criatividade livre. Rigor verificável. Melhoria contínua.**

Ferramentas de governança reutilizáveis, sem dependência de um modelo específico de IA. Este repositório é público, mas ainda está em desenvolvimento e não é homologado para produção.

## Requisitos

Python 3.9+ e Git. Núcleo e adaptador MCP legado usam apenas a biblioteca padrão Python.

## Executar testes e verificações

```sh
python -m unittest discover -s tests -v
python -m kaizen.cli examples/report-valid.json
python -m kaizen.evidence report.json --repo /caminho/do/projeto
python -m kaizen.check report.json --repo /caminho/do/projeto
python -m kaizen.improvement examples/improvement-proposal.json
```

O `report.json` combinado precisa satisfazer simultaneamente [os critérios declarativos](QUALITY_GATE.md) e [a integridade de arquivos e Git](docs/VERIFICATION.md): branch, base SHA, HEAD SHA e evidências como objetos com caminho e SHA-256. O exemplo `examples/report-valid.json` é apenas para a etapa **declarativa**, não para a etapa de integridade Git. A ferramenta `kaizen.check` é o gate combinado e **falha se qualquer etapa falhar**.

## Instalação em outros projetos

O instalador [conservador](docs/INSTALL.md) funciona em qualquer repositório Git local sem sobrescrever arquivos:

```sh
python -m kaizen.install /caminho/do/projeto           # somente diagnóstico
python -m kaizen.install /caminho/do/projeto --apply   # cria arquivos novos
```

Se já existir `AGENTS.md`, bloqueia a instalação, preservando as regras originais. Não cria commit nem publica alterações.

## MCP stdio — experimental

```sh
export KAIZEN_REPO_ROOT=/caminho/absoluto/do/projeto
python -m kaizen.mcp_server
```

Este adaptador implementa as operações de ferramentas do MCP **2025-11-25 (legado)** e **2026-07-28 (stateless)**, oferece duas ferramentas **somente leitura** e não dá aos agentes acesso à escrita, shell ou publicação. Consulte [MCP](docs/MCP.md) antes da integração. Compatibilidade com Claude, GPT, Grok, OpenCode e outros **depende das interfaces efetivamente suportadas por cada cliente**. Ainda faltam ensaios com SDKs oficiais e clientes reais.

## Melhoria contínua

O [avaliador de melhorias](docs/CONTINUOUS_IMPROVEMENT.md) compara métricas e exige guardrails de regressão. Uma otimização que reduza confiabilidade, ainda que acelere a operação, será bloqueada. O resultado positivo é apenas `ELIGIBLE_FOR_REVIEW` e exige evidências e revisão externas para adoção.

## Critérios de confiança e limitações

- `kaizen.cli` interpreta declarações, não autentica aprovações.
- `kaizen.evidence` verifica integridade local frente ao commit Git, não a autenticidade do teste ou seu emissor.
- `kaizen.check` exige **ambos**, mas tampouco substitui CI/branch protection.
- O MCP não é sandbox de execução nem enforcement sobre outras ferramentas do agente.
- Nenhum componente deste MVP pode certificar sozinho uma publicação.
- A melhoria contínua só pode ser incorporada após homologação independente quando aplicável.
- Mudanças de aplicativo devem seguir o OTA oficial do próprio projeto quando aplicável; este repositório não implementa um OTA.

## Licença

Distribuído sob a [Apache License, Version 2.0](LICENSE). O licenciamento permite uso, modificação e redistribuição conforme suas condições. Os mecanismos de governança são distribuídos **sem garantia de ausência de falhas** e não substituem revisão independente nem controles de produção.

## Qualidade e desenvolvimento

Leia [AGENTS.md](AGENTS.md), [KAIZEN.md](KAIZEN.md), [PIM.md](PIM.md), [MTP.md](MTP.md) e [QUALITY_GATE.md](QUALITY_GATE.md).

O workflow GitHub Actions testa cada commit e **confere o SHA exato**; este repositório usa objetos Git SHA-256 e fixa `GIT_DEFAULT_HASH=sha256` para o checkout. A PR permanece como rascunho até revisão independente e autorização de integração.
