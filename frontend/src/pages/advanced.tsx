import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function AdvancedPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"Advanced | HIGHH"} description={"HIGHH account or interactive workspace."} robots={"noindex,follow"} canonical={"https://highh.space/advanced.html"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Advanced | HIGHH\", \"url\": \"https://highh.space/advanced.html\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <strong>HIGHH / Insights</strong>
        <a href="/">Practice</a>
      </header>
      <main style={{ display: "block", padding: "24px" }}>
        <h1>{"Practice & competition"}</h1>
        <div id="tools" className="toolbar" />
        <div id="fields" />
        <pre id="output" style={{ whiteSpace: "pre-wrap" }} />
      </main>
      <PageScript src="/advanced.js" />
    </Document>
  );
}
