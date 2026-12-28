"""Run python3 tests.py or python3 tests.py --full from the repository root."""
import csv
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, deque
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FULL = '--full' in sys.argv
if FULL:
    sys.argv.remove('--full')
sys.dont_write_bytecode = True


def load_module(name, folder):
    spec = importlib.util.spec_from_file_location(name, ROOT / folder / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True)


def distances(adj, s, excluded=()):
    dist = {s: 0}
    queue = deque([s])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v not in dist and v not in excluded:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


class Programs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.sets = Path(tmp.name) / 'sets'
        cls.graph = Path(tmp.name) / 'graph'
        for folder, exe in [('hm1-bonus', cls.sets), ('hm2-bonus', cls.graph)]:
            run(os.environ.get('CXX', 'c++'), '-std=c++17', '-O3', '-Wall',
                '-Wextra', ROOT / folder / (exe.name + '.cpp'), '-o', exe)

    def test_sets_examples(self):
        self.assertIn('OK 512', run(self.sets))
        self.assertEqual(run(self.sets, '3', 'A-B=A').strip(), 'FAIL 10 A={0} B={0}')
        self.assertEqual(run(self.sets, '0', 'A=!A', 'fast').strip(), 'OK 1')

    def test_sets_modes(self):
        for law in ('!(A|B)=!A&!B', 'A&(B|C)=(A&B)|(A&C)', '(A-B)-C=A-(B-C)',
                    'A^B=B^A', '!!A=A', 'A-B=A', '!(A&B)=!A|!B'):
            for n in (0, 1, 2, 3):
                with self.subTest(law=law, n=n):
                    base = run(self.sets, str(n), law)
                    fast = run(self.sets, str(n), law, 'fast')
                    self.assertEqual(base.split()[0], fast.split()[0])

    def test_parser_error(self):
        p = subprocess.run([self.sets, '3', 'A=B)'], text=True, capture_output=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("Position 4: extra ')'", p.stderr)

    def test_ventilation(self):
        fuzzy = load_module('fuzzy', 'hm1-bonus')
        self.assertEqual(fuzzy.scenario(F(1, 10)), (44, F(5140, 3), F(1285, 33), 5))
        self.assertEqual(fuzzy.scenario(F(9, 10)), (57, F(19945, 6), F(19945, 342), 95))

    def test_graph_and_witnesses(self):
        rows = csv.reader(run(self.graph, 'arcs').splitlines())
        self.assertEqual(next(rows), ['source', 'target'])
        arcs = [(int(a), int(b)) for a, b in rows]
        self.assertEqual(len(arcs), 50000)
        self.assertEqual(len(set(arcs)), 50000)
        self.assertTrue(all(0 <= a < 10000 and 0 <= b < 10000 and a != b for a, b in arcs))
        self.assertEqual(sum(a//500 == b//500 for a, b in arcs), 39373)
        adj = [set() for _ in range(10000)]
        degree = Counter()
        for a, b in arcs:
            adj[a].add(b)
            adj[b].add(a)
            degree.update([a, b])
        first = distances(adj, 190)
        self.assertEqual((len(first), first[6648]), (10000, 7))
        hubs = set(sorted(degree, key=lambda i: (-degree[i], i))[:20])
        self.assertEqual(hubs, set(range(0, 10000, 500)))
        after = distances(adj, 130, hubs)
        self.assertEqual((len(after), after[7231]), (9979, 8))
        self.assertEqual(set(range(10000)) - hubs - after.keys(), {6328})

    @unittest.skipUnless(FULL, 'Use --full to check all graph models')
    def test_all_graph_models(self):
        rows = [dict(field.split('=') for field in line.split())
                for line in run(self.graph).splitlines() if line.startswith('n=')]
        self.assertEqual(len(rows), 12)
        self.assertEqual(rows[0]['ok'], '49994968/49995000')
        self.assertEqual(rows[1]['ok'], '49677079/49795210')
        self.assertEqual([int(r['D']) for r in rows], [7,8,7,7,7,9,7,10,8,8,6,10])
        self.assertEqual([int(r['components']) for r in rows], [1,2,2,2,1,2,1,4,1,1,3,6])

    def test_resolver(self):
        r = load_module('resolver', 'hm4-bonus')
        a = sorted([r.S, r.B1, r.I1, r.P2])
        b = sorted([r.S, r.B2, r.I2, r.P1])
        self.assertEqual(r.solve(r.book, [r.S]), ([a, b], []))
        self.assertEqual(r.solve(r.book, [r.S, r.T]), ([], [(3, 5)]))
        self.assertEqual(r.solve(r.book, [r.S], [r.I1]), ([b], []))
        self.assertFalse(r.solve(r.book, [r.S], limit=3)[0])
        self.assertIn('[(3, 5)]', run(sys.executable, ROOT / 'hm4-bonus/resolver.py'))

    def test_decoder(self):
        lines = run(sys.executable, ROOT / 'hm4-bonus/decoder.py').splitlines()
        expected = ['10000'] * 4 + ['10010', '11010', '00110', '00001']
        self.assertEqual([line.split()[-1] for line in lines[:-1]], expected)
        self.assertEqual(lines[-1], f'{0x00832283:032b} 3 5 2 6 8 (1, 1, 0, 1, 0)')


if __name__ == '__main__':
    unittest.main(verbosity=2)
