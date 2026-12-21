# Arx Research

Data for **Arx Research**, the long-form research library of [Arx Cortex](https://arxcortex.io).

The library page on arxcortex.io reads papers.json and the Markdown files in papers/ from this repository through GitHub Pages:

- Manifest: https://arxcortex.github.io/arx-research/papers.json
- Papers: https://arxcortex.github.io/arx-research/papers/<slug>.md

## Contents

| Path | Purpose |
|---|---|
| papers.json | Manifest of every paper: slug, title, dek, track, era span, dates, counts, tags and cross-links |
| papers/<slug>.md | One paper per file, in Markdown with Chicago notes and a bibliography or sources list |
| scripts/validate.py | Checks manifest integrity, files, privacy rules and house style |
| docs/research.html | Reference copy of the Arx Research page |

## Tracks

- chronosphere: Chronosphere Era and Tour Essays
- memeplex: Memeplex Idea Lineages
- standalone: Standalone Papers

## Manifest fields

slug, title, dek, track, track_label, era_span, date_published, word_count, read_minutes, tags, memeplex_ideas, memeplex_tour, chronosphere_links, file, footnotes_count, sources_count, and optionally arxstories_url.

- memeplex_ideas holds Memeplex idea IDs, linked as https://arxcortex.io/memeplex#i=<id>.
- chronosphere_links holds site paths such as /chronosphere#play/tour/<tour>.

## Conventions

- Dates use BC/AD.
- Notes use Markdown footnote syntax ([^1]) with a Bibliography or Sources section at the end.
- Inline links sit on the words they support.
- Credit is given to Arx Cortex only.

## Validate

    python3 scripts/validate.py

The same check runs on every push and pull request.

## License

Code is MIT licensed. Content and data are licensed under CC BY 4.0. See LICENSE.
