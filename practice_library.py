"""Original parameterized drills; deterministic seed and reference oracles."""
import json, random

# Each family has a distinct operation; variants change a stated parameter.
FAMILIES = [
 ('Count multiples','Arrays', 'Count elements divisible by {k}.', lambda a,k:sum(x%k==0 for x in a), 'sum(x % K == 0 for x in nums)'),
 ('Threshold count','Arrays','Count elements strictly greater than {k}.',lambda a,k:sum(x>k for x in a),'sum(x > K for x in nums)'),
 ('Remainder sum','Math','Return the sum of nonnegative remainders modulo {k}.',lambda a,k:sum(x%k for x in a),'sum(x % K for x in nums)'),
 ('Window maximum','Sliding Window','Return the largest sum of any contiguous window of exactly {k} elements.',lambda a,k:max(sum(a[i:i+k]) for i in range(len(a)-k+1)),'max(sum(nums[i:i+K]) for i in range(len(nums)-K+1))'),
 ('Pair target','Hash map','Count index pairs i < j whose values sum to {k}.',lambda a,k:sum(x+y==k for i,x in enumerate(a) for y in a[i+1:]),'sum(x+y == K for i,x in enumerate(nums) for y in nums[i+1:])'),
 ('Distinct residues','Hash map','Count distinct nonnegative residues modulo {k}.',lambda a,k:len({x%k for x in a}),'len({x % K for x in nums})'),
 ('Bounded runs','Arrays','Return the longest contiguous run of elements strictly below {k}, or zero.',lambda a,k:max(map(len, ''.join('1' if x<k else '0' for x in a).split('0'))),'max(map(len, "".join("1" if x<K else "0" for x in nums).split("0")))'),
 ('Sorted rank','Sorting','Return the {k}-th smallest element, counting duplicates.',lambda a,k:sorted(a)[k-1],'sorted(nums)[K-1]'),
 ('Distance total','Math','Return the sum of absolute distances from {k}.',lambda a,k:sum(abs(x-k) for x in a),'sum(abs(x-K) for x in nums)'),
 ('Prefix crossings','Prefix Sum','Count nonempty prefixes whose sum is at least {k}.',lambda a,k:sum(sum(a[:i])>=k for i in range(1,len(a)+1)),'sum(sum(nums[:i]) >= K for i in range(1,len(nums)+1))'),
]

def generate():
    for family,(title,topic,statement,oracle,expression) in enumerate(FAMILIES):
        for k in range(1,101):
            rng=random.Random(family*1000+k)
            arrays=[[0]*k, list(range(-k,k+1)), [-1]*k, [k]*k]+[[rng.randint(-150,150) for _ in range(rng.randint(k,k+30))] for _ in range(8)]
            cases=[dict(input=json.dumps([a]),output=json.dumps(oracle(a,k)),hidden=i>=2) for i,a in enumerate(arrays)]
            reference='class Solution:\n    def solve(self, nums):\n        return '+expression.replace('K',str(k))
            yield dict(id=f'hhx-drill-{family+1:02}-{k:03}',title=f'{title} · {k}',difficulty='Medium' if family in (3,4,9) else 'Easy',topics=[topic],category='Algorithms',description=statement.format(k=k)+'\n\nInput: an integer array nums. Length is between '+str(k)+' and 200; values are between -150 and 150. Return an integer.\n\n'+ '\n'.join('Input: '+c['input']+'\nOutput: '+c['output'] for c in cases[:2]),editorial='One reference approach in Python:\n'+reference,reference=reference,mode='function',function='solve',checker='json',published=True,languages=['python','javascript'],starter={'python':'class Solution:\n    def solve(self, nums):\n        pass','javascript':'class Solution {\n  solve(nums) {\n  }\n}'},cases=cases)

def seed(c):
    if c.execute("select 1 from settings where key='practice-drills-v1'").fetchone(): return
    c.executemany('insert or ignore into problems values (?,?)',((p['id'],json.dumps(p)) for p in generate()))
    c.execute("insert into settings values ('practice-drills-v1')")
