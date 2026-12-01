# Acrescentar matérias à edição 2026

A área **Educação em Movimento**, acessível pelo menu **Matérias**, recebe reportagens, projetos e registros que complementam os 26 trabalhos da edição.

O responsável pode encaminhar os textos e imagens ao Codex e pedir a inclusão nessa área. O cadastro editorial está em `data/reportagens-2026.json`; o site é gerado com `python scripts/build-edition.py`.

Cada matéria utiliza este formato:

```json
{
  "slug": "nome-estavel-da-materia",
  "titulo": "Título da matéria",
  "resumo": "Apresentação curta para a página de matérias.",
  "autor": "Autoria ou equipe responsável",
  "blocos": [
    {"tipo": "paragrafo", "texto": "Texto completo da reportagem."},
    {"tipo": "titulo", "texto": "Um subtítulo"},
    {"tipo": "imagem", "src": "assets/materias/foto.jpg", "alt": "Descrição da imagem", "legenda": "Legenda e crédito da fotografia."}
  ]
}
```

O endereço de cada matéria é `materias/SLUG.html`. Preserve o `slug` depois da publicação. Use as imagens efetivamente fornecidas para a matéria, com descrição e crédito. Não há formulário público de envio nem publicação automática por visitantes.

Depois de acrescentar uma matéria, gere e confira as páginas. Para atualizar também a revista completa, execute `scripts/consolidate-magazines.py` conforme as instruções do README e publique o novo PDF. A versão em PDF é um retrato dos conteúdos na data da consolidação.
