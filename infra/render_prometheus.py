"""Generate scrape targets for every API replica, not the load balancer."""
import argparse
import json
from pathlib import Path
from render_nginx import render


def config(addresses, credential_file):
    render(addresses)
    return json.dumps({'global': {'scrape_interval':'15s'}, 'scrape_configs': [{'job_name':'highh','authorization':{'credentials_file':credential_file},'static_configs':[{'targets':list(dict.fromkeys(addresses))}]}]}, indent=2)

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('addresses', nargs='+')
    p.add_argument('--credential-file', required=True)
    p.add_argument('--output', required=True, type=Path)
    a=p.parse_args()
    a.output.write_text(config(a.addresses,a.credential_file))
