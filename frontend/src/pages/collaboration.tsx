import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function CollaborationPage() {
  return (
    <Document bodyProps={{ className: "collab-page" }} head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/editor-dist/monaco-bundle.css" />
          <link rel="stylesheet" href="/collaboration.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"Collaborative Coding | HIGHH"} description={"Explore collaborative coding workspaces."} robots={"index,follow"} canonical={"https://highh.space/collaboration.html"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Collaborative Coding | HIGHH\", \"url\": \"https://highh.space/collaboration.html\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <strong>HIGHH / Collaboration</strong>
        <nav>
          <a href="/">Practice</a>
          <a href="/account.html">Account</a>
        </nav>
      </header>
      <main className="collab-main">
        <h1>Collaborative coding</h1>
        <p id="status" aria-live="polite" />
        <div className="collab-lobby">
          <section>
            <h2>Create a room</h2>
            <label htmlFor="mode">Session mode</label>
            <select id="mode">
              <option value="pair">Pair programming</option>
              <option value="interview">Interview</option>
            </select>
            <button id="create">Create private room</button>
          </section>
          <section>
            <h2>Join a room</h2>
            <label htmlFor="token">Invitation token</label>
            <input id="token" placeholder="Invitation token" />
            <button id="join">Join</button>
          </section>
          <section>
            <h2>Your sessions</h2>
            <label htmlFor="rooms">Saved room</label>
            <select id="rooms" />
            <button id="open">Open session</button>
          </section>
        </div>
        <section id="workspaceCollab" hidden>
          <div className="collab-sidebar">
            <h2>Participants</h2>
            <div id="members" />
            <select id="role">
              <option>navigator</option>
              <option>candidate</option>
              <option>spectator</option>
            </select>
            <button id="invite">Generate invitation</button>
            <input id="invitation" readOnly />
            <select id="driver" />
            <button id="assign">Transfer driver</button>
          </div>
          <div className="collab-code">
            <div className="collab-toolbar">
              <h2>Shared editor</h2>
              <select id="language">
                <option>python</option>
                <option>javascript</option>
                <option>cpp</option>
                <option>c</option>
                <option>java</option>
                <option>go</option>
                <option>rust</option>
              </select>
            </div>
            <div id="editorCollab" />
            <h2>Shared execution console</h2>
            <div className="collab-tests">
              <textarea id="stdin" placeholder="Standard input" />
              <textarea id="expected" placeholder="Expected output (optional)" />
            </div>
            <button id="run">Run test</button>
            <pre id="output" />
          </div>
          <div className="collab-history">
            <h2>Code snapshots</h2>
            <select id="snapshots" />
            <button id="restore">Restore snapshot</button>
            <h2>Session history</h2>
            <pre id="history" />
          </div>
        </section>
      </main>
      <PageScript src="/collaboration.js" />
    </Document>
  );
}
