"""Startup check for the judge service: every language runs and the sandbox holds."""
import sys

import docker_runner
import sql_runner

HELLO = {
    'c': '#include <stdio.h>\nint main(){puts("ok");}',
    'cpp': '#include <iostream>\nint main(){std::cout<<"ok";}',
    'java': 'public class Main{public static void main(String[] a){System.out.println("ok");}}',
    'go': 'package main\nimport "fmt"\nfunc main(){fmt.Println("ok")}',
    'rust': 'fn main(){println!("ok");}',
    'javascript': 'console.log("ok")',
    'typescript': 'const s: string = "ok"; console.log(s)',
    'python': '''import os, socket
assert os.getuid() != 0
try:
    socket.socket()
except PermissionError:
    print("ok")''',
}


def check(languages=HELLO):
    failed = []
    for language in languages:
        status, output = docker_runner.execute_batch(language, [(HELLO[language], '')])[0][:2]
        if status != 'finished' or output.strip() != 'ok':
            failed.append(f'{language}: {status} {output[:500]}')
    if sql_runner.execute('select 1', '')[:2] != ('finished', '[[1]]'):
        failed.append('sql')
    return failed


def working_languages():
    """What this machine can really run; small instances may not manage every compiler."""
    failed = check()
    for problem in failed:
        print('Self-test failed:', problem, file=sys.stderr, flush=True)
    broken = {problem.split(':')[0] for problem in failed}
    return [name for name in [*HELLO, 'sql'] if name not in broken]


if __name__ == '__main__':
    problems = check()
    for problem in problems:
        print('Self-test failed:', problem, file=sys.stderr)
    if not problems:
        print('Self-test passed', flush=True)
    sys.exit(1 if problems else 0)
