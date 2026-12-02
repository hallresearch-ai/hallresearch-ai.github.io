"""Apply website-local Research Guide notebook availability to rendered source HTML."""
from pathlib import Path
import re
from urllib.parse import urlsplit

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
GUIDE_SLUGS = [
    'governing-ai-agents',
    'adversarial-testing',
    'evidence-ai-performance',
    'learning-from-ai-failures',
    'ai-risk-management',
    'ai-and-labor',
]
NOTEBOOK_TITLE_TO_SLUG = {
    'Governing AI Agents': 'governing-ai-agents',
    'Adversarial Testing for Secure AI Systems': 'adversarial-testing',
    'Evidence for AI Performance and Safety': 'evidence-ai-performance',
    'Learning from AI Failures': 'learning-from-ai-failures',
    'AI Risk Management & Governance': 'ai-risk-management',
    'AI and Labor Resources': 'ai-and-labor',
}

def node_text(node):
    return re.sub(r'\s+', ' ', node.text_content()).strip()

def load_notebook_links():
    path = ROOT / 'notebook_links.md'
    if not path.exists():
        raise RuntimeError('Missing website notebook availability file: notebook_links.md')
    entries = {}
    pattern = re.compile(r'^-\s+(.+?):\s+(https://\S+)\s*$')
    for line in path.read_text().splitlines():
        match = pattern.match(line)
        if not match:
            continue
        title, url = match.groups()
        if title not in NOTEBOOK_TITLE_TO_SLUG:
            raise RuntimeError(f'Unknown Research Guide notebook title: {title}')
        parsed = urlsplit(url)
        if parsed.netloc != 'notebook.google.com' or not re.fullmatch(r'/notebook/[0-9a-f-]+', parsed.path):
            raise RuntimeError(f'Unexpected Research Guide notebook URL: {url}')
        slug = NOTEBOOK_TITLE_TO_SLUG[title]
        if slug in entries:
            raise RuntimeError(f'Duplicate Research Guide notebook: {title}')
        entries[slug] = {'title': title, 'url': url}
    expected = set(NOTEBOOK_TITLE_TO_SLUG.values())
    if set(entries) != expected:
        raise RuntimeError(f'Notebook link set differs from the expected six guides: {sorted(set(entries) ^ expected)}')
    return entries

def display_title(source_title, slug, notebooks):
    if slug in notebooks:
        return notebooks[slug]['title']
    return re.sub(r'\s*\[INSERT[^]]*\]\s*$', '', source_title).strip()

def replace_contents(node, strong_text, remainder):
    for child in list(node):
        node.remove(child)
    node.text = None
    strong = etree.SubElement(node, 'strong')
    strong.text = strong_text
    strong.tail = ' ' + remainder

def mark_checklist_complete(document, label):
    matches = [item for item in document.xpath('.//li') if node_text(item).lstrip('☑☐ ').strip() == label]
    if len(matches) != 1:
        raise RuntimeError(f'Expected one Research Guide checklist item: {label}')
    item = matches[0]
    spans = item.xpath('./span[contains(concat(" ", normalize-space(@class), " "), " task-status ")]')
    inputs = item.xpath('./input[@type="checkbox"]')
    if spans:
        spans[0].text = '☑'
        spans[0].set('aria-label', 'Completed')
    elif inputs:
        inputs[0].set('checked', '')
    else:
        raise RuntimeError(f'Research Guide checklist control not found: {label}')

def replace_progress_tip(paragraph):
    for child in list(paragraph):
        paragraph.remove(child)
    paragraph.text = 'Tip. '
    strong = etree.SubElement(paragraph, 'strong')
    strong.text = 'Why publish the catalog before everything is finished?'
    line_break = etree.SubElement(paragraph, 'br')
    line_break.tail = 'The initial catalog is now publicly available through six interactive notebooks. Individual guide pages, documentation, and future additions remain under development.'

def set_title_cell(cell, title, notebook=None):
    for child in list(cell):
        cell.remove(child)
    cell.text = None
    if notebook:
        link = etree.SubElement(cell, 'a', href=notebook['url'], target='_blank', rel='noopener noreferrer', **{'class': 'guide-notebook-link'})
        link.text = title
    else:
        strong = etree.SubElement(cell, 'strong')
        strong.text = title
    status = etree.SubElement(cell, 'span', **{'class': 'guide-table-status'})
    status.getprevious().tail = ' '
    status.text = 'Interactive notebook available' if notebook else 'Coming soon'

def guide_table(document):
    for table in document.xpath('.//table'):
        headers = [node_text(x) for x in table.xpath('.//thead//th')]
        if 'Research guide' in headers:
            return table
    raise RuntimeError('Research Guide catalog table not found')

def profile_guide_table(document):
    for table in document.xpath('.//table'):
        headers = [node_text(x) for x in table.xpath('.//thead//th')]
        if 'Planned guide' in headers:
            return table
    raise RuntimeError('Organization profile Research Guide table not found')

def catalog_rows(document, notebooks=None):
    notebooks = notebooks or load_notebook_links()
    rows = []
    for row, slug in zip(guide_table(document).xpath('.//tbody/tr'), GUIDE_SLUGS):
        cells = row.findall('td')
        title_nodes = cells[1].xpath('./a|./strong')
        source_title = node_text(title_nodes[0]) if title_nodes else node_text(cells[1])
        rows.append({
            'slug': slug,
            'title': display_title(source_title, slug, notebooks),
            'count': node_text(cells[2]),
            'description': node_text(cells[3]),
            'notebook_url': notebooks.get(slug, {}).get('url'),
        })
    if len(rows) != len(GUIDE_SLUGS):
        raise RuntimeError('Research Guide catalog changed; review notebook routing before building')
    return rows

def apply_notebook_overlay(document, source_key):
    notebooks = load_notebook_links()
    if source_key == 'ai_research_guides/README.md':
        rows = catalog_rows(document, notebooks)
        mark_checklist_complete(document, 'Establish public interactive-notebook access')
        for row_node, row in zip(guide_table(document).xpath('.//tbody/tr'), rows):
            set_title_cell(row_node.findall('td')[1], row['title'], notebooks.get(row['slug']))
        for badge in document.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " badge ")]'):
            if node_text(badge) == 'Status: Under Construction':
                badge.text = 'Status: Interactive notebooks available'
        for paragraph in document.xpath('.//p'):
            value = node_text(paragraph)
            if 'This repository is under active construction.' in value:
                replace_contents(paragraph, 'All six interactive notebooks are now available.', 'Open them from the catalog below. Google sign-in may be required.')
            elif value.startswith('We are preparing the first public collection'):
                paragraph.text = 'The initial public collection now includes six interactive notebooks, available from the catalog below.'
            elif value == 'These six guides are being prepared for the initial public release.':
                paragraph.text = 'All six guides now have interactive notebooks available.'
            elif 'Interactive access is coming soon.' in value:
                replace_contents(paragraph, 'Interactive access.', 'All six guide notebooks are available now.')
            elif value.startswith('Each title above will eventually link'):
                paragraph.text = 'Each title above links to its interactive research notebook.'
            elif value.startswith('Our first goal is deliberately modest'):
                paragraph.text = 'The initial six notebooks are public. The next phase focuses on supporting guide pages, manifests, metadata, documentation, cross-links, and selective expansion.'
            elif 'Why publish the catalog before everything is finished?' in value:
                replace_progress_tip(paragraph)
            elif value.startswith('Where rights and platform constraints allow'):
                paragraph.text = 'All six interactive research environments are publicly accessible. Where rights and platform constraints allow, supporting guide pages and source manifests will also be made openly accessible.'
            elif value.startswith('Repository status: active development'):
                updated = 'Repository status: active development. The initial six notebooks are publicly available; supporting guide contents, metadata, source counts, and access arrangements may continue to evolve.'
                sub = paragraph.find('sub')
                if sub is not None:
                    sub.text = updated
                else:
                    paragraph.text = updated
    elif source_key == '.github/profile/README.md':
        for heading in document.xpath('.//h3'):
            if node_text(heading) == '03 · AI Research Guides — Coming soon':
                heading.text = '03 · AI Research Guides'
        for paragraph in document.xpath('.//p'):
            value = node_text(paragraph)
            if value.startswith('The forthcoming Research Guides will provide'):
                paragraph.text = 'Research Guides provide focused pathways through selected Library materials. All six initial interactive notebooks are now available.'
            elif 'The AI Research Guides are under construction and have not yet been released.' in value:
                replace_contents(paragraph, 'All six interactive Research Guide notebooks are available.', 'Google sign-in may be required to open them.')
            elif value.startswith('Preview the planned Research Guide catalog'):
                for link in paragraph.xpath('.//a'):
                    link.text = 'Browse the Research Guide catalog →'
            elif value.startswith('When released, use AI Research Guides'):
                paragraph.text = 'Use AI Research Guides for smaller, curated pathways organized around focused research questions.'
        for item in document.xpath('.//li'):
            if node_text(item).startswith('When released, use AI Research Guides'):
                item.text = 'Use AI Research Guides for smaller, curated pathways organized around focused research questions.'
        table = profile_guide_table(document)
        table.xpath('.//thead//th')[0].text = 'Research guide'
        for row, slug in zip(table.xpath('.//tbody/tr'), GUIDE_SLUGS):
            cells = row.findall('td')
            notebook = notebooks.get(slug)
            title = display_title(node_text(cells[0]), slug, notebooks)
            for child in list(cells[0]):
                cells[0].remove(child)
            cells[0].text = None
            if notebook:
                link = etree.SubElement(cells[0], 'a', href=notebook['url'], target='_blank', rel='noopener noreferrer', **{'class': 'guide-notebook-link'})
                link.text = title
            else:
                cells[0].text = title
            cells[2].text = 'Available' if notebook else 'Coming soon'
    return document
