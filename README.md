# Educação em Ação 2026

Revista digital da Secretaria Municipal de Educação de Guaxupé, publicada pelo GitHub Pages.

- Página inicial: https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/index.html
- Sumário: https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/edicao-2026.html
- Galeria: https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/galeria.html

## Estrutura da edição

O catálogo contém 26 trabalhos com autoria, escola, segmento, tema, resumo e PDF de origem conferidos. As páginas são HTML completo: a leitura dos títulos, resumos e links não depende de JavaScript. Busca, filtros, tema escuro e ampliação da galeria são recursos adicionais.

| Fonte | Uso |
| --- | --- |
| `data/materias-2026.json` | Fonte única dos trabalhos. Cada registro tem um `slug` estável. |
| `content/editorial.html` | Texto original do editorial, preservado integralmente. |
| `content/secretaria.html` | Conteúdo institucional já existente no projeto. |
| `data/volumes-anteriores.json` | Acervo oficial de 2022 a 2025. |
| `assets/banners/` | Prévia da primeira página de cada PDF original. |
| `scripts/build-edition.py` | Gera as páginas e os índices a partir das fontes. |
| `scripts/verify-edition.py` | Confere identidade dos PDFs, páginas, imagens e links locais. |

## Atualizar a revista

1. Edite o catálogo ou os conteúdos. Preserve o `slug` de trabalhos já publicados para manter seus endereços.
2. Para um novo trabalho, confira título, autoria e escola dentro do PDF. O nome do arquivo não basta.
3. Gere sua prévia com `python scripts/fetch-banner-previews.py --cache /caminho/temporario`. É necessário Poppler (`pdftoppm`); os PDFs devem estar disponíveis ao leitor.
4. Execute `python scripts/build-edition.py` e `python scripts/verify-edition.py`.
5. Publique também os HTML gerados e os recursos alterados. Editar somente o JSON não atualiza os HTML estáticos.

O site não tem instalação de pacotes nem etapa de build no GitHub Pages. Os scripts de preparação usam Python padrão; o navegador usa HTML, CSS e JavaScript locais.

## Fontes e histórico

Veja [a conferência das fontes](CONFERENCIA-FONTES-2026.md). Os PDFs continuam no Drive original, sem mudança de pastas ou permissões. Não há formulário nem integração de inscrições configurada; o contato utiliza os canais oficiais da Secretaria. A edição 2025 continua em seu repositório próprio, acessível pelo acervo.
