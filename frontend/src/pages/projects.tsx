import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function ProjectsPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/projects.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"Engineering Challenges | HIGHH"} description={"Practice software engineering with project files, milestones, an execution console and isolated application previews on HIGHH."} robots={"index,follow"} canonical={"https://highh.space/engineering/"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Engineering Challenges | HIGHH\", \"url\": \"https://highh.space/engineering/\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <strong>HIGHH / Engineering</strong>
        <nav>
          <a href="/">Practice</a>
          <a href="/low-level-design/">LLD</a>
          <a href="/account/">Account</a>
        </nav>
      </header>
      <div className="engineering">
        <aside>
          <h2>Projects</h2>
          <p className="highh-brand-intro">Work through project milestones and test your implementation. <a href="/guides/engineering/">Engineering practice guide</a>.</p>
          <select id="project" />
          <p id="description" />
          <h3>Milestones</h3>
          <div id="milestones" />
          <h3>Files</h3>
          <div id="files" />
          <button id="add">New file</button>
          <button id="remove">Delete file</button>
        </aside>
        <section>
          <div className="toolbar">
            <strong id="filename" />
            <button id="save">Save progress</button>
            <button id="test">Run tests</button>
            <button id="preview">Preview</button>
          </div>
          <div id="source" />
          <h3>Execution console</h3>
          <textarea id="stdin" placeholder="Standard input" />
          <button id="run">Run current file</button>
          <pre id="output" aria-live="polite" />
        </section>
        <section>
          <h3>Application preview</h3>
          <iframe id="frame" sandbox="allow-scripts" title="Isolated frontend preview" />
          <p>Preview has no network access or live backend connection.</p>
        </section>
      </div>
      <PageScript src="/projects.js" />
    </Document>
  );
}
