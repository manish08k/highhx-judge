import { ArenaPanel } from '../components/ArenaPanel.js';
import { Document, PageScript, ThemeScript } from '../components/Document.js';

export default function ArenaPage() {
  return (
    <Document bodyProps={{ style: { padding: "24px" } }} head={
      <>
          <meta charSet="utf-8" />
          <title>Contest standings | HIGHH</title>
          <meta name="robots" content="noindex,follow" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/style.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
      </>
    }>
      <ThemeScript />
      <a href="/">Back to practice</a>
      <h1>{"Contest standings & integrity review"}</h1>
      <p>Official standings exclude virtual participants. Similarity flags require human review.</p>
      <div id="arena-root"><ArenaPanel /></div>
      <PageScript src="/arena-react.js" />
    </Document>
  );
}
