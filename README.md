# Educação em Ação — Volume 7 • 2026

Revista digital da Secretaria Municipal de Educação de Guaxupé, publicada pelo GitHub Pages.

- Página inicial: https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/index.html
- Sumário: https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/edicao-2026.html
- Galeria: https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/galeria.html

## Estrutura da edição

O catálogo contém 26 trabalhos com autoria, escola, segmento, tema, resumo e PDF público protegido conferidos. As páginas são HTML completo: a leitura dos títulos, resumos e links não depende de JavaScript. Busca, filtros, tema escuro e ampliação da galeria são recursos adicionais.

| Fonte | Uso |
| --- | --- |
| `data/materias-2026.json` | Fonte única dos trabalhos. Cada registro tem um `slug` estável. |
| `data/reportagens-2026.json` | Matérias adicionais de Educação em Movimento. Inicialmente vazio, pronto para receber novas publicações. |
| `content/editorial.html` | Texto original do editorial, preservado integralmente. |
| `content/secretaria.html` | Conteúdo institucional já existente no projeto. |
| `data/volumes-anteriores.json` | Acervo de 2022 a 2026, com links para os dois formatos das edições mais recentes. |
| `assets/banners/` | Prévia da primeira página de cada PDF público protegido. |
| `scripts/build-edition.py` | Gera as páginas e os índices a partir das fontes. |
| `scripts/verify-edition.py` | Confere identidade dos PDFs, páginas, imagens e links locais. |

## Atualizar a revista

1. Edite o catálogo ou os conteúdos. Preserve o `slug` de trabalhos já publicados para manter seus endereços.
2. Para um novo trabalho, confira título, autoria e escola dentro do PDF. O nome do arquivo não basta.
3. Prepare e revise uma cópia pública protegida em `downloads/trabalhos/SLUG.pdf`, sem dados pessoais de crianças. Gere sua prévia com `python scripts/fetch-banner-previews.py`. É necessário Poppler (`pdftoppm`).
4. Execute `python scripts/build-edition.py` e `python scripts/verify-edition.py`.
5. Publique também os HTML gerados e os recursos alterados. Editar somente o JSON não atualiza os HTML estáticos.

O site não tem instalação de pacotes nem etapa de build no GitHub Pages. Os scripts de preparação usam Python padrão; o navegador usa HTML, CSS e JavaScript locais.

## Fontes e histórico

Veja [a conferência das fontes](CONFERENCIA-FONTES-2026.md). Os originais permanecem no acervo da SME, sem remoção do histórico; esta edição oferece apenas cópias públicas protegidas e não divulga os endereços das fontes originais. Não há formulário nem integração de inscrições configurada; o contato utiliza os canais oficiais da Secretaria. A edição 2025 continua em seu repositório próprio, acessível pelo acervo.

## Matérias adicionais e versão em PDF

A seção [Educação em Movimento](materias.html) aparece no menu **Matérias** e na página inicial. Para publicar novos textos e fotografias, siga [como acrescentar matérias](content/como-acrescentar-materias.md). O fluxo preserva os 26 trabalhos e permite acrescentar reportagens com endereços estáveis. A publicação ocorre pela atualização do repositório; não há painel de edição nem envio automático pelo site.

- Revista completa 2026: [baixar PDF](downloads/Revista_Educacao_em_Acao_2026.pdf).
- Revista completa 2025: [baixar PDF](https://samueleducacao.github.io/revista-educacao-em-acao-2025/pdfs/Revista_Educacao_em_Acao_2025.pdf).

Os PDFs são versões consolidadas em 1º de dezembro de 2026. Novas matérias só passam a compor o PDF depois de regenerá-lo e publicar o arquivo atualizado.

### Regenerar as revistas

O gerador editorial usa Python com `reportlab`, `pymupdf`, `Pillow` e `lxml`, fontes Noto Sans/Noto Serif em `/usr/share/fonts/truetype/noto` e Poppler (`pdftoppm`). Esses recursos são utilizados na preparação; os sites publicados continuam estáticos.

1. A edição 2025 é referência histórica em seu próprio repositório. Para atualizar somente 2026, não é necessária a cópia de 2025.
2. Disponibilize os 26 PDFs públicos protegidos em `downloads/trabalhos/SLUG.pdf` e revise também as imagens. O gerador não acessa o Drive original.
3. Execute:

```sh
python scripts/consolidate-magazines.py --edition 2026 --protected-text-manifest /caminho/manifesto-privado-revisado.json --work /caminho/temporario
python scripts/build-edition.py
python scripts/verify-edition.py
```

O gerador escreve o PDF somente das edições selecionadas e grava um manifesto de cobertura e paginação na pasta temporária. A edição 2026 usa somente as versões públicas protegidas e os derivados de texto anonimizados revisados, validados pelo manifesto privado; não usa cache antigo de textos ou imagens originais. Reportagens adicionais são sempre lidas diretamente do catálogo atual. Revise visualmente os PDFs antes de publicá-los.

O projeto gráfico considera as revistas de 2022 e 2024: capa, expediente, sumário navegável, editorial, artigos em colunas, registros fotográficos, referências e acervo. Os textos foram preservados; a paginação é própria da versão impressa. A edição de 2025 reúne as páginas vinculadas em seu índice e em Educação em Movimento, além das três apresentações integrais. Rascunhos sem vínculo na navegação publicada não integram a consolidação.
