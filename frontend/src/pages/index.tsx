import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function IndexPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/community-profile.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"HIGHH — Coding Practice, DSA & System Design"} description={"Practice data structures and algorithms, programming problems, coding contests, high-level and low-level design, and engineering challenges on HIGHH."} robots={"index,follow"} canonical={"https://highh.space/"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@graph\": [{\"@type\": \"Organization\", \"@id\": \"https://highh.space/#organization\", \"name\": \"HIGHH\", \"url\": \"https://highh.space/\", \"logo\": \"https://highh.space/favicon.svg\"}, {\"@type\": \"WebSite\", \"@id\": \"https://highh.space/#website\", \"name\": \"HIGHH\", \"url\": \"https://highh.space/\", \"publisher\": {\"@id\": \"https://highh.space/#organization\"}, \"inLanguage\": \"en\"}, {\"@type\": \"SoftwareApplication\", \"@id\": \"https://highh.space/#application\", \"name\": \"HIGHH\", \"url\": \"https://highh.space/\", \"description\": \"Practice data structures and algorithms, programming problems, coding contests, high-level and low-level design, and engineering challenges on HIGHH.\", \"applicationCategory\": \"EducationalApplication\", \"operatingSystem\": \"Web browser\", \"publisher\": {\"@id\": \"https://highh.space/#organization\"}}]}"} />
      </>
    }>
      <ThemeScript />
      <WorkspaceHeader />
      <ProblemCatalog />
      <ProblemWorkspace />
      <ProblemAdmin />
      <PageScript src="/main.js" />
      <PageScript src="/mobile-nav.js" />
      <PublicResources />
      <PageScript src="/xp-nav.js" />
    </Document>
  );
}

function WorkspaceHeader() {
  return (
    <header>
      <strong>HIGHH</strong>
      <nav>
        <a href="/system-design/">System Design</a>
        <a href="/collaboration.html">Collaborate</a>
        <a href="/battles.html">Battles</a>
        <button id="engagementNav">Progress</button>
        <button id="home">Problems</button>
        <a href="/low-level-design/">LLD</a>
        <a href="/projects.html">Engineering</a>
        <button id="learnNav">Learn</button>
        <button id="contestNav">Contests</button>
        <button id="rankNav">Rankings</button>
        <button id="discussNav">Community</button>
        <button id="manage" hidden>Manage questions</button>
        <a href="/advanced.html">Insights</a>
        <a href="/pricing.html" className="subscription-link">Upgrade to Pro</a>
        <button id="theme">Theme</button>
        <a id="accountFallback" href="/account.html">Account</a>
      </nav>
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
        <button id="random">Surprise me</button>
        <button id="review">Needs practice</button>
        <h4>YOUR SPACE</h4>
        <button id="progress">Progress report</button>
      </aside>
      <section className="catalog">
        <h1>Practice problems</h1>
        <p>
          {"HIGHH is a coding practice and developer community for algorithms, system design and software engineering. "}
          <a href="/problems/">Browse all coding problems</a>
        </p>
        <div id="stats" className="stats">
          <div role="status">Loading problems…</div>
        </div>
        <div id="insights" />
        <div className="toolbar">
          <select id="categoryFilter">
            <option value="">All categories</option>
            <option>Algorithms</option>
            <option>SQL</option>
            <option>Shell</option>
            <option>Pandas</option>
            <option>Concurrency</option>
            <option>Mathematics</option>
            <option>Language practice</option>
          </select>
          <input id="search" placeholder="Search problems" />
          <select id="topic">
            <option value="">All topics</option>
          </select>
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
          <button id="solutionsTab">Solutions</button>
          <button id="discussionTab">Discussion</button>
          <button id="subTab">Submissions</button>
        </div>
        <div className="toolbar">
          <button id="prevProblem">← Previous</button>
          <button id="nextProblem">Next →</button>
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
          <button id="focusMode">Focus</button>
          <button id="notesToggle">Notes</button>
          <span className="spacer" />
          <button id="run">▶ Run</button>
          <button id="submit" className="primary">Submit</button>
        </div>
        <div id="editor" />
        <div id="notesPanel" hidden>
          <label>
            Private notes
            <textarea id="notesText" placeholder="Record your approach, mistakes and complexity" />
          </label>
        </div>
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
          <div id="verdict" />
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
        <h1>Problem management</h1>
        <div className="toolbar">
          <input id="key" type="password" placeholder="Admin key" />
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

function PublicResources() {
  return (
    <footer aria-label="Public resources">
      <a href="/discover/">About HIGHH</a>
      {" · "}
      <a href="/problems/">Problem catalog</a>
      {" · "}
      <a href="/topics/">Topics</a>
      {" · "}
      <a href="/difficulty/">Difficulty</a>
      {" · "}
      <a href="/guides/">Guides</a>
      {" · "}
      <a href="/community/">Developer community</a>
    </footer>
  );
}
