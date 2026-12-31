import { Document, SearchMetadata, JsonLd } from '../components/Document.js';

export default function NotFoundPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <SearchMetadata title={"Page not found | HIGHH"} description={"Page not found."} robots={"noindex,follow"} canonical={"https://highh.space/404.html"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Page not found | HIGHH\", \"url\": \"https://highh.space/404.html\"}"} />
          <link rel="icon" href="/favicon.svg" />
          <link rel="stylesheet" href="/seo-public.css" />
      </>
    }>
      <header>
        <a href="/">HIGHH</a>
        {" · "}
        <a href="/problems/">Problems</a>
      </header>
      <main>
        <h1>Page not found</h1>
        <a href="/problems/">Browse coding problems</a>
      </main>
      <footer>
        <a href="/">Practice workspace</a>
      </footer>
    </Document>
  );
}
