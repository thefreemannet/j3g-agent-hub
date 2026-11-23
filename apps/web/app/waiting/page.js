export default function WaitingPage() {
  return (
    <main style={{ maxWidth: 560, margin: "0 auto", padding: "48px 20px" }}>
      <p style={{ letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 13 }}>J3G Agent Hub</p>
      <h1 style={{ fontWeight: 500, fontSize: 36 }}>Waiting for approval</h1>
      <p>The account was created. An administrator has to approve it before you can sign in.</p>
      <p>
        <a href="/login">Back to sign in</a>
      </p>
    </main>
  );
}
