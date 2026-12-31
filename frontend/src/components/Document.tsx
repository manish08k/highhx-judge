import type { HTMLAttributes, ReactNode } from 'react';

interface DocumentProps {
  head: ReactNode;
  children: ReactNode;
  bodyProps?: HTMLAttributes<HTMLBodyElement>;
}

/** A complete static document, shared by the Vercel and Python hosts. */
export function Document({ head, children, bodyProps }: DocumentProps) {
  return (
    <html lang="en">
      <head>{head}</head>
      <body {...bodyProps}>{children}</body>
    </html>
  );
}

export function ThemeScript() {
  return <script src="/theme.js" />;
}

export function PageScript({ src }: { src: string }) {
  return <script type="module" src={src} />;
}

/** Only authored structured data is passed here; never insert user HTML. */
export function JsonLd({ json }: { json: string }) {
  // A literal '<' in JSON could otherwise end the script element.
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: json.replace(/</g, '\\u003c') }} />;
}

interface SearchMetadataProps {
  title: string;
  description: string;
  robots: 'index,follow' | 'noindex,follow';
  canonical: string;
}

/** Consistent title, canonical and share metadata for standard HIGHH pages. */
export function SearchMetadata({ title, description, robots, canonical }: SearchMetadataProps) {
  return (
    <>
      <title>{title}</title>
      <meta name="description" content={description} />
      <meta name="robots" content={robots} />
      <link rel="canonical" href={canonical} />
      <meta property="og:type" content="website" />
      <meta property="og:site_name" content="HIGHH" />
      <meta property="og:title" content={title} />
      <meta property="og:description" content={description} />
      <meta property="og:url" content={canonical} />
      {robots === 'index,follow' ? <>
        <meta property="og:image" content="https://highh.space/highh-share.png" />
        <meta property="og:image:width" content="1200" />
        <meta property="og:image:height" content="630" />
        <meta property="og:image:alt" content="HIGHH — Coding Practice &amp; Competitive Programming" />
        <meta name="twitter:card" content="summary_large_image" />
        <meta name="twitter:image" content="https://highh.space/highh-share.png" />
        <meta name="twitter:image:alt" content="HIGHH — Coding Practice &amp; Competitive Programming" />
      </> : <meta name="twitter:card" content="summary" />}
      <meta name="twitter:title" content={title} />
      <meta name="twitter:description" content={description} />
    </>
  );
}
