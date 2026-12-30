# Verificação local de evidências — v0.2 experimental

O validador `kaizen.cli` continua fazendo **validação de estrutura/declaracões** do relatório. O novo `kaizen.evidence` verifica fatos locais reais:

- `head_sha` exatamente igual ao HEAD atual;
- `branch` igual à branch atual (HEAD destacado bloqueado);
- `base_sha` de um commit ancestral do HEAD;
- ausência de modificações rastreadas no working tree;
- cada evidência tem `path` relativo sem travessia e `sha256`;
- cada arquivo de evidência existe no commit HEAD, corresponde aos bytes locais e ao hash informado.

Exemplo de invocação: `python -m kaizen.evidence report.json --repo /caminho/do/projeto`.

Exemplo de relatório para integridade local:
```json
{
  "branch": "main",
  "base_sha": "<SHA de commit ancestral>",
  "head_sha": "<SHA de HEAD>",
  "evidence": [{"path": "reports/test.txt", "sha256": "<64 hex>"}]
}
```

Os valores são substituídos por SHAs e arquivos reais, jamais texto de exemplo.

**Limites:** o resultado prova consistência de arquivos *locais com Git*, não que testes foram executados, que a saída foi autêntica, que a pessoa aprovou ou que CI aprovou. O repositório e o processo local precisam ser confiáveis. Ainda não é controle de publicação. Não tratar `PASS` como homologação completa.

O fluxo de release deve exigir, além disso, política externa de branch, CI de SHA exato, autorização e revisão independente aplicáveis. Um agente não pode autoaprovar os próprios controles.
