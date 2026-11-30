# Fontes da ANS

Baixadas em 2026-11-30 da página "Padrão TISS – Setembro/2026" do portal da ANS (publicada em 30/09/2026, atualizada em 03/11/2026):
https://www.gov.br/ans/pt-br/assuntos/prestadores/padrao-para-troca-de-informacao-de-saude-suplementar-2013-tiss/padrao-tiss-setembro-2026

Somas SHA-256 dos arquivos copiados: `SHA256SUMS.txt`.

| Pasta ou arquivo | Origem | Vai para o Git? |
|---|---|---|
| `xsd-4.03.00/` | Componente de Comunicação 202511, pasta 040300: `https://www.gov.br/ans/pt-br/assuntos/prestadores/padrao-para-troca-de-informacao-de-saude-suplementar-2013-tiss/PadroTISSComunicao_202511.zip` | sim |
| `tuss-202609/tuss_18.xlsx`, `tuss_20.xlsx`, `tuss_22.xlsx`, `tuss_demais.xlsx` | Componente de Representação de Conceitos 202609: `https://www.ans.gov.br/arquivos/extras/tiss/Padrao_TISS_Representacao_de_Conceitos_em_Saude_202609.zip` (renomeados) | sim |
| `tuss-202609/historico_202609.xlsx` | "Histórico da TUSS - 202609", dentro dos arquivos auxiliares (linha abaixo) | sim |
| `manuais/componente_organizacional_202609.pdf` | `https://www.gov.br/ans/pt-br/assuntos/prestadores/padrao-para-troca-de-informacao-de-saude-suplementar-2013-tiss/PadroTISS_ComponenteOrganizacional_202609.pdf` | não (baixar pela URL) |
| `manuais/componente_conteudo_estrutura_202511.pdf` | PDF dentro de `https://www.gov.br/ans/pt-br/assuntos/prestadores/padrao-para-troca-de-informacao-de-saude-suplementar-2013-tiss/PadroTISS_ComponentedeContedoeEstrutura_202511.zip` | não (baixar pela URL) |
| `brutos/Padrao_TISS_arquivos_auxiliares_202609.zip` (SHA-256 `7c5809408876d1bd37ddaf98e5e55460b6974f86d5b06baa59f0d1e8d1095c3b`) | `https://www.ans.gov.br/arquivos/extras/tiss/Padrao_TISS_arquivos_auxiliares_202609.zip`. Traz os históricos da TUSS de 201305 a 202609 | não (188 MB) |

A tabela 19 (OPME) não foi copiada: são cerca de 120 MB de xlsx, e ela fica fora do MVP.
