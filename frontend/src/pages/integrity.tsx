import { Document, PageScript, ThemeScript } from '../components/Document.js';

export default function IntegrityPage() {
  return (
    <Document bodyProps={{ style: { padding: "24px" } }} head={
      <>
          <meta charSet="utf-8" />
          <title>Contest integrity | HIGHH</title>
          <meta name="robots" content="noindex,follow" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="style.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
      </>
    }>
      <ThemeScript />
      <a href="/developer.html">Developer studio</a>
      <h1>Contest integrity</h1>
      <select id="contest" />
      <input id="key" type="password" placeholder="Admin key" />
      <button id="load">Load evidence</button>
      <button id="clusters">Similarity clusters</button>
      <section id="clusterRows" />
      <section id="results" />
      <h2>Disqualification / restoration</h2>
      <input id="owner" placeholder="Username" />
      <input id="reason" placeholder="Reason" />
      <button id="exclude">Disqualify</button>
      <button id="restore">Restore</button>
      <h2>Appeals</h2>
      <button id="appeals">Load appeals</button>
      <section id="appealRows" />
      <p id="status" role="status" />
      <PageScript src="integrity.js" />
    </Document>
  );
}
