import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function LldPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/lld.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"Low-Level Design | HIGHH"} description={"Practice object-oriented design with class diagrams, relationships, source files, and design challenges on HIGHH."} robots={"index,follow"} canonical={"https://highh.space/low-level-design/"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Low-Level Design | HIGHH\", \"url\": \"https://highh.space/low-level-design/\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <strong>HIGHH / LLD</strong>
        <nav>
          <a href="/">Problems</a>
          <a href="/account/">Account</a>
        </nav>
      </header>
      <div className="lld-layout">
        <section>
          <h1>Design challenges</h1>
          <p className="highh-brand-intro">Model classes, relationships and responsibilities before implementing your design. <a href="/guides/low-level-design/">Low-level design practice guide</a>.</p>
          <select id="challenge" />
          <p id="description" />
          <h2>Design reference</h2>
          <details>
            <summary>SOLID</summary>
            <p>Single responsibility: one reason to change. Open/closed: extend behavior without rewriting clients. Liskov substitution: preserve base contracts. Interface segregation: small focused interfaces. Dependency inversion: depend on abstractions.</p>
          </details>
          <details>
            <summary>Design patterns</summary>
            <p>Strategy: interchangeable algorithms. Factory: encapsulate construction. Observer: notify subscribers. State: encapsulate transitions. Adapter: translate interfaces. Repository: separate persistence from domain logic.</p>
          </details>
          <h2>Class diagram</h2>
          <button id="addClass">Add class</button>
          <button id="addEdge">Add relationship</button>
          <button id="removeClass">Remove selected class</button>
          <svg id="diagram" viewBox="0 0 600 400" aria-label="Editable class diagram" />
          <p>Drag classes; double-click to rename. Relationships use class names.</p>
        </section>
        <section>
          <div className="toolbar">
            <select id="files" />
            <button id="addFile">Add file</button>
            <button id="deleteFile">Delete file</button>
          </div>
          <div id="source" />
          <div className="toolbar">
            <button id="run">Run tests</button>
            <button id="submit">Submit</button>
            <button id="history">History</button>
            <button id="community">Community</button>
          </div>
          <pre id="result" aria-live="polite" />
          <div id="records" />
        </section>
      </div>
      <PageScript src="/lld.js" />
    </Document>
  );
}
