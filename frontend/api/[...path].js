module.exports = async function handler(req,res) {
  const base = process.env.RENDER_API_URL;
  if (!base) return res.status(503).json({error:'Backend not configured'});
  try {
    const origin = new URL(base);
    if (origin.protocol !== 'https:' || !origin.hostname.endsWith('.onrender.com')) throw Error('Invalid backend URL');
    const incoming = new URL(req.url, 'https://frontend.invalid');
    const target = new URL(origin.origin + incoming.pathname + incoming.search);
    const headers = {};
    for (const key of ['authorization','content-type','x-admin-key']) if(req.headers[key]) headers[key]=req.headers[key];
    const body = ['GET','HEAD'].includes(req.method) ? undefined : typeof req.body==='string' ? req.body : JSON.stringify(req.body ?? {});
    const response = await fetch(target,{method:req.method,headers,body,redirect:'error',signal:AbortSignal.timeout(20000)});
    res.setHeader('Cache-Control','no-store');
    res.setHeader('Content-Type','application/json');
    return res.status(response.status).send(await response.text());
  } catch { return res.status(502).json({error:'Backend unavailable'}); }
};
