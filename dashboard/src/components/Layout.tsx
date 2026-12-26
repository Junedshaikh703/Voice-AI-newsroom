import { NavLink, Outlet } from "react-router-dom";

const navItems = [
  { to: "/", label: "Overview" },
  { to: "/feed", label: "Intelligence Feed" },
  { to: "/companies", label: "Company Profiles" },
  { to: "/technical", label: "Technical Intelligence" },
  { to: "/business", label: "Business Intelligence" },
  { to: "/pipeline", label: "AI Pipeline Lab" },
  { to: "/reports", label: "Reports" },
  { to: "/sources", label: "Source Management" },
  { to: "/review", label: "Review Queue" },
  { to: "/settings", label: "Settings" },
];

export function Layout() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100 md:flex-row">
      <aside className="w-full border-b border-slate-800 bg-slate-900/50 p-4 md:w-64 md:shrink-0 md:border-r md:border-b-0">
        <div className="mb-6 px-2">
          <div className="text-sm font-bold tracking-wide text-indigo-400">
            VOICE AI NEWSROOM
          </div>
          <div className="mt-0.5 text-[11px] text-slate-400">
            Industry Intelligence Prototype
          </div>
        </div>
        <nav className="flex flex-wrap gap-1 md:flex-col md:space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `block rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-600/20 text-indigo-300"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-100"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-8 hidden rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-[11px] text-slate-400 md:block">
          <div className="font-semibold text-slate-300">Data Transparency</div>
          <p className="mt-1 leading-relaxed">
            <span className="text-sky-300">Real Collected</span> records come from live public
            feeds (arXiv, GitHub, RSS). <span className="text-violet-300">Sample Demo</span>{" "}
            records illustrate watchlist coverage and are never marked Verified.
          </p>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-6 md:p-8">
        <Outlet />
      </main>
    </div>
  );
}
