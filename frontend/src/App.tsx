const routes = [
  ["/case-setup", "Case Setup"],
  ["/assessment", "Assessment"],
  ["/evidence-reports", "Evidence & Reports"],
  ["/system-analytics", "System & Analytics"],
] as const;

function pageCopy(pathname: string) {
  if (pathname === "/case-setup") {
    return { eyebrow: "Case setup", title: "Prepare the case before the signal starts.", intro: "Create a subject, capture the context, and confirm the evidence needed for a focused assessment." };
  }
  if (pathname === "/assessment" || pathname.startsWith("/assessment/")) {
    return { eyebrow: "Live assessment", title: "See the signal. Keep the context.", intro: "Bring face, voice, and evidence signals together in one assessment workspace." };
  }
  if (pathname === "/evidence-reports" || pathname.startsWith("/reports/")) {
    return { eyebrow: "Evidence & reports", title: "Review the record behind the result.", intro: "Inspect evidence, compare signals, and keep a clear historical record of each case." };
  }
  if (pathname === "/system-analytics") {
    return { eyebrow: "System & analytics", title: "Know how the system is performing.", intro: "Monitor readiness, service health, and the quality of the signals powering each assessment." };
  }
  return { eyebrow: "Single-port assessment workspace", title: "See the signal. Keep the context.", intro: "Set up a case, bring together face, voice, and evidence signals, and review a clear historical record." };
}

export default function App() {
  const copy = pageCopy(window.location.pathname);

  return (
    <div className="app-shell">
      <header className="app-header">
        <a className="brand" href="/case-setup" aria-label="TruSight home">
          TruSight
        </a>
        <nav aria-label="Primary navigation">
          {routes.map(([href, label]) => (
            <a key={href} href={href}>
              {label}
            </a>
          ))}
        </nav>
      </header>
      <main className="app-main">
        <p className="eyebrow">{copy.eyebrow}</p>
        <h1>{copy.title}</h1>
        <p className="intro">{copy.intro}</p>
        <a className="primary-link" href="/case-setup">
          Begin with Case Setup
        </a>
      </main>
    </div>
  );
}
