import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function BattlesPage() {
  return (
    <Document bodyProps={{ className: "battle-page" }} head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/battles.css" />
          <link rel="stylesheet" href="/design-system.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"Coding Battles | HIGHH"} description={"Practice competitive programming with ranked or casual 1v1 coding battles and private rooms on HIGHH."} robots={"index,follow"} canonical={"https://highh.space/battles/"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Coding Battles | HIGHH\", \"url\": \"https://highh.space/battles/\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <strong>HIGHH / Battle Arena</strong>
        <nav>
          <a href="/">Practice</a>
          <a href="/account/">Account</a>
        </nav>
      </header>
      <main className="battle-main">
        <h1>1v1 Coding Battles</h1>
          <p className="highh-brand-intro">Choose ranked or casual matchmaking or create a private battle. <a href="/guides/coding-battles/">Coding battle practice guide</a>.</p>
        <p id="status" aria-live="polite" />
        <div className="battle-lobby">
          <section>
            <h2>Matchmaking</h2>
            <button id="ranked">Ranked matchmaking</button>
            <button id="casual">Unranked matchmaking</button>
          </section>
          <section>
            <h2>Private battle</h2>
            <button id="private">Create private room</button>
            <input id="invite" placeholder="Invitation code" />
            <button id="join">Join room</button>
          </section>
          <section>
            <h2>Current session</h2>
            <button id="leave">Leave / forfeit</button>
            <h2 id="timer" />
            <p id="opponent" />
          </section>
        </div>
        <div id="battle-workspace" hidden>
          <section className="battle-problem">
            <h2>Problem</h2>
            <h2 id="title" />
            <pre id="problem" />
          </section>
          <section className="battle-code">
            <div className="battle-toolbar">
              <h2>Solution</h2>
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
            <div id="source" />
            <button id="submit" disabled>Submit solution</button>
          </section>
        </div>
        <p id="result" aria-live="polite" />
        <div className="battle-records">
          <section>
            <h2>Battle rankings</h2>
            <pre id="rankings" />
          </section>
          <section>
            <h2>Match history</h2>
            <pre id="history" />
          </section>
        </div>
      </main>
      <PageScript src="/battles.js" />
    </Document>
  );
}
