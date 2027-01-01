import unittest
from unittest.mock import patch
from pathlib import Path


class Tests(unittest.TestCase):
    maxDiff = 400

    def test_sources(self):
        import build as b
        self.assertEqual(b.parse('GFW', "payload:\n  - '+.Test.org'\n  - 'www.example.net'"),
                         {'DOMAIN-SUFFIX,test.org', 'DOMAIN,www.example.net'})
        self.assertEqual(b.parse('TG', "payload:\n  - '2001:db8::/32'"),
                         {'IP-CIDR6,2001:db8::/32,no-resolve'})
        for bad in ('<html>error', '', '# no data', 'DOMAIN,abc.com,DIRECT',
                    'IP-CIDR,not-a-network', 'MATCH,proxy', 'DOMAIN,foo..com'):
            with self.assertRaises(ValueError):
                b.parse('Apple', bad)
        self.assertEqual(b.parse('Apple', 'DOMAIN,ok.net\nPROCESS-NAME,skip\nIP-ASN,123'),
                         {'DOMAIN,ok.net'})

    def test_quoted_payloads(self):
        import build as b
        for name in ('LGoogle', 'GFW'):
            with self.subTest(source=name):
                self.assertEqual(b.parse(name, 'payload:\n  - "+.Test.org"\n  - \'www.example.net\''),
                                 {'DOMAIN-SUFFIX,test.org', 'DOMAIN,www.example.net'})
        self.assertEqual(b.parse('TG', 'payload:\n  - "91.105.192.0/23"\n  - "2001:db8::/32"'),
                         {'IP-CIDR,91.105.192.0/23,no-resolve', 'IP-CIDR6,2001:db8::/32,no-resolve'})

    def test_invalid_payloads(self):
        import build as b
        for item in ('"example.org\'', '\'example.org"', '"example.org', 'example.org',
                     '""', '"example.org" extra', '"example.org,DIRECT"'):
            with self.subTest(item=item), self.assertRaises(ValueError):
                b.parse('GFW', f'payload:\n  - {item}')
        with self.assertRaises(ValueError):
            b.parse('TG', 'payload:\n  - "91.105.192.0/99"')

    def test_stitch_exclusions_preserve_ai_review(self):
        import build as b
        incoming = {'DOMAIN,stitch.googleapis.com', 'DOMAIN-SUFFIX,stitch.google.com',
                    'DOMAIN-SUFFIX,stitch.withgoogle.com'}
        old = b.current()['AI']
        self.assertFalse(b.adjust('AI', incoming) & incoming)
        self.assertTrue(b.review('AI', old, old | {'DOMAIN,unknown-service.googleapis.com'}))

    def test_redundant_service_subdomains(self):
        import build as b
        old = b.current()
        inputs = {name: set() for name in b.source_map()}
        inputs['MetaAI'] = old['AI']
        extra = {'DOMAIN-SUFFIX,ads-api.tiktok.com', 'DOMAIN-SUFFIX,ads-sg.tiktok.com',
                 'DOMAIN-SUFFIX,ads.tiktok.com', 'DOMAIN-SUFFIX,analytics-sg.tiktok.com',
                 'DOMAIN,api.ads.tiktok.com'}
        inputs['MetaTK'] = old['TikTok'] | extra
        result = b.generate(inputs, old)
        self.assertEqual(result['TikTok'], old['TikTok'])
        self.assertEqual(result['AI'], old['AI'])
        self.assertTrue(b.matches(result['TikTok'], 'api.ads.tiktok.com'))

    def test_pending_services_keep_previous_routes_and_allow_safe_updates(self):
        import build as b
        import tempfile
        old = b.current()
        inputs = {name: set() for name in b.source_map()}
        inputs.update({k: old[k] for k in b.AUTO})
        pending = {'DOMAIN-SUFFIX,overlap.example', 'DOMAIN-SUFFIX,pending-ai.example'}
        inputs['MetaAI'] = old['AI'] | pending | {'DOMAIN,already-covered.openai.com'}
        inputs['MetaTK'] = old['TikTok'] | {'DOMAIN-SUFFIX,nottiktok.example.com'}
        old['GlobalProxy'].add('DOMAIN-SUFFIX,overlap.example')
        inputs['GFW'] = old['GlobalProxy'] | {'DOMAIN,extra.example.org'}
        inputs['Microsoft'] = old['Microsoft'] | {'DOMAIN-SUFFIX,pending-ai.example'}
        with patch.dict('os.environ', GITHUB_ACTIONS='true'), patch('builtins.print') as log, \
                tempfile.TemporaryDirectory() as temp:
            result = b.generate(inputs, old)
            self.assertEqual(result['AI'], old['AI'])
            self.assertEqual(result['TikTok'], old['TikTok'])
            self.assertIn('DOMAIN-SUFFIX,pending-ai.example', result['Microsoft'])
            self.assertIn('DOMAIN-SUFFIX,overlap.example', result['GlobalProxy'])
            b.stage(old, result, Path(temp))
            self.assertIn('DOMAIN,extra.example.org', (Path(temp) / 'GlobalProxy.list').read_text('utf8'))
            warnings = [c.args[0] for c in log.call_args_list if c.args[0].startswith('::warning::')]
            self.assertEqual(len(warnings), 2)
            for item in pending | {'DOMAIN-SUFFIX,nottiktok.example.com'}:
                self.assertIn(item, str(log.call_args_list))

    def test_pending_services_do_not_bypass_blockers(self):
        import build as b
        old = b.current()
        pending = {'DOMAIN-SUFFIX,pending-ai.example'}
        for changes in [{'DOMAIN-SUFFIX,googleapis.com'}, {'DOMAIN-SUFFIX,com'},
                        {'DOMAIN-KEYWORD,broad'}, {'IP-CIDR,0.0.0.0/0,no-resolve'},
                        {'DOMAIN-SUFFIX,chatgpt.com'},
                        {f'DOMAIN-SUFFIX,a{i}.chatgpt.com' for i in range(100)}]:
            with self.subTest(change=min(changes)):
                inputs = {name: set() for name in b.source_map()}
                inputs['MetaAI'] = (old['AI'] ^ changes) | pending
                result = b.generate(inputs, old)
                self.assertTrue(b.assess('AI', old['AI'], result['AI'])[0])

    def test_existing_lists(self):
        import build as b
        for k in b.ORDER:
            rules = b.parse(k, (b.ROOT / (k + '.list')).read_text('utf8'), True)
            if k == 'AI':
                self.assertEqual(sum(s.startswith('AND,') for s in rules), 3)

    def test_policy(self):
        import build as b
        old = b.current()
        self.assertTrue(b.matches(old['OneDrive'], 'test.onedrive.net'))
        self.assertFalse(b.matches(old['GlobalProxy'], 'www.youtube.com'))
        self.assertEqual(b.adjust('GlobalProxy', {'DOMAIN-SUFFIX,cloudfront.net'}) &
                         {'DOMAIN-SUFFIX,cloudfront.net'}, set())
        self.assertNotIn('DOMAIN-SUFFIX,stripe.com', b.adjust('AI', {'DOMAIN-SUFFIX,stripe.com'}))
        self.assertEqual(b.adjust('iCloud', {'DOMAIN-SUFFIX,cdn-apple.com'}),
                         {'DOMAIN-SUFFIX,icloud.com.edgekey.net'})

    def test_safety(self):
        import build as b
        old = b.current()
        for row in ['DOMAIN-SUFFIX,com', 'DOMAIN-KEYWORD,broad', 'IP-CIDR,0.0.0.0/0,no-resolve',
                    'DOMAIN-SUFFIX,github.com', 'DOMAIN-SUFFIX,googleapis.com']:
            self.assertTrue(b.review('AI', old['AI'], old['AI'] | {row}))
        self.assertTrue(b.review('AI', old['AI'], old['AI'] - {'DOMAIN-SUFFIX,chatgpt.com'}))
        self.assertFalse(b.review('AI', old['AI'], old['AI'] | {'DOMAIN,test.openai.com'}))
        self.assertTrue(b.review('GlobalProxy', old['GlobalProxy'], old['GlobalProxy'] | {'DOMAIN-SUFFIX,cloudfront.net'}))
        for k in b.MANUAL:
            self.assertNotIn(k, b.AUTO)
        with self.assertRaises(ValueError):
            b.load('GFW', "payload:\n  - '+.short.io'", 4500)

    def test_routing(self):
        import build as b
        rules = b.current()
        rules['GlobalProxy'].add('DOMAIN-SUFFIX,googleapis.com')
        with self.assertRaises(ValueError):
            b.validate(rules, {'DOMAIN-SUFFIX,youtube.googleapis.com'})

    def test_documentation(self):
        import build as b
        import re
        doc = (b.ROOT / 'README.md').read_text('utf8')
        rows = re.findall(r'^\| \[(\w+)\.list\]\([^)]+\) \| (\w+) \|', doc, re.M)
        self.assertEqual([k for k, _ in rows], b.ORDER)
        self.assertEqual([g for _, g in rows],
                         'DIRECT Global AI Trading TikTok DIRECT DIRECT OneDrive iCloud Apple Microsoft Speedtest Global'.split())
        self.assertNotRegex(doc, r'(?<![A-Za-z0-9_])PROXY(?![A-Za-z0-9_])')
        self.assertEqual(list(b.ROUTES), b.ORDER)

    def test_generation(self):
        import build as b
        old = b.current()
        sources = {n: {'DOMAIN,example.org'} for n in b.source_map()}
        sources.update({k: old[k] for k in b.AUTO})
        sources['Apple'] |= {'DOMAIN-SUFFIX,icloud.com'}
        sources['Microsoft'] |= {'DOMAIN-SUFFIX,onedrive.com'}
        sources['MetaTK'] = {'DOMAIN-SUFFIX,tiktokvapp.com'}
        sources['MetaAI'] = {'DOMAIN,notebooklm-pa.googleapis.com'}
        sources['GFW'] = {'DOMAIN-SUFFIX,cloudfront.net', 'DOMAIN,github.com'}
        new = b.generate(sources, old)
        self.assertIn('DOMAIN,github.com', new['GlobalProxy'])
        self.assertNotIn('DOMAIN-SUFFIX,cloudfront.net', new['GlobalProxy'])
        self.assertIn('DOMAIN,notebooklm-pa.googleapis.com', new['AI'])
        self.assertIn('DOMAIN-SUFFIX,tiktokvapp.com', new['TikTok'])
        self.assertNotIn('DOMAIN-SUFFIX,icloud.com', new['Apple'])
        self.assertNotIn('DOMAIN-SUFFIX,onedrive.com', new['Microsoft'])
        for k in b.MANUAL:
            self.assertEqual(old[k], new[k])
        for k in b.AUTO:
            self.assertEqual(b.parse(k, b.render(k, old[k]), True), old[k])

    def test_unchanged_order(self):
        import build as b
        for k, rows in b.current().items():
            if k in b.AUTO:
                self.assertEqual(b.render(k, rows).splitlines(),
                                 (b.ROOT / (k + '.list')).read_text('utf8').splitlines())

    def test_file_inputs(self):
        import build as b
        import tempfile
        with tempfile.TemporaryDirectory() as name:
            cache = Path(name)
            (cache / 'TG').write_text("payload:\n  - '10.2.0.0/16'", encoding='utf8')
            self.assertEqual(b.download('TG', {'baseline': 1}, cache),
                             {'IP-CIDR,10.2.0.0/16,no-resolve'})
            (cache / 'TG').write_text('<html>403</html>', encoding='utf8')
            with self.assertRaises(ValueError):
                b.download('TG', {'baseline': 1}, cache)

    @patch('build.report', lambda line: None)
    def test_publish_scope(self):
        import build as b
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            old = b.current()
            sample = {k: set(v) for k, v in old.items()}
            sample['AI'].add('DOMAIN-SUFFIX,com')
            with self.assertRaises(ValueError):
                b.stage(old, sample, target)
            self.assertFalse(list(target.iterdir()))
            b.stage(old, old, target)
            self.assertEqual({f.stem for f in target.iterdir()}, set(b.AUTO))
            self.assertEqual(list(b.config()['rule-providers']), b.ORDER)
