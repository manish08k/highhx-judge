"""Password reset through Appwrite recovery emails."""
import os, re
from appwrite_cloud import AppwriteClient, CloudError, enabled

def handle(c, h, action, p):
    url = os.getenv('PASSWORD_RESET_URL', '')
    ready = enabled() and url.startswith('https://')
    if action == 'reset-config' and h.command == 'GET': return h.reply({'enabled': ready})
    if h.command != 'POST' or not ready: return h.reply({'error': 'Password reset is not available'}, 503)
    if action == 'recover':
        email = str(p.get('email', '')).strip()
        if '@' not in email or len(email) > 254: return h.reply({'error': 'Email required'}, 400)
        try: AppwriteClient().request('POST', '/account/recovery', {'email': email, 'url': url}, guest=True)
        except CloudError as error: print('Password recovery request failed:', error, flush=True)
        # Same answer for every address, so accounts cannot be discovered.
        return h.reply({'ok': True})
    user, secret, password = (str(p.get(k, '')) for k in ('userId', 'secret', 'password'))
    if not re.fullmatch(r'[a-z0-9_]{3,36}', user) or not secret or not 8 <= len(password) <= 256:
        return h.reply({'error': 'Invalid reset link or password'}, 400)
    try: AppwriteClient().request('PUT', '/account/recovery', {'userId': user, 'secret': secret, 'password': password}, guest=True)
    except CloudError: return h.reply({'error': 'Reset link is invalid or expired'}, 400)
    c.execute('delete from sessions where name=?', (user,))
    return h.reply({'ok': True})
