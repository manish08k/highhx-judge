import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function HldPage() {
  return (
    <Document bodyProps={{ className: "studio-page" }} head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/hld.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"System Design | HIGHH"} description={"Build architecture diagrams, connect services and estimate traffic, capacity and storage in the HIGHH system design studio."} robots={"index,follow"} canonical={"https://highh.space/system-design/"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"System Design | HIGHH\", \"url\": \"https://highh.space/system-design/\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <strong>HIGHH / System Design</strong>
        <nav>
          <a href="/">Practice</a>
        </nav>
      </header>
      <main className="hld">
        <div className="studio-heading">
          <h1>System design studio</h1>
          <p className="highh-brand-intro">Build architecture diagrams and explore capacity and failure assumptions. <a href="/guides/system-design/">System design practice guide</a>.</p>
          <label>
            {"Challenge "}
            <select id="challenge" />
          </label>
          <p id="brief" />
        </div>
        <div className="hld-layout">
          <div className="hld-tools hld-palette">
            <h2>Components</h2>
            <select id="type" />
            <button id="add">Add component</button>
            <h2>Connections</h2>
            <label>From</label>
            <select id="from" />
            <label>To</label>
            <select id="to" />
            <button id="connect">Connect</button>
            <button id="remove">Delete selected</button>
            <button id="unlink">Remove selected link</button>
          </div>
          <div className="hld-canvas">
            <h2>Architecture</h2>
            <svg id="diagram" viewBox="0 0 1000 500" aria-label="Architecture diagram" />
          </div>
          <div className="hld-inspector">
            <h2>Properties</h2>
            <section id="properties" hidden>
              <label>
                {"Capacity per replica (requests/s) "}
                <input id="capacity" type="number" min="1" />
              </label>
              <label>
                {"Replicas "}
                <input id="replicas" type="number" min="1" max="10000" />
              </label>
              <label>
                <input id="failed" type="checkbox" />
                {" Component outage"}
              </label>
            </section>
            <div className="hld-tools">
              <h2>{"Traffic & capacity"}</h2>
              <label>
                {"Requests/s "}
                <input id="rps" type="number" min="1" />
              </label>
              <label>
                {"Bytes/request "}
                <input id="bytes" type="number" min="1" />
              </label>
              <label>
                {"Retention days "}
                <input id="retention" type="number" min="1" />
              </label>
              <label>
                {"Storage copies "}
                <input id="copies" type="number" min="1" defaultValue="3" />
              </label>
              <button id="run">Simulate and evaluate</button>
              <button id="reset">Reset design</button>
            </div>
          </div>
        </div>
        <p id="status" role="status" />
        <section className="hld-results">
          <h2>Simulation results</h2>
          <pre id="report" />
        </section>
        <p>Model: steady-state request flow, equal routing, no retries or queue buffering. Storage assumes every request writes its full payload. Estimates are not production benchmarks.</p>
      </main>
      <PageScript src="/hld.js" />
    </Document>
  );
}
