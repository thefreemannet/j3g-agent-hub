import { Logo } from "../ui";

export default function WaitingPage() {
  return (
    <main className="auth">
      <section className="panel auth-card">
        <div className="brand"><Logo /><span><strong>J3G</strong><span>AGENT HUB</span></span></div>
        <h1 style={{ fontSize: 32 }}>Waiting for approval</h1>
        <p className="lede">The account was created. An administrator has to approve it before you can sign in.</p>
        <p style={{ marginTop: 16 }}><a href="/login">Back to sign in</a></p>
      </section>
    </main>
  );
}
