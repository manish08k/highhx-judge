module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');

  try {
    const base = (process.env.RENDER_API_URL || '').trim();

    if (!base) {
      return res.status(503).json({
        error: 'Backend URL not configured'
      });
    }

    const origin = new URL(base);

    if (
      origin.protocol !== 'https:' ||
      !origin.hostname.endsWith('.onrender.com')
    ) {
      return res.status(500).json({
        error: 'Invalid backend URL'
      });
    }

    const incoming = new URL(
      req.url,
      'https://frontend.invalid'
    );

    const path = incoming.pathname === '/api/health'
      ? '/health'
      : incoming.pathname;

    const target = new URL(
      path + incoming.search,
      origin.origin
    );

    const headers = {};

    for (const key of [
      'authorization',
      'content-type',
      'x-admin-key'
    ]) {
      if (req.headers[key]) {
        headers[key] = req.headers[key];
      }
    }

    const method = req.method || 'GET';

    const body = ['GET', 'HEAD'].includes(method)
      ? undefined
      : typeof req.body === 'string'
        ? req.body
        : JSON.stringify(req.body ?? {});

    const response = await fetch(target, {
      method,
      headers,
      body,
      redirect: 'error',
      signal: AbortSignal.timeout(55000)
    });

    const text = await response.text();

    try {
      return res.status(response.status).json(
        JSON.parse(text)
      );
    } catch {
      return res.status(502).json({
        error: 'Backend returned an invalid JSON response',
        upstreamStatus: response.status
      });
    }

  } catch (error) {
    console.error('Proxy error:', error.name);

    return res.status(502).json({
      error: 'Backend unavailable. Please retry shortly.'
    });
  }
};
