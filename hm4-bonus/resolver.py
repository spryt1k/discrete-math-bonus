"""Python 3.9+. Run python3 resolver.py for the examples and tests.
solve(book, required, ban, limit) uses lists of strings for each clause.
A rule is a list of clauses, each a disjunction. A '-' negates a literal.
The catalogue is determined by the literals, requests and prohibitions.
"""
from itertools import combinations, product
from collections import defaultdict

def solve(book, required, ban=(), limit=None):
    names = set(required) | set(ban)
    names.update(x.lstrip('-') for rule in book for c in rule for x in c)
    versions = defaultdict(list)
    for x in sorted(names):
        name, version = x.split('@')
        versions[name].append(x)
    states = []
    for options in product(*([None] + vs for vs in versions.values())):
        installed = set(options) - {None}
        if not set(required) <= installed or installed.intersection(ban):
            continue
        if limit is not None and len(installed) > limit:
            continue
        def true(x):
            return x[1:] not in installed if x.startswith('-') else x in installed
        ok = {i for i, rule in enumerate(book, 1)
              if all(any(true(x) for x in clause) for clause in rule)}
        states.append((sorted(installed), ok))
    solutions = [s for s, ok in states if len(ok) == len(book)]
    if solutions:
        k = min(map(len, solutions))
        return sorted(s for s in solutions if len(s) == k), []
    conflicts = []
    for size in range(len(book)+1):
        for subset in combinations(range(1, len(book)+1), size):
            t = set(subset)
            if any(set(c) <= t for c in conflicts):
                continue
            if not any(t <= ok for s, ok in states):
                conflicts.append(subset)
    return [], conflicts

S, T = 'smelter@1.0', 'station@1.0'
B1, B2 = 'belt@1.0', 'belt@2.0'
I1, I2 = 'inserter@1.0', 'inserter@2.0'
P1, P2 = 'power@1.0', 'power@2.0'
book = [
    [['-'+S, B1, B2], ['-'+S, I1, I2]],
    [['-'+B1, I1], ['-'+B1, P2]],
    [['-'+B2, I2], ['-'+B2, P1]],
    [['-'+I2, '-'+P2]],
    [['-'+T, B2], ['-'+T, P2]]
]
if __name__ == '__main__':
    first, second = sorted([S,B1,I1,P2]), sorted([S,B2,I2,P1])
    a = solve(book, [S])
    b = solve(book, [S,T])
    c = solve(book, [S], [I1])
    print(a,b,c,sep='\n')
    assert a == ([first,second],[])
    assert b == ([],[(3,5)])
    assert c == ([second],[])
    assert not solve(book, [S], limit=3)[0]
    assert solve(book, [S], limit=4)==a
    assert solve(book,[I1,I2]) == ([],[()])
    alt = book.copy()
    alt[1] = [['-'+B1,I1,I2], ['-'+B1,P2]]
    alt[2] = [['-'+B2,I2], ['-'+B2,P1,P2]]
    assert solve(alt, [S,T]) == ([],[(3,4,5)])
    assert solve(alt, [S])==a and solve(alt,[S],[I1])==c
