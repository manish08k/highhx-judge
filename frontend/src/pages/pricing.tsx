import { Document, PageScript, ThemeScript } from '../components/Document.js';

export default function PricingPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/pricing.css" />
          <title>HIGHH Pro | Subscription options</title>
          <meta name="description" content="Explore HIGHH Pro monthly and yearly subscription options." />
          <meta name="robots" content="index,follow" />
          <link rel="canonical" href="https://highh.space/pricing.html" />
          <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
          <meta property="og:type" content="website" />
          <meta property="og:site_name" content="HIGHH" />
          <meta property="og:title" content="HIGHH Pro | Subscription options" />
          <meta property="og:description" content="Explore HIGHH Pro monthly and yearly subscription options." />
          <meta property="og:url" content="https://highh.space/pricing.html" />
      </>
    }>
      <ThemeScript />
      <header>
        <a href="/">
          <strong>HIGHH</strong>
        </a>
        <nav>
          <a href="/">Problems</a>
          <a href="/account.html">Account</a>
        </nav>
      </header>
      <main className="pricing">
        <h1>Upgrade to HIGHH Pro</h1>
        <p id="status" role="status">Loading plans…</p>
        <button id="refresh" type="button">Refresh subscription status</button>
        <div id="plans" className="plan-grid" />
        <p className="fine">Prices in Indian rupees. Each payment adds access once and does not renew automatically.</p>
      </main>
      <PageScript src="/pricing.js" />
    </Document>
  );
}
