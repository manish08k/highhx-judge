import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function DeveloperPage() {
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
          <SearchMetadata title={"Developer | HIGHH"} description={"HIGHH account or interactive workspace."} robots={"noindex,follow"} canonical={"https://highh.space/developer.html"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Developer | HIGHH\", \"url\": \"https://highh.space/developer.html\"}"} />
      </>
    }>
      <ThemeScript />
      <WorkspaceHeader />
      <ProblemCatalog />
      <ProblemWorkspace />
      <ProblemAdmin />
      <PageScript src="/main.js" />
    </Document>
  );
}

function WorkspaceHeader() {
  return (
    <header>
      <strong>HIGHH DEVELOPER STUDIO</strong>
      <nav>
        <a className="portal-link" href="/">Open practice ↗</a>
        <button id="home" hidden>Problems</button>
        <a className="portal-link" href="/developer.html" target="_blank">Developer portal ↗</a>
        <button id="manage" hidden>Manage questions</button>
        <button id="theme">Theme</button>
      </nav>
      <a href="/advanced.html?studio=1">Advanced tools</a>
      <a href="/integrity.html">Integrity review</a>
      <button id="lessonAdmin">Manage lessons</button>
    </header>
  );
}

function ProblemCatalog() {
  return (
    <main id="dashboard">
      <aside>
        <h4>WORKSPACE</h4>
        <button id="all">Problemset</button>
        <button id="saved">Bookmarks</button>
        <button id="history">Submissions</button>
      </aside>
      <section className="catalog">
        <h1>Practice problems</h1>
        <div id="stats" className="stats" />
        <div className="toolbar">
          <input id="search" placeholder="Search problems" />
          <select id="filter">
            <option value="">All difficulties</option>
            <option>Easy</option>
            <option>Medium</option>
            <option>Hard</option>
          </select>
        </div>
        <table>
          <thead>
            <tr>
              <th>Problem</th>
              <th>Difficulty</th>
              <th>Topics</th>
              <th>Save</th>
            </tr>
          </thead>
          <tbody id="rows" />
        </table>
        <div id="historyList" />
      </section>
    </main>
  );
}

function ProblemWorkspace() {
  return (
    <main id="workspace" hidden>
      <section className="description">
        <div className="toolbar">
          <button id="descTab">Description</button>
          <button id="editorialTab">Editorial</button>
          <button id="subTab">Submissions</button>
        </div>
        <h1 id="problemTitle" />
        <div id="problemText" />
      </section>
      <section className="coding">
        <div className="toolbar">
          <select id="lang">
            <option>python</option>
            <option>cpp</option>
            <option>javascript</option>
            <option>c</option>
            <option>java</option>
            <option>rust</option>
            <option>go</option>
            <option>typescript</option>
            <option>sql</option>
            <option>shell</option>
          </select>
          <button id="reset">Reset</button>
          <span className="spacer" />
          <button id="run">▶ Run</button>
          <button id="submit" className="primary">Submit</button>
        </div>
        <div id="editor" />
        <div className="tests">
          <div className="toolbar">
            <strong>Test cases</strong>
            <button id="custom">+ Custom</button>
          </div>
          <div id="caseTabs" />
          <label>
            Input
            <textarea id="stdin" />
          </label>
          <pre id="expected" />
          <pre id="result" aria-live="polite" />
        </div>
      </section>
    </main>
  );
}

function ProblemAdmin() {
  return (
    <main id="admin" hidden>
      <section className="catalog">
        <h1>Question studio</h1>
        <div className="toolbar">
          <input id="key" type="password" placeholder="Local admin key" defaultValue="HIGHHXCODE-local" />
          <button id="load">Load</button>
          <button id="new">New problem</button>
          <button id="seed">Load example</button>
          <button id="import">Import JSON</button>
          <input type="file" id="file" hidden accept=".json" />
        </div>
        <div id="adminList" />
        <form id="form">
          <label>
            Title
            <input id="title" required />
          </label>
          <label>
            Difficulty
            <select id="difficulty">
              <option>Easy</option>
              <option>Medium</option>
              <option>Hard</option>
            </select>
          </label>
          <label>
            Category
            <select id="categoryEdit">
              <option>Algorithms</option>
              <option>SQL</option>
              <option>Shell</option>
              <option>Pandas</option>
              <option>Concurrency</option>
              <option>Mathematics</option>
              <option>Language practice</option>
            </select>
          </label>
          <label>
            Allowed languages (comma separated, blank for default)
            <input id="allowedLanguages" />
          </label>
          <label>
            Topics (comma separated)
            <input id="topics" />
          </label>
          <label>
            Description
            <textarea id="description" required />
          </label>
          <label>
            Editorial
            <textarea id="editorial" />
          </label>
          <div className="toolbar">
            <label>
              Mode
              <select id="mode">
                <option value="stdin">Standard input/output</option>
                <option value="function">Function (Python / JS)</option>
              </select>
            </label>
            <label>
              Function name
              <input id="function" />
            </label>
            <label>
              Checker
              <select id="checker">
                <option>exact</option>
                <option>json</option>
                <option>unordered</option>
                <option>float</option>
              </select>
            </label>
          </div>
          <label>
            Starter code by language (JSON)
            <textarea id="starter" defaultValue={"{}"} />
          </label>
          <h2>Test cases</h2>
          <div id="caseEditor" />
          <button type="button" id="addCase">+ Add test case</button>
          <label>
            <input type="checkbox" id="published" defaultChecked />
            {" Published"}
          </label>
          <div className="toolbar">
            <button className="primary">Save problem</button>
            <button type="button" id="export">Export JSON</button>
            <button type="button" id="delete">Delete</button>
          </div>
        </form>
        <pre id="message" />
      </section>
    </main>
  );
}
