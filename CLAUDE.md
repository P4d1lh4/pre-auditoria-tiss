# pre-auditoria-tiss

Briefing do projeto: ../carreira/projetos-portfolio/pre-auditoria-tiss.md (leia a seção "Resultado da verificação").

- Versão fixa: TISS 4.03.00 (XSD em `fontes-ans/xsd-4.03.00/`) e TUSS 202609. A versão muda num ponto só do código.
- Validação XSD conforme o ADR 0001: `lxml` lê, com o parser seguro (`resolve_entities=False, no_network=True, load_dtd=False`), e `xmlschema` valida a árvore do `lxml`.
- Hash do epílogo conforme `spike/hash_epilogo.py` e a seção "Hash do epílogo" do briefing. Não mude a regra sem nova evidência registrada.
- As regras não leem XML: elas recebem o modelo interno tipado.
- Toda regra tem id estável, metadados (severidade, campo, mensagem, correção sugerida, fonte pública) e dois testes, um que passa e um que falha. Código de glosa só da tabela TUSS 38 e só quando existir de verdade nela. Não invente regra de glosa nem restrição clínica.
- Vigência da TUSS é histórico (chave tabela + código + início de vigência). Carga idempotente.
- Dados 100% sintéticos. Nunca CPF, carteira ou CNS reais, nem em exemplo. Logs não registram conteúdo de guia.
- Todo número do README vem de um script que o reproduz.
- Não versione PDFs nem `fontes-ans/brutos/`.
- Python 3.13, ruff, pytest. Decisões em `docs/adr/`, no mesmo formato do ADR 0001.
