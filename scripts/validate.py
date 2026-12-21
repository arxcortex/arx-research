#!/usr/bin/env python3
"""Validate the Arx Research data: manifest integrity, files, privacy, house style."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warnings = [], []

PRIVACY = [
    (r'(?i)steilman', 'personal surname'),
    (r'(?i)jdsteilman|jdste\b', 'personal account name'),
    (r'(?i)heiens', 'private reader-model name'),
    (r'\bJacob\b', 'personal first name'),
    (r'/workspace', 'private box path'),
    (r'(?i)c:[\\/]+users', 'private PC path'),
    (r'(?i)onedrive', 'private PC path'),
    (r'(?i)grok[ -]?bot', 'tool footer/mention'),
    (r'(?i)\b(researchbot|memebot|chronobot|auditbot|privacybot|bridgebot)\b', 'internal bot name'),
    (r'(?i)audit status', 'internal audit header'),
    (r'(?i)@[a-z0-9.-]+\.(com|io|net|org)\b', 'email-like address'),
]

def scan(path, text, ui=False):
    for pat, why in PRIVACY:
        for m in re.finditer(pat, text):
            line = text.count('\n', 0, m.start()) + 1
            errors.append(f'{path}:{line}: privacy/{why}: {m.group(0)!r}')
    for i, line in enumerate(text.split('\n'), 1):
        stripped = re.sub(r'"[^"\n]*"|“[^”\n]*”', '', line)
        if re.search(r'\bBCE\b', stripped) or re.search(r'\bCE\b', stripped):
            if 'wikipedia.org/wiki/' in line and not re.search(r'\bBCE\b|\bCE\b', re.sub(r'https?://\S+', '', stripped)):
                warnings.append(f'{path}:{i}: BCE/CE only inside a source URL or title')
            else:
                errors.append(f'{path}:{i}: BCE/CE outside a direct quote (use BC/AD)')
        if '—' in stripped and not re.match(r'^\s*———', line):
            errors.append(f'{path}:{i}: em dash')

def read(path):
    try:
        with open(os.path.join(ROOT, path), 'rb') as fh:
            return fh.read().decode('utf-8')
    except UnicodeDecodeError:
        errors.append(f'{path}: not valid UTF-8')
    except FileNotFoundError:
        errors.append(f'{path}: missing')
    return None

REQUIRED = ['slug', 'title', 'dek', 'track', 'era_span', 'date_published', 'word_count', 'read_minutes',
            'tags', 'memeplex_ideas', 'memeplex_tour', 'chronosphere_links', 'file', 'footnotes_count',
            'sources_count']

raw = read('papers.json')
manifest = None
if raw is not None:
    try:
        manifest = json.loads(raw)
    except json.JSONDecodeError as e:
        errors.append(f'papers.json: invalid JSON: {e}')
scan('papers.json', raw or '')


# Wikipedia citations are banned. en.wikisource.org (public-domain primary-source
# transcripts) is allowed, so only the wikipedia.org host is matched.
WIKIPEDIA = re.compile(r'(?i)(?:[a-z0-9-]+\.)*wikipedia\.org')
# Older long-form papers whose Wikipedia scrub is still pending: warn, do not fail.
WIKI_WARN_ONLY = {
    'chronosphere-geo-1757-company-era',
    'chronosphere-geo-2018-the-2010s',
    'chronosphere-religion-1700-confessional-world',
    'elite-theory-and-regime-cycles',
    'russian-religious-and-cosmic-philosophy',
}
wiki_hits = {}  # slug -> number of wikipedia.org occurrences

def check_wikipedia(slug, path, text):
    hits = list(WIKIPEDIA.finditer(text))
    if not hits:
        return
    wiki_hits[slug] = len(hits)
    lines = sorted({text.count('\n', 0, m.start()) + 1 for m in hits})
    msg = f'{path}: {len(hits)} wikipedia.org link(s)/citation(s) on line(s) {lines}'
    if slug in WIKI_WARN_ONLY:
        warnings.append(msg + ' (older long-form paper; Wikipedia scrub pending)')
    else:
        errors.append(msg + ' (Wikipedia citations are not allowed)')

listed = set()
if manifest is not None:
    tracks = {t['id'] for t in manifest.get('tracks', [])}
    papers = manifest.get('papers')
    if not isinstance(papers, list):
        errors.append('papers.json: "papers" must be a list')
        papers = []
    if manifest.get('count') != len(papers):
        errors.append(f'papers.json: count {manifest.get("count")} != {len(papers)} entries')
    slugs = set()
    for e in papers:
        s = e.get('slug', '?')
        for k in REQUIRED:
            if k not in e:
                errors.append(f'papers.json: {s}: missing field {k}')
        if s in slugs:
            errors.append(f'papers.json: duplicate slug {s}')
        slugs.add(s)
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', s):
            errors.append(f'papers.json: bad slug {s}')
        if e.get('track') not in tracks:
            errors.append(f'papers.json: {s}: unknown track {e.get("track")}')
        for k in ('title', 'dek'):
            if '—' in str(e.get(k, '')):
                errors.append(f'papers.json: {s}: em dash in {k}')
        f = e.get('file', '')
        listed.add(f)
        md = read(f)
        if md is None:
            continue
        scan(f, md)
        check_wikipedia(e.get('slug', s), f, md)
        if not md.lstrip().startswith('# '):
            errors.append(f'{f}: must start with a level-1 title')
        defs = set(re.findall(r'^\[\^(\w+)\]:', md, re.M))
        refs = set(re.findall(r'\[\^(\w+)\](?!:)', md))
        if refs - defs:
            errors.append(f'{f}: footnote refs without definitions: {sorted(refs - defs)}')
        if defs - refs:
            errors.append(f'{f}: footnote definitions never referenced in the text: {sorted(defs - refs)}')
        if len(defs) != e.get('footnotes_count'):
            errors.append(f'{f}: footnotes_count {e.get("footnotes_count")} != {len(defs)} definitions')
        bib = re.search(r'^## (Sources|Bibliography)\s*$', md, re.M)
        if not bib:
            errors.append(f'{f}: missing Sources/Bibliography section')
        else:
            sec = re.split(r'^## ', md[bib.end():], flags=re.M)[0]
            n_src = sum(1 for l in sec.split('\n')
                        if l.strip() and not re.fullmatch(r'(\*[^*]+\*|\*\*[^*]+\*\*)', l.strip()))
            if n_src == 0:
                errors.append(f'{f}: Sources/Bibliography section is empty')
            elif n_src != e.get('sources_count'):
                errors.append(f'{f}: sources_count {e.get("sources_count")} != {n_src} bibliography entries')

pdir = os.path.join(ROOT, 'papers')
for name in sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []:
    if f'papers/{name}' not in listed:
        errors.append(f'papers/{name}: file not listed in papers.json')

for extra in ['README.md', 'LICENSE']:
    t = read(extra)
    if t is not None:
        scan(extra, t)

for w in warnings:
    print('WARN ', w)
for e in errors:
    print('ERROR', e)
n = len(manifest.get('papers', [])) if manifest else 0
priv = sum(1 for e in errors if 'privacy/' in e)
wiki_new = sum(v for k, v in wiki_hits.items() if k not in WIKI_WARN_ONLY)
wiki_old = sorted(k for k in wiki_hits if k in WIKI_WARN_ONLY)
print(f'Checked {n} papers. Errors: {len(errors)}. Privacy hits: {priv}. Warnings: {len(warnings)}.')
print(f'Wikipedia hits: {wiki_new} in papers where Wikipedia is banned; '
      f'{len(wiki_old)} older long-form paper(s) still cite wikipedia.org'
      + (f' ({', '.join(wiki_old)})' if wiki_old else '') + '.')
sys.exit(1 if errors else 0)
