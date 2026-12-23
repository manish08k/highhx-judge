"""Single-instance budget policy; no additional service required."""
import os

def enabled():
    return os.getenv('HIGHHX_FREE_MODE') == '1'

def limit(name, default, maximum):
    return max(1, min(maximum, int(os.getenv(name, str(default)))))

def validate(code, cases):
    if not isinstance(code, str) or len(code.encode()) > 65536:
        raise ValueError('Source exceeds 64 KiB')
    if not 1 <= len(cases) <= 1000:
        raise ValueError('Maximum 1000 test cases per submission')
    total = 0
    for case in cases:
        data = case['input']
        if not isinstance(data, str) or len(data.encode()) > 65536:
            raise ValueError('Each test input must be at most 64 KiB')
        total += len(data.encode())
    if total > 2 * 1024 * 1024:
        raise ValueError('Combined test input exceeds 2 MiB')
