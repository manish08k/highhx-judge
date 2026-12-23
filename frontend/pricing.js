const $ = id => document.getElementById(id);
let token = '';
try { token = JSON.parse(localStorage.getItem('v5-session'))?.token || ''; } catch {}

async function api(path, body) {
  const response = await fetch('/api/billing/' + path, {
    method: body ? 'POST' : 'GET',
    headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + token},
    body: body && JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw Error(data.error || 'Request failed');
  return data;
}

function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text ?? '';
  if (className) node.className = className;
  return node;
}

const loadCheckout = () => new Promise((resolve, reject) => {
  if (window.Razorpay) return resolve();
  const script = element('script');
  script.src = 'https://checkout.razorpay.com/v1/checkout.js';
  script.onload = resolve;
  script.onerror = () => reject(Error('Could not load the payment window'));
  document.head.append(script);
});

async function buy(plan, button) {
  if (!token) return location.assign('/account.html?mode=login');
  button.disabled = true;
  try {
    await loadCheckout();
    const order = await api('order', {plan});
    new window.Razorpay({
      key: order.key, order_id: order.order_id, amount: order.amount, currency: 'INR', name: 'HIGHHXCODE Pro',
      handler: async result => {
        try { await api('verify', result); await render(); } catch (error) { $('status').textContent = error.message; }
      }
    }).open();
  } catch (error) {
    $('status').textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

function card(title, price, period, features, label, action, best) {
  const node = element('section', '', best ? 'plan best' : 'plan');
  const amount = element('div', price, 'price');
  amount.append(element('small', period));
  const list = element('ul');
  list.append(...features.map(text => element('li', text)));
  const button = element('button', label, best ? 'primary' : '');
  button.type = 'button';
  button.disabled = !action;
  if (action) button.onclick = () => action(button);
  node.append(element('h2', title), amount, list, button);
  return node;
}

async function render() {
  const data = await api('plans');
  const {monthly, yearly} = data.plans;
  const saving = Math.round(100 - yearly.amount * 100 / (monthly.amount * 12));
  const pro = ['Everything in Free', 'C, C++, Java, Go and Rust', 'TypeScript and Shell'];
  const label = !data.enabled ? 'Coming soon' : data.until ? 'Extend access' : data.signed_in ? 'Subscribe' : 'Sign in to subscribe';
  const action = plan => data.enabled ? button => buy(plan, button) : null;
  $('plans').replaceChildren(
    card('Free', '₹0', '', ['All practice problems', 'Contests and discussions', 'Python, JavaScript and SQL'], 'Included', null),
    card('Monthly', '₹' + monthly.amount, ' / month', pro, label, action('monthly')),
    card(`Yearly · save ${saving}%`, '₹' + yearly.amount, ' / year', pro, label, action('yearly'), true));
  $('status').textContent = data.until ? 'Pro is active until ' + new Date(data.until * 1000).toLocaleDateString()
    : data.enabled ? '' : 'Pro is not on sale yet.';
}

render().catch(error => { $('status').textContent = error.message; });
