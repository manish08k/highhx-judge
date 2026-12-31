import { Document } from '../components/Document.js';

export default function ProgressPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <title>Progress | HIGHH</title>
          <meta name="robots" content="noindex,follow" />
          <meta httpEquiv="refresh" content="0;url=/?progress=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
      </>
    }>
      <a href="/?progress=1">Open progress</a>
    </Document>
  );
}
