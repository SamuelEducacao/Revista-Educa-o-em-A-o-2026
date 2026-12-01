# Educação em Ação 2026

Revista digital estática da Secretaria Municipal de Educação de Guaxupé, publicada pelo GitHub Pages.

- Site: https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/
- Repositório: https://github.com/SamuelEducacao/Revista-Educa-o-em-A-o-2026
- Catálogo de artigos: `data/materias-2026.json`
- Páginas de leitura: `artigos/`
- Carregamento dos artigos e navegação: `js/ui.js`
- Acervo anterior: `data/volumes-anteriores.json`
- Galeria: `data/galeria.json`

## Continuar a edição

Leia [a conferência das fontes e as pendências](CONFERENCIA-FONTES-2026.md) antes de modificar títulos, autores ou links. Os PDFs ficam no Google Drive e são associados individualmente pelo ID do arquivo; não é preciso mover os originais ou criar uma pasta para cada artigo para que a leitura funcione.

Cada registro do catálogo contém título, autoria, escola, segmento, resumo e os links do PDF. Confira título e autoria dentro do PDF: a ordem dos arquivos na pasta e o nome do banner não bastam para identificar o trabalho. Uma alteração de título também exige conferir o nome da página HTML, pois `js/ui.js` constrói o endereço a partir do título.

O código atual carrega arquivos JSON deste repositório. Não há integração configurada com planilha de inscrições, Google Forms ou Apps Script.

## Conferir localmente

Na raiz do repositório, execute:

```sh
python -m http.server 8080
```

Abra `http://localhost:8080/edicao-2026.html` e confira os artigos, a abertura em tela cheia e o download dos PDFs. Os arquivos do Drive precisam estar acessíveis ao leitor; o acesso autenticado de um editor não comprova o acesso público.

A edição 2025 tem repositório próprio e aparece apenas como link no acervo.
