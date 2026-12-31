import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function Contests23Page() {
  return (
    <Document bodyProps={{ className: "light" }} head={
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
          <SearchMetadata title={"Contests23 | HIGHH"} description={"HIGHH account or interactive workspace."} robots={"noindex,follow"} canonical={"https://highh.space/contests23.html"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Contests23 | HIGHH\", \"url\": \"https://highh.space/contests23.html\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <strong>HIGHH</strong>
        <nav>
          <a className="portal-link" href="/">Problems</a>
          <a className="portal-link" href="/contests23.html" aria-current="page">Contests</a>
        </nav>
      </header>
      <main className="contest-page">
        <div className="contest-heading">
          <div>
            <h1>Contest registration</h1>
            <p>Register, view standings and manage contest questions.</p>
          </div>
          <button id="refresh">Refresh</button>
        </div>
        <div id="list" aria-live="polite" />
        <div className="contest-grid">
          <section className="dash-card">
            <h2>Clarifications</h2>
            <label>
              Contest
              <select id="contest">
                <option value="">Select a contest</option>
              </select>
            </label>
            <label>
              Question
              <textarea id="question" placeholder="Ask a question" />
            </label>
            <div className="toolbar">
              <button id="ask" className="primary">Ask</button>
              <button id="read">Read replies</button>
            </div>
          </section>
          <section className="dash-card">
            <h2>Integrity appeals</h2>
            <label>
              Appeal
              <textarea id="appealBody" placeholder="Explain your appeal" />
            </label>
            <div className="toolbar">
              <button id="appealSend" className="primary">Submit appeal</button>
              <button id="appealRead">View my appeals</button>
            </div>
          </section>
        </div>
        <pre id="out" aria-live="polite" hidden />
      </main>
      <PageScript src="/contests23.js" />
    </Document>
  );
}
