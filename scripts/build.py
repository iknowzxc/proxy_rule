"""Build shared Loon/Mihomo providers using only the Python standard library."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from ipaddress import ip_network
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
ORDER = 'MyDirect MyGlobal AI Trading TikTok SteamDownload SteamCN OneDrive iCloud Apple Microsoft Speedtest GlobalProxy'.split()
MANUAL = {'MyDirect', 'MyGlobal', 'SteamDownload', 'Trading'}
AUTO = [k for k in ORDER if k not in MANUAL]
TYPES = ['DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'AND', 'IP-CIDR', 'IP-CIDR6']
SKIP = {'PROCESS-NAME', 'IP-ASN', 'USER-AGENT', 'URL-REGEX', 'DOMAIN-REGEX'}
SPECIAL = {'AI': ['MetaAI', 'SukkaAI', 'bmOpen'], 'TikTok': ['MetaTK', 'bmTK']}
MEDIA = ['Netflix', 'Disney', 'Spotify', 'YouTube']
GROUPS = {'Telegram': ['Telegram', 'TG'], 'GitHub': ['GitHub'], 'Steam': ['Steam'],
          'Social': ['Twitter', 'Facebook', 'Instagram', 'LinkedIn'],
          'Google': ['Google', 'LGoogle'], 'GFW': ['GFW', 'ACL']}


def parse(name, text, trusted=False):
    rules = set()
    payload = name in ('TG', 'LGoogle', 'GFW')
    rows = [s.strip() for s in text.lstrip('\ufeff').splitlines()
            if s.strip() and not s.lstrip().startswith(('#', '//'))]
    if payload and (not rows or rows.pop(0) != 'payload:'):
        raise ValueError(f'{name} missing payload')
    for row in rows:
        if payload:
            m = re.fullmatch(r"""- (['"])([^'"]+)\1""", row)
            if not m:
                raise ValueError(f'{name} invalid payload item')
            item = m[2]
            if name == 'TG':
                row = ('IP-CIDR6,' if ':' in item else 'IP-CIDR,') + item
            else:
                row = 'DOMAIN-SUFFIX,' + item[2:] if item.startswith('+.') else 'DOMAIN,' + item
        if trusted and re.fullmatch(r'AND,\(\(DOMAIN-KEYWORD, [\w-]+\), \(DOMAIN-SUFFIX, [\w.-]+\)\)', row):
            rules.add(row)
            continue
        kind, _, value = row.partition(',')
        if kind in SKIP and not trusted:
            continue
        value = value.lower()
        if kind == 'DOMAIN-KEYWORD' and re.fullmatch(r'[a-z0-9_.-]+', value):
            rules.add(f'{kind},{value}')
        elif kind in TYPES[:2] and re.fullmatch(r'[a-z0-9_-]+(?:\.[a-z0-9_-]+)*', value):
            rules.add(f'{kind},{value}')
        elif kind in TYPES[4:] and re.fullmatch(r'[a-f0-9.:]+/\d+(,no-resolve)?', value):
            net = ip_network(value.split(',')[0], strict=False)
            if (net.version == 6) != (kind == 'IP-CIDR6'):
                raise ValueError(f'{name} wrong IP version')
            rules.add(f'{kind},{net},no-resolve')
        else:
            raise ValueError(f'{name} invalid rule {row[:100]!r}')
    if not rules:
        raise ValueError(f'{name} empty source')
    return rules


def current():
    return {k: parse(k, (ROOT / (k + '.list')).read_text('utf8'), True) for k in ORDER}


def adjust(name, rules):
    path = ROOT / 'overrides' / (name + '.json')
    if not path.exists():
        return rules.copy()
    data = json.loads(path.read_text('utf8'))
    add, remove = (parse(name, '\n'.join(data[key]), True) if data[key] else set()
                   for key in ['add', 'remove'])
    if add & remove:
        raise ValueError(f'{name} contradictory overrides')
    return (rules | add) - remove


def matches(rules, host):
    if 'DOMAIN,' + host in rules:
        return True
    parts = host.split('.')
    if any('DOMAIN-SUFFIX,' + '.'.join(parts[i:]) in rules for i in range(len(parts))):
        return True
    return any(s[15:] in host for s in rules if s.startswith('DOMAIN-KEYWORD,'))


ROUTES = json.loads((ROOT / 'scripts/routes.json').read_text('utf8'))
SHARED = set('google.com googleapis.com github.com microsoft.com apple.com cloudfront.net '
             'cloudflare.com amazonaws.com akamaihd.net azure.com azurefd.net bytedance.com '
             'auth0.com intercom.io stripe.com sentry.io co.uk com.cn com.au co.jp'.split())


def load(name, text, baseline):
    rules = parse(name, text)
    if not 0.80 * baseline <= len(rules) <= 1.25 * baseline:
        raise ValueError(f'{name} count {len(rules)} outside baseline {baseline}')
    return rules


def assess(name, old, new):
    reasons, pending = [], []
    if len(old ^ new) > max(5, min(150, len(old) // 5)):
        reasons.append('large change')
    if name in SPECIAL and old - new:
        reasons.append('service rule removed')
    for rule in sorted(new ^ old):
        kind, host = rule.split(',')[:2]
        if kind not in TYPES[:2] or '.' not in host or host in SHARED:
            reasons.append(rule)
        elif name in SPECIAL and rule in new:
            # Unknown service domains and shared parent domains need review.
            known = name == 'AI' and host.endswith(('.openai.com', '.claude.ai', '.chatgpt.com'))
            if not known and host not in ROUTES[name]:
                pending.append(rule)
    return reasons, pending


def review(name, old, new):
    blockers, pending = assess(name, old, new)
    return blockers + pending


def domains(rows):
    return {r.split(',')[1] for r in rows if r.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,'))}


def validate(rules, media):
    general = rules['GlobalProxy']
    for rows, others in [(general, media), (media, general)]:
        for host in domains(others):
            if matches(rows, host):
                raise ValueError(f'media conflict {host}')
    for kind in ['IP-CIDR,', 'IP-CIDR6,']:
        nets = [ip_network(s.split(',')[1]) for s in media if s.startswith(kind)]
        for row in general:
            if row.startswith(kind):
                net = ip_network(row.split(',')[1])
                if any(net.overlaps(n) for n in nets):
                    raise ValueError(f'media network conflict {net}')
    if 'IP-CIDR,91.105.192.0/23,no-resolve' not in general:
        raise ValueError('missing Telegram network')
    for expected, hosts in ROUTES.items():
        for host in hosts:
            actual = next((k for k in ORDER if matches(rules[k], host)), None)
            if actual != expected:
                raise ValueError(f'{host} expected {expected}, got {actual}')
    return sum(map(len, ROUTES.values()))


def source_map():
    return json.loads((ROOT / 'scripts/sources.json').read_text('utf8'))


def service_candidates(name, old, incoming):
    blockers, pending = assess(name, old, incoming)
    if blockers:
        # Keep the full diff for stage() to reject, even for a large batch of duplicates.
        return incoming
    # Only a retained suffix in the same list can make a new rule redundant.
    suffixes = {s for s in old & incoming if s.startswith('DOMAIN-SUFFIX,')}
    redundant = {s for s in incoming - old if s.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,'))
                 and matches(suffixes, s.split(',')[1])}
    pending = set(pending) - redundant
    if pending:
        message = f'{name}: {len(pending)} new domain rules held for review'
        report(f'### {message}')
        if os.getenv('GITHUB_ACTIONS') == 'true':
            print(f'::warning::{message}. See the job summary.')
        for rule in sorted(pending):
            report(f'- `{rule}`')
        report('')
    return incoming - redundant - pending


def generate(data, old):
    def combine(keys):
        return set().union(*(data[n] for n in keys))

    out = {k: old[k] for k in MANUAL}
    for k in AUTO:
        if k in SPECIAL:
            rows = combine(SPECIAL[k])
        elif k == 'GlobalProxy':
            rows = set().union(*(combine(names) for names in GROUPS.values()))
        else:
            rows = data[k]
        out[k] = adjust(k, rows)
        if k in SPECIAL:
            out[k] = service_candidates(k, old[k], out[k])
    for name, specific in [('Apple', 'iCloud'), ('Microsoft', 'OneDrive')]:
        other = out[specific]
        out[name] = {s for s in out[name] - other if not (
            s.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,')) and matches(other, s.split(',')[1]))}
    out['Microsoft'] -= out['AI']
    return out


def render(name, rows):
    def key(row):
        return TYPES.index(row.split(',')[0]), row
    return '\n'.join(sorted(rows, key=None if name in ('Apple', 'GlobalProxy') else key)) + '\n'


def download(name, spec, cache=None):
    if cache:
        return load(name, (cache / name).read_text('utf8'), spec['baseline'])
    url = spec['url']
    endpoints = [url, url]
    prefix = 'https://raw.githubusercontent.com/'
    if url.startswith(prefix):
        owner, project, ref, path = url[len(prefix):].split('/', 3)
        endpoints.append(f'https://cdn.jsdelivr.net/gh/{owner}/{project}@{ref}/{path}')
    for attempt, endpoint in enumerate(endpoints):
        try:
            with urlopen(endpoint, timeout=20) as response:
                raw = response.read(2000001)
                if response.status != 200 or len(raw) > 2000000 or not response.url.startswith('https://'):
                    raise ValueError('invalid response')
            return load(name, raw.decode('utf8'), spec['baseline'])
        except (OSError, ValueError) as error:
            if attempt + 1 == len(endpoints):
                raise ValueError(f'{name} download failed: {error}') from error
            time.sleep(1 + attempt)


def config():
    providers = {k: {'type': 'file', 'behavior': 'classical', 'format': 'text',
                     'path': f'./{k}.list'} for k in ORDER}
    return {'mode': 'rule', 'rule-providers': providers,
            'rules': [f'RULE-SET,{k},DIRECT' for k in ORDER] + ['MATCH,DIRECT']}


def check_mihomo(executable, new):
    with tempfile.TemporaryDirectory() as tmp:
        for name in ORDER:
            path = Path(tmp) / (name + '.list')
            if name in MANUAL:
                path.write_bytes((ROOT / path.name).read_bytes())
            else:
                path.write_bytes(render(name, new[name]).encode())
        (Path(tmp) / 'config.yaml').write_text(json.dumps(config()), encoding='utf8')
        subprocess.run([executable, '-t', '-d', tmp], check=True, timeout=45)


def report(line):
    print(line, flush=True)
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf8') as out:
            print(line, file=out)


def stage(old, new, target):
    problems = []
    for k in AUTO:
        added, removed = new[k] - old[k], old[k] - new[k]
        report(f'- {k}  {len(new[k])} (+{len(added)} / -{len(removed)})')
        for label, changes in [('+', added), ('-', removed)]:
            for row in sorted(changes)[:150]:
                report(f'  - `{label} {row}`')
        problems.extend(f'{k} {why}' for why in review(k, old[k], new[k]))
    if problems:
        report('Review required. No publication. ' + ', '.join(problems[:20]))
        raise ValueError('manual review required')
    target.mkdir(parents=True, exist_ok=True)
    for k in AUTO:
        (target / (k + '.list')).write_bytes(render(k, new[k]).encode())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', type=Path, help='local input directory for offline tests')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mihomo', required=True)
    args = parser.parse_args()
    old = current()
    with ThreadPoolExecutor(6) as pool:
        tasks = {k: pool.submit(download, k, spec, args.cache) for k, spec in source_map().items()}
        data = {k: job.result() for k, job in tasks.items()}
    new = generate(data, old)
    media = set().union(*(data[k] for k in MEDIA))
    count = validate(new, media)
    check_mihomo(args.mihomo, new)
    report(f'Checked {len(data)} sources, {count} routes and {len(domains(media))} streaming domains.\n')
    stage(old, new, args.output)


if __name__ == '__main__':
    main()
