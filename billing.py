"""Pro subscription: Razorpay one-time orders that add 30 or 365 days of access."""
import base64, hashlib, hmac, json, os, time, urllib.request, urllib.error
import platform_api

FREE_LANGUAGES = ('python', 'javascript', 'sql')

def plans():
    return {'monthly': {'name': 'Monthly', 'amount': int(os.getenv('PRICE_MONTHLY', '199')), 'days': 30},
            'yearly': {'name': 'Yearly', 'amount': int(os.getenv('PRICE_YEARLY', '1499')), 'days': 365}}

def enabled():
    # Never take money unless the Pro languages can actually run.
    return all(os.getenv(k) for k in ('RAZORPAY_KEY_ID', 'RAZORPAY_KEY_SECRET', 'RAZORPAY_WEBHOOK_SECRET', 'JUDGE0_URL'))

def init(c):
    c.execute('create table if not exists billing_orders(id text primary key, name text, plan text, amount integer, days integer, paid integer default 0, created integer)')
    c.execute('create table if not exists subscriptions(name text primary key, until integer)')

def active_until(c, name):
    row = c.execute('select until from subscriptions where name=?', (name,)).fetchone()
    return row[0] if row and row[0] > time.time() else 0

def locked(c, name, language):
    return enabled() and language not in FREE_LANGUAGES and not active_until(c, name)

def create_order(amount):
    auth = base64.b64encode(f"{os.environ['RAZORPAY_KEY_ID']}:{os.environ['RAZORPAY_KEY_SECRET']}".encode()).decode()
    request = urllib.request.Request('https://api.razorpay.com/v1/orders', method='POST',
        data=json.dumps({'amount': amount * 100, 'currency': 'INR'}).encode(),
        headers={'Authorization': 'Basic ' + auth, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)['id']

def fetch_order(order):
    auth = base64.b64encode(f"{os.environ['RAZORPAY_KEY_ID']}:{os.environ['RAZORPAY_KEY_SECRET']}".encode()).decode()
    from urllib.parse import quote
    req = urllib.request.Request('https://api.razorpay.com/v1/orders/' + quote(order, safe=''), headers={'Authorization': 'Basic ' + auth})
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)

def paid_order(c, order, entity):
    row = c.execute('select amount from billing_orders where id=?', (order,)).fetchone()
    return bool(row and entity.get('id') == order and entity.get('status') == 'paid' and entity.get('currency') == 'INR' and entity.get('amount_paid') == row[0]*100 and entity.get('amount') == row[0]*100)

def signed(secret, message, signature):
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return bool(secret) and hmac.compare_digest(expected.encode(), str(signature).encode())

def activate(c, order):
    """Idempotent: the browser callback and the webhook may both report a payment."""
    row = c.execute('select name, days from billing_orders where id=?', (order,)).fetchone()
    if not row: return False
    if c.execute('update billing_orders set paid=1 where id=? and paid=0', (order,)).rowcount:
        name, days = row
        until = max(active_until(c, name), int(time.time())) + days * 86400
        c.execute('insert or replace into subscriptions values(?,?)', (name, until))
    return True

def handle(c, h, path, p, persist):
    action = path[0] if path else ''
    if action == 'webhook' and h.command == 'POST':
        if not signed(os.getenv('RAZORPAY_WEBHOOK_SECRET', ''), h.raw_body, h.headers.get('X-Razorpay-Signature', '')):
            return h.reply({'error': 'Invalid signature'}, 400)
        if p.get('event') == 'order.paid':
            entity = p['payload']['order']['entity']
            if not paid_order(c, entity['id'], entity):
                return h.reply({'error': 'Order not recorded or payment mismatch'}, 409)
            activate(c, entity['id'])
            c.commit(); persist()
        return h.reply({'ok': True})
    name = platform_api.user(c, h)
    if action == 'plans' and h.command == 'GET':
        return h.reply({'enabled': enabled(), 'plans': plans(), 'free_languages': FREE_LANGUAGES,
                        'signed_in': bool(name), 'until': active_until(c, name) if name else 0})
    if not name: return h.reply({'error': 'Sign in first'}, 401)
    if h.command != 'POST' or not enabled(): return h.reply({'error': 'Payments are not available yet'}, 503)
    if action == 'order':
        plan = plans().get(p.get('plan'))
        if not plan: return h.reply({'error': 'Unknown plan'}, 400)
        try: order = create_order(plan['amount'])
        except (urllib.error.URLError, OSError, KeyError, ValueError):
            return h.reply({'error': 'Payment service unavailable, please retry'}, 502)
        c.execute('insert into billing_orders(id,name,plan,amount,days,created) values(?,?,?,?,?,?)', (order, name, p['plan'], plan['amount'], plan['days'], int(time.time())))
        c.commit(); persist()
        return h.reply({'order_id': order, 'key': os.environ['RAZORPAY_KEY_ID'], 'amount': plan['amount'] * 100})
    if action == 'verify':
        order, payment = str(p.get('razorpay_order_id', '')), str(p.get('razorpay_payment_id', ''))
        owned = c.execute('select 1 from billing_orders where id=? and name=?', (order, name)).fetchone()
        if not owned or not signed(os.environ['RAZORPAY_KEY_SECRET'], f'{order}|{payment}'.encode(), p.get('razorpay_signature', '')):
            return h.reply({'error': 'Payment could not be verified'}, 400)
        try: entity = fetch_order(order)
        except (urllib.error.URLError, OSError, ValueError):
            return h.reply({'error': 'Payment verification temporarily unavailable. Refresh status later.'}, 502)
        if not paid_order(c, order, entity):
            return h.reply({'error': 'Payment is not captured yet. Refresh status later.'}, 409)
        activate(c, order)
        c.commit(); persist()
        return h.reply({'until': active_until(c, name)})
    return h.reply({'error': 'Unknown endpoint'}, 404)
