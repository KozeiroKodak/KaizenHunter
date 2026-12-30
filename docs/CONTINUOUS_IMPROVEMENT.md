# Ciclo de melhoria contínua — mecanismo inicial

`python -m kaizen.improvement examples/improvement-proposal.json`

Uma proposta define hipótese, métrica principal (baseline, candidato, direção), evidências referenciadas e **guardrails obrigatórios**. O avaliador:

- Bloqueia regressão na métrica principal ou em qualquer guardrail, mesmo que outra métrica melhore.
- Rejeita métricas não finitas, booleanas, dados incompletos e propostas sem evidências.
- Retorna `ELIGIBLE_FOR_REVIEW` apenas para melhoria positiva sem regressão nos guardrails.
- Sempre retorna `release_approved: false`; a decisão de publicação está fora de seu alcance.

**Limitação importante:** os números e caminhos são informados pelo proponente. O avaliador não autentica benchmarks, origens dos dados ou autorização. Os hashes e arquivos devem passar pela verificação de evidências, e a aprovação requer revisão independente quando aplicável.

`ELIGIBLE_FOR_REVIEW` não significa `VALIDATED` ou `PUBLISHED`. O ciclo completo permanece: observar, medir, propor, comparar, revisar, homologar, documentar e somente então incorporar a melhoria.
