#!/usr/bin/env python3
"""Refresh public, commit-pinned HallResearch.ai source snapshots (stdlib only)."""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'content' / 'upstream'
REQUIRED = ['.github', 'ai_governance_policy_resources',
            'ai_assessment_implementation_resources', 'ai_research_guides']

def arguments():
    parser = argparse.ArgumentParser(description='Refresh reviewed HallResearch.ai source snapshots.')
    parser.add_argument('--repo', action='append', choices=REQUIRED, dest='repos',
                        help='Refresh only this repository. Repeat to select more than one; omit to refresh all.')
    return parser.parse_args()

def get(url):
    request = urllib.request.Request(url, headers={
        'User-Agent': 'HallResearch-Library-Snapshot',
        'Accept': 'application/vnd.github+json' if 'api.github.com' in url else '*/*'})
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read()

def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')

def fetch_repo(repo, destination):
    name, branch = repo['name'], repo['default_branch']
    commit = json.loads(get(f'https://api.github.com/repos/hallresearch-ai/{name}/commits/{branch}'))
    sha = commit['sha']
    tree = json.loads(get(f'https://api.github.com/repos/hallresearch-ai/{name}/git/trees/{sha}?recursive=1'))
    if tree.get('truncated'):
        raise RuntimeError(f'Incomplete tree for {name}')
    folder = destination / name
    folder.mkdir(parents=True, exist_ok=True)
    info = {k: repo.get(k) for k in ('name', 'html_url', 'description', 'default_branch',
            'archived', 'license', 'homepage', 'pushed_at')}
    info.update(commit=sha, commit_date=commit['commit']['committer']['date'])
    save_json(folder / 'repository.json', info)
    save_json(folder / 'tree.json', tree)
    files, notebook_data, bibliography_data = [], [], []
    for item in tree['tree']:
        if item['type'] != 'blob':
            continue
        path = item['path']
        basename = Path(path).name.upper()
        is_text = path.lower().endswith('.md') or basename.startswith(('LICENSE', 'COPYING')) or basename.endswith('_LICENSE')
        is_notebook = path.endswith('.ipynb')
        is_bib = path.endswith('.bib')
        if not (is_text or is_notebook or is_bib):
            continue
        url = f'https://raw.githubusercontent.com/hallresearch-ai/{name}/{sha}/' + urllib.parse.quote(path, safe='/')
        raw = get(url)
        if is_text:
            target = folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            files.append({'path': path, 'source_url': url, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)})
        elif is_notebook:
            notebook = json.loads(raw)
            cells = notebook.get('cells', [])
            notebook_data.append({'path': path, 'sha256': hashlib.sha256(raw).hexdigest(),
                'bytes': len(raw), 'cells': len(cells), 'markdown': [''.join(c.get('source', [])) for c in cells if c.get('cell_type') == 'markdown'],
                'code': [''.join(c.get('source', [])) for c in cells if c.get('cell_type') == 'code']})
        elif is_bib:
            import re
            entries = re.findall(r'(?m)^\s*@([a-zA-Z]+)\s*\{([^,]+),', raw.decode('utf-8', errors='replace'))
            bibliography_data.append({'path': path, 'sha256': hashlib.sha256(raw).hexdigest(),
                'bytes': len(raw), 'entries': len(entries), 'sample_keys': [e[1] for e in entries[:8]]})
    if notebook_data:
        save_json(folder / 'notebook-inspection.json', notebook_data)
    if bibliography_data:
        save_json(folder / 'bibliography-inspection.json', bibliography_data)
    print(f'{name}: {sha[:12]}, {len(tree["tree"])} paths, {len(files)} text files, {len(notebook_data)} notebooks inspected', flush=True)
    return {'repo': name, 'commit': sha, 'commit_date': info['commit_date'],
            'default_branch': branch, 'archived': repo['archived'], 'files': files}

def main():
    args = arguments()
    names = list(dict.fromkeys(args.repos or REQUIRED))
    org_url = 'https://api.github.com/orgs/hallresearch-ai/repos?per_page=100&type=public'
    repos = json.loads(get(org_url))
    if len(repos) == 100:
        raise RuntimeError('Organization pagination required; refuse an incomplete inventory')
    staging = Path(tempfile.mkdtemp(prefix='upstream-refresh-', dir=ROOT / 'content'))
    by_name = {r['name']: r for r in repos}
    missing = set(names) - by_name.keys()
    if missing:
        shutil.rmtree(staging)
        raise RuntimeError(f'Required repositories missing: {missing}')
    manifest_path = ROOT / 'content' / 'source-manifest.json'
    previous_manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
    if args.repos and (not previous_manifest or not DEST.exists()):
        shutil.rmtree(staging)
        raise RuntimeError('A selective refresh requires an existing complete snapshot and manifest')
    if args.repos:
        shutil.copytree(DEST, staging, dirs_exist_ok=True)
        for name in names:
            shutil.rmtree(staging / name, ignore_errors=True)
    checked_at = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            snapshots = list(pool.map(lambda repo: fetch_repo(repo, staging), [by_name[n] for n in names]))
    except Exception:
        shutil.rmtree(staging)
        raise
    for snapshot in snapshots:
        snapshot['checked_at_utc'] = checked_at
    if previous_manifest and args.repos:
        combined = {item['repo']: item for item in previous_manifest['repositories']}
        for item in combined.values():
            item.setdefault('checked_at_utc', previous_manifest['checked_at_utc'])
        combined.update({item['repo']: item for item in snapshots})
        snapshots = [combined[name] for name in REQUIRED]
    existing_inventory_path = DEST / 'organization-repositories.json'
    existing_inventory = json.loads(existing_inventory_path.read_text()) if existing_inventory_path.exists() else []
    inventory = {item['name']: item for item in existing_inventory}
    for name in names:
        inventory[name] = {k: by_name[name].get(k) for k in ('name', 'html_url', 'description', 'archived', 'default_branch')}
    inventory_order = [item['name'] for item in existing_inventory if item['name'] in inventory]
    inventory_order.extend(name for name in REQUIRED if name in inventory and name not in inventory_order)
    save_json(staging / 'organization-repositories.json', [inventory[name] for name in inventory_order])
    manifest = {'checked_at_utc': checked_at,
                'authority': 'https://github.com/hallresearch-ai', 'repositories': snapshots}
    temporary_manifest = manifest_path.with_suffix('.json.tmp')
    save_json(temporary_manifest, manifest)
    backup = ROOT / 'content/upstream-previous'
    if backup.exists(): shutil.rmtree(backup)
    if DEST.exists(): os.replace(DEST, backup)
    os.replace(staging, DEST)
    os.replace(temporary_manifest, manifest_path)
    if backup.exists(): shutil.rmtree(backup)
    print('Authoritative source snapshots refreshed: ' + ', '.join(names), flush=True)

if __name__ == '__main__':
    main()
