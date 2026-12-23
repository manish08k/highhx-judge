import json, math, re

def json_equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_equal(x,y) for x,y in zip(a,b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(json_equal(a[k],b[k]) for k in a)
    return a == b

def compare(actual, expected, checker):
    if checker == 'unordered':
        try:return sorted(map(lambda x:json.dumps(x,sort_keys=True),json.loads(actual))) == sorted(map(lambda x:json.dumps(x,sort_keys=True),json.loads(expected)))
        except (ValueError,TypeError):return False
    if checker == 'float':
        try:
            a,b=actual.split(),expected.split();return len(a)==len(b) and all(math.isclose(float(x),float(y),rel_tol=1e-6,abs_tol=1e-6) for x,y in zip(a,b))
        except ValueError:return False
    if checker == 'json':
        try:return json_equal(json.loads(actual),json.loads(expected))
        except ValueError:return False
    return actual.strip()==expected.strip()

def wrap(lang,code,case):
    if case.get('mode')!='function':return code
    f=case.get('function','')
    if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',f):raise ValueError('Invalid function name')
    if lang=='python':return code+'\nimport json,sys\nprint(json.dumps(Solution().'+f+'(*json.load(sys.stdin))))\n'
    if lang in ('javascript','typescript'):return code+'\nconsole.log(JSON.stringify(new Solution().'+f+'(...JSON.parse(require("fs").readFileSync(0,"utf8")))));\n'
    if lang in ('c','cpp','java','rust','go'):return code
    raise ValueError('Unsupported function language')
