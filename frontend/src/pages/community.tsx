import { Document, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function CommunityPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <title>{"HIGHH Community — Coding Discussions, Projects & Issues"}</title>
          <meta name="description" content="Join the HIGHH developer community to ask programming questions, discuss algorithms, share GitHub projects, and work through software issues." />
          <meta name="robots" content="index,follow" />
          <link rel="canonical" href="https://highh.space/community/" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <meta property="og:site_name" content="HIGHH" />
          <meta property="og:title" content="HIGHH Developer Community" />
          <meta property="og:description" content="Ask coding questions, share projects, and solve software issues together." />
          <meta property="og:url" content="https://highh.space/community/" />
          <link rel="stylesheet" href="/community-hub-v2.css" />
          <JsonLd json={"{\"@context\":\"https://schema.org\",\"@type\":\"CollectionPage\",\"name\":\"HIGHH Developer Community\",\"url\":\"https://highh.space/community/\",\"inLanguage\":\"en\",\"isPartOf\":{\"@id\":\"https://highh.space/#website\"},\"publisher\":{\"@id\":\"https://highh.space/#organization\"}}"} />
      </>
    }>
      <ThemeScript />
      <a className="skip-link" href="#community-main">Skip to community</a>
      <header className="hub-header">
        <div className="header-inner">
          <a className="brand" href="/">
            <img src="/favicon.svg" alt="" width={32} height={32} />
            {" HIGHH"}
          </a>
          <nav aria-label="HIGHH">
            <a href="/problems/">Problems</a>
            <a href="/system-design/">System design</a>
            <a href="/guides/">Guides</a>
            <a href="/community/" aria-current="page">Community</a>
          </nav>
          <a id="identity" className="account" href={"/account.html?mode=login&next=%2Fcommunity%2F"}>Sign in</a>
        </div>
      </header>
      <main className="hub-shell" id="community-main">
        <section className="hub-intro">
          <div>
            <h1>HIGHH Community</h1>
            <p>A place to ask, build, and learn with other developers.</p>
          </div>
          <button type="button" id="new-post" className="primary">+ New post</button>
        </section>
        <div className="hub-grid">
          <aside className="hub-sidebar" aria-label="Community navigation">
            <div className="panel nav-panel">
              <h2>Explore</h2>
              <div id="kinds" className="filter-list">
                <button type="button" data-kind="" aria-pressed="true">All discussions</button>
                <button type="button" data-kind="question" aria-pressed="false">Questions</button>
                <button type="button" data-kind="project" aria-pressed="false">GitHub projects</button>
                <button type="button" data-kind="issue" aria-pressed="false">Issue solving</button>
                <button type="button" data-kind="profile" aria-pressed="false">Developer profiles</button>
                <button type="button" data-kind="discussion" aria-pressed="false">General discussions</button>
              </div>
              <div className="nav-divider" />
              <h2>My space</h2>
              <div className="filter-list my-space">
                <button type="button" id="saved-filter" aria-pressed="false">Saved posts</button>
                <button type="button" id="share-profile">Share my profile</button>
              </div>
            </div>
            <div className="sidebar-links">
              <a href="/">Practice workspace</a>
              <a href="/about/">About HIGHH</a>
            </div>
          </aside>
          <section className="hub-center" aria-label="Community posts">
            <a id="back-feed" className="back-link" href="/community/" hidden>← All discussions</a>
            <div className="panel compose-shortcut" id="compose-shortcut">
              <div className="shortcut-icon" aria-hidden="true">H</div>
              <button type="button" id="compose-trigger">What are you working on?</button>
              <button type="button" id="quick-question" className="text-action">Ask a question</button>
            </div>
            <form id="composer" className="panel composer" hidden>
              <div className="panel-title">
                <h2>Create a post</h2>
                <button id="close-composer" type="button" className="quiet">Close</button>
              </div>
              <div className="form-row">
                <label>
                  Post type
                  <select name="kind">
                    <option value="discussion">Discussion</option>
                    <option value="question">Question</option>
                    <option value="project">Project showcase</option>
                    <option value="issue">GitHub issue</option>
                    <option value="profile">Profile</option>
                  </select>
                </label>
                <label>
                  Category
                  <select name="category" id="post-category" />
                </label>
              </div>
              <label>
                Title
                <input name="title" required maxLength={200} placeholder="What would you like to share?" />
              </label>
              <label>
                Details
                <textarea name="body" required maxLength={20000} rows={7} placeholder="Describe your question, solution, or project. Include relevant code as text." />
              </label>
              <label>
                <span id="github-label">GitHub link (optional)</span>
                <input name="github" type="url" maxLength={500} placeholder="https://github.com/username/repository" />
              </label>
              <p className="muted">Posts and replies are public. Never include private credentials, hidden test data, or active contest solutions.</p>
              <p className="inline-status" id="composer-status" role="status" />
              <div className="actions">
                <button type="submit" className="primary">Publish post</button>
              </div>
            </form>
            <section id="feed-tools" className="panel feed-tools">
              <div className="panel-title">
                <h2 id="feed-heading">Latest discussions</h2>
                <button type="button" className="quiet" id="refresh-feed">Refresh</button>
              </div>
              <form id="filters" className="filters">
                <div className="search-row">
                  <label className="search-box">
                    <span className="sr-only">Search discussions</span>
                    <input name="q" type="search" maxLength={150} placeholder="Search titles and posts" />
                  </label>
                  <button type="submit">Search</button>
                </div>
                <div className="filter-row">
                  <label>
                    Topic
                    <select name="category" id="category-filter">
                      <option value="">All topics</option>
                    </select>
                  </label>
                  <label id="state-filter">
                    Status
                    <select name="state">
                      <option value="">Any status</option>
                      <option value="open">Open</option>
                      <option value="resolved">Resolved</option>
                    </select>
                  </label>
                  <button type="button" id="reset-filters" className="quiet" hidden>Clear filters</button>
                </div>
              </form>
            </section>
            <p id="status" role="status" aria-live="polite" className="status" />
            <div id="feed" className="feed" aria-busy="true">
              <div className="panel loading-panel">
                <div className="loading-spans" aria-hidden="true">
                  <span />
                  <span />
                  <span />
                </div>
                <p>Loading discussions…</p>
              </div>
            </div>
            <button id="more" type="button" className="more" hidden>Load more posts</button>
            <noscript>
              <style>{"#feed .loading-panel{display:none}"}</style>
              <p>
                {"JavaScript is required to browse and participate in the live community. "}
                <a href="/guides/">Read public learning guides</a>
                .
              </p>
            </noscript>
          </section>
          <aside className="hub-right" aria-label="Community resources">
            <section className="panel side-panel" id="involved-panel">
              <h2>Get involved</h2>
              <button type="button" className="side-action" data-compose="question">
                <strong>Ask a coding question</strong>
                <span>Get help with your approach or code.</span>
              </button>
              <button type="button" className="side-action" data-compose="project">
                <strong>Showcase a project</strong>
                <span>Share your GitHub repository.</span>
              </button>
              <button type="button" className="side-action" data-compose="issue">
                <strong>Work through an issue</strong>
                <span>Discuss a bug or pull request.</span>
              </button>
            </section>
            <section className="panel side-panel">
              <h2>Learn by doing</h2>
              <a href="/problems/">
                {"Coding problems "}
                <span>→</span>
              </a>
              <a href="/guides/dsa/">
                {"DSA guide "}
                <span>→</span>
              </a>
              <a href="/system-design/">
                {"System design "}
                <span>→</span>
              </a>
            </section>
            <details className="panel side-panel rules">
              <summary>Community guidelines</summary>
              <ul>
                <li>Respect other developers.</li>
                <li>Share only content you may publish.</li>
                <li>Never disclose private credentials, hidden tests or active contest solutions.</li>
                <li>Report spam or abuse.</li>
              </ul>
            </details>
          </aside>
        </div>
      </main>
      <dialog id="report-dialog">
        <form method="dialog" id="report-form">
          <h2>Report content</h2>
          <label>
            Reason
            <textarea required maxLength={1000} name="reason" rows={4} />
          </label>
          <p className="muted">Reports are reviewed by HIGHH moderators.</p>
          <p id="report-status" className="inline-status" role="status" />
          <div className="actions">
            <button type="button" id="cancel-report">Cancel</button>
            <button type="submit" className="primary">Submit report</button>
          </div>
        </form>
      </dialog>
      <footer>
        <a href="/">HIGHH</a>
        <a href="/about/">About</a>
        <a href="/problems/">Problem catalog</a>
        <a href="/guides/">Guides</a>
      </footer>
      <PageScript src="/community-hub-v2.js" />
    </Document>
  );
}
