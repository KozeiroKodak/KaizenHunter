# Quality Gate — critérios mínimos
Fail-closed para alterações: escopo, autorização, base/head, testes, regressão, rollback e evidências.
Falha ou ausência de evidência bloqueia. Não aplicabilidade exige justificativa.
Risco crítico requer revisão independente. Publicação exige aprovação explícita.
O CLI valida apenas o relatório JSON, não verifica autenticidade das evidências nem executa testes; CI e políticas de branch devem fazer enforcement externo.
