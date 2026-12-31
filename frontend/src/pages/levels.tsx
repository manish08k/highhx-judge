import { Document, PageScript } from '../components/Document.js';

export default function LevelsPage() {
  return (
    <Document bodyProps={{ className: "hx-levels-page" }} head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/levels.css" />
          <title>Levels and XP | HIGHH</title>
          <meta name="description" content="Explore HIGHH progression levels and verified achievements." />
          <meta name="robots" content="index,follow" />
          <link rel="canonical" href="https://highh.space/levels.html" />
          <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
          <meta property="og:type" content="website" />
          <meta property="og:site_name" content="HIGHH" />
          <meta property="og:title" content="Levels and XP | HIGHH" />
          <meta property="og:description" content="Explore HIGHH progression levels and verified achievements." />
          <meta property="og:url" content="https://highh.space/levels.html" />
      </>
    }>
      <main className="hx-shell">
        <nav className="hx-top">
          <a className="hx-brand" href="/">
            HIGHH
            <span>{" / Levels"}</span>
          </a>
          <a href="/?progress=1">My profile ↗</a>
        </nav>
        <div className="hx-heading">
          <div>
            <div className="hx-kicker">YOUR DEVELOPER JOURNEY</div>
            <h1>Rise through the ranks.</h1>
            <p>Every verified achievement moves your lifetime level forward.</p>
          </div>
          <a href="/" className="hx-secondary">Back to practice</a>
        </div>
        <p id="xp-status" className="hx-status" role="status">Loading progression…</p>
        <div id="xp-hero" />
        <div className="hx-layout">
          <div>
            <section className="hx-panel">
              <div className="hx-panel-heading">
                <h2>Activity breakdown</h2>
                <span>Lifetime XP</span>
              </div>
              <div id="xp-metrics" className="hx-metrics" />
              <p className="hx-footnote">Lesson completion is self-marked. System design is not awarded XP until server-side assessment is available.</p>
            </section>
            <section className="hx-panel">
              <div className="hx-panel-heading">
                <h2>Level milestones</h2>
                <span>Emblem upgrades</span>
              </div>
              <div id="xp-milestones" className="hx-milestones" />
            </section>
          </div>
          <aside className="hx-panel hx-board">
            <div className="hx-panel-heading">
              <h2>XP leaderboard</h2>
              <span>Top 100</span>
            </div>
            <div id="xp-ranking" />
          </aside>
        </div>
        <p className="hx-footnote">Lifetime XP is separate from contest rating. First completions count once; ranked battle rewards are limited to one verified victory per opponent.</p>
      </main>
      <PageScript src="/levels.js" />
    </Document>
  );
}
