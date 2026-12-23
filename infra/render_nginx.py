"""Generate a private API upstream configuration from explicit host:port addresses."""
import argparse
import re
from pathlib import Path


def render(addresses):
    if not addresses or any(not re.fullmatch(r'[A-Za-z0-9.-]+:[0-9]{1,5}', a) or not 1 <= int(a.rsplit(':',1)[1]) <= 65535 for a in addresses):
        raise ValueError('Provide host:port addresses')
    upstream = '\n'.join(f'    server {a} max_fails=2 fail_timeout=10s;' for a in dict.fromkeys(addresses))
    return '''events { worker_connections 8192; }
http {
  upstream highh_api {
    least_conn;
''' + upstream + '''
    keepalive 32;
  }
  server {
    listen 8080;
    client_max_body_size 1m;
    location = /metrics { return 404; }
    location / {
      proxy_pass http://highh_api;
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_set_header Host $host;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_connect_timeout 3s;
      proxy_read_timeout 60s;
      proxy_next_upstream error timeout;
      proxy_next_upstream_tries 2;
    }
  }
}
'''

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('addresses', nargs='+')
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    a.output.write_text(render(a.addresses))
