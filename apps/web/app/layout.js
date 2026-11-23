export const metadata = {
  title: "J3G Agent Hub",
  description: "Self-hosted search and monitoring for specialized agents",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, fontFamily: "Georgia, serif", background: "#f4f1ea", color: "#1c2430" }}>
        {children}
      </body>
    </html>
  );
}
