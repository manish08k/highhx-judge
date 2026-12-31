import { Document, SearchMetadata, JsonLd, PageScript, ThemeScript } from '../components/Document.js';

export default function AccountPage() {
  return (
    <Document head={
      <>
          <meta charSet="utf-8" />
          <meta name="viewport" content="width=device-width,initial-scale=1" />
          <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
          <link rel="manifest" href="/manifest.webmanifest" />
          <meta name="theme-color" content="#08766d" />
          <link rel="stylesheet" href="/account-public.css" />
          <link rel="stylesheet" href="/platform-polish.css" />
          <link rel="stylesheet" href="/highhxcode.css" />
          <SearchMetadata title={"Account | HIGHH"} description={"HIGHH account or interactive workspace."} robots={"noindex,follow"} canonical={"https://highh.space/account.html"} />
          <JsonLd json={"{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Account | HIGHH\", \"url\": \"https://highh.space/account.html\"}"} />
      </>
    }>
      <ThemeScript />
      <header>
        <a href="/">HIGHH</a>
        <a href="/pricing.html">Subscription</a>
        <a href="/">Browse problems →</a>
      </header>
      <main>
        <section className="auth">
          <a className="brand" href="/">HIGHH / ACCOUNT</a>
          <h1 id="heading">Your account</h1>
          <p id="intro" hidden />
          <div id="guest">
            <button id="login" className="primary">Sign in</button>
            <button id="register">Create an account</button>
            <a href="/">Continue browsing as guest</a>
          </div>
          <form id="auth" hidden>
            <label>
              Username
              <input id="username" autoComplete="username" required minLength={3} maxLength={32} pattern="[a-zA-Z0-9_]+" />
            </label>
            <label>
              Email (for cloud accounts)
              <input id="email" type="email" autoComplete="email" />
            </label>
            <label>
              Password
              <input id="password" type="password" autoComplete="current-password" required minLength={8} maxLength={256} />
            </label>
            <button className="primary" id="submit">Sign in</button>
            <button type="button" id="switch">Create an account</button>
            <button type="button" id="back">Back</button>
          </form>
          <button type="button" id="forgot" hidden>Forgot password?</button>
          <form id="recover" hidden>
            <label>
              Account email
              <input id="recover-email" type="email" autoComplete="email" required />
            </label>
            <button className="primary">Send reset link</button>
            <a href="/account.html?mode=login">Back to sign in</a>
          </form>
          <form id="new-password" hidden>
            <label>
              New password
              <input id="reset-password" type="password" autoComplete="new-password" required minLength={8} maxLength={256} />
            </label>
            <button className="primary">Set new password</button>
          </form>
          <div id="google-area" hidden>
            <span>or</span>
            <button id="google">Continue with Google</button>
          </div>
          <div id="signed" hidden>
            <p id="identity" />
            <img id="avatar" hidden width={64} height={64} alt="Profile picture" referrerPolicy="no-referrer" />
            <form id="profile-settings">
              <label>
                Full name
                <input id="display-name" required maxLength={100} />
              </label>
              <label>
                Public username
                <input id="handle" required minLength={3} maxLength={32} pattern="[a-z0-9_]+" />
              </label>
              <label>
                Verified email
                <input id="private-email" readOnly />
              </label>
              <label>
                Bio
                <textarea id="bio" maxLength={500} />
              </label>
              <button type="submit">Save profile</button>
            </form>
            <a href="/">Go to workspace</a>
            <button id="logout">Sign out</button>
          </div>
          <p id="message" role="alert" />
        </section>
      </main>
      <PageScript src="/account.js" />
    </Document>
  );
}
