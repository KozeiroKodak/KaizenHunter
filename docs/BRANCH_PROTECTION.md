# P0 — Configurar ruleset da branch principal (administração GitHub)

**Estado em 2026-12-30:** `GET /repos/KozeiroKodak/KaizenHunter/rulesets` devolveu `[]`. A integração usada para esta PR não oferece escrita de rulesets e a consulta da proteção clássica retornou HTTP 403. **Nenhuma proteção de branch foi declarada como aplicada.**

## Configuração administrativa necessária

No GitHub, acesse **Settings → Rules → Rulesets → New branch ruleset** e configure:

- **Nome:** `kaizen-main-quality-gate`.
- **Status:** Active.
- **Alvo:** branch padrão `main` (não selecionar `feat/*`).
- **Exigir pull request antes de merge** e **mínimo de 1 aprovação de revisor diferente do autor**.
- **Dispensar aprovações antigas após novos commits** e **exigir resolução de conversas**.
- **Bloquear force push e exclusão da branch**; não conceder exceções de bypass sem justificativa auditável.
- **Exigir os status checks:** `validate (3.9)`, `validate (3.11)`, `validate (3.13)` da workflow `Kaizen gate`. Selecionar o app GitHub Actions como fonte quando a interface oferecer. Confirmar os nomes exatos nos checks da PR antes de salvar.
- Preferir exigir branch atualizada em relação à base, com CI no SHA efetivo. O workflow testa e compara o SHA do evento; não aceitar check de commit diferente.
- **Não habilitar auto-merge como bypass**. Publicação de release deve depender de gate adicional próprio, não apenas dos checks de PR.

## Como validar

1. Consultar o ruleset salvo e verificar **enforcement active** e seleção de `main`.
2. Abrir uma PR com falha conhecida em fork/branch de laboratório e comprovar que merge fica bloqueado.
3. Abrir PR sem aprovação independente e comprovar bloqueio.
4. Provar que CI verde no SHA final + revisão independente liberam apenas a **possibilidade de merge**, não uma publicação automática.
5. Registrar URL/ID do ruleset, provas, SHA e data no checkpoint MTP.

**Limite:** esse documento é um roteiro operacional, não aplica nenhuma política sozinho. Um workflow YAML, isoladamente, não protege a branch.
