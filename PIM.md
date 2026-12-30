# PIM — integridade multiagente
Antes de escrita: identificar projeto, branch, HEAD, escopo, autorização, conflitos e estado local.
Reservar escopo por mecanismo do projeto (PR draft/lock) quando houver concorrência.
Nunca sobrescrever alterações concorrentes nem usar force push ou reset destrutivo.
Validar diff, integridade, testes e SHA exato antes de promoção; rollback por revert.
A ausência de mecanismo de bloqueio distribuído deve ser reportada como risco, não como proteção implementada.
