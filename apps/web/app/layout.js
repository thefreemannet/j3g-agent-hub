import "./globals.css";

export const metadata = {
  title: "J3G Agent Hub",
  description: "Self-hosted search and monitoring for specialized agents",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
