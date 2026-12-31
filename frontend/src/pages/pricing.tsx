import { Document, SearchMetadata, PageScript, ThemeScript } from '../components/Document.js';

export default function PricingPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/pricing.css" />
          <SearchMetadata title={"HIGHH Pro | Subscription options"} description={"Explore HIGHH Pro monthly and yearly subscription options."} robots="index,follow" canonical="https://highh.space/pricing/" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
      </>
    }>
      <ThemeScript />
      <header>
        <a href="/">
          <strong>HIGHH</strong>
        </a>
        <nav>
          <a href="/">Problems</a>
          <a href="/account/">Account</a>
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
