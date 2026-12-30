# Instalação conservadora do KaizenHunter

Execute a partir de um clone confiável deste repositório e aponte para a **raiz de um repositório Git existente**:

```sh
python -m kaizen.install /caminho/do/projeto
python -m kaizen.install /caminho/do/projeto --apply
```

O primeiro comando é **dry-run**, padrão obrigatório. O segundo cria `AGENTS.md` com referências e os documentos em `.kaizen/`.

- Nunca substitui arquivos existentes.
- Se o projeto já tiver `AGENTS.md`, o instalador bloqueia para evitar perda de regras. A integração manual deve preservar o arquivo original e regras mais restritivas.
- Recusa projetos que não sejam a raiz Git, fonte igual ao destino e diretório `.kaizen` inseguro.
- Preflight identifica conflitos; criação exclusiva mitiga sobrescritas concorrentes.
- Erro de escrita tenta remover somente arquivos criados naquela execução.
- Não faz commit, push, merge, OTA ou publicação. Após aplicar, revise os arquivos e valide os gates do projeto.

**Limites:** não instala extensões nativas de cada provedor, não cria proteções de branch e não garante atomicidade contra processos maliciosos com acesso de escrita ao mesmo diretório. Para atualização futura, é preciso um migrador versionado e testado; não reexecute o instalador removendo arquivos existentes.
