import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Compass,
  KanbanSquare,
  LogOut,
  Menu,
  ShieldCheck,
  Sparkles,
  User,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const initials = (user?.name || "U")
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  const handleLogout = () => {
    logout();
    navigate("/auth");
  };

  const navItems = [
    { to: "/discover", label: "Discover", icon: Compass },
    { to: "/copilot", label: "AI Copilot", icon: Sparkles },
    { to: "/tracker", label: "Tracker", icon: KanbanSquare },
    { to: "/profile", label: "Profile", icon: User },
  ];
  if (user?.role === "admin") {
    navItems.push({ to: "/admin", label: "Admin", icon: ShieldCheck });
  }

  return (
    <div className="app-shell">
      <div className="ambient-bg" aria-hidden="true">
        <div className="ambient-blob blob-1" />
        <div className="ambient-blob blob-2" />
        <div className="ambient-blob blob-3" />
      </div>

      <aside className={`sidebar ${drawerOpen ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">
            <Sparkles size={18} />
          </div>
          <span>CareerPilot AI</span>
        </div>

        <nav className="nav-list">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setDrawerOpen(false)}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-user">
          <div className="avatar">{initials}</div>
          <div className="sidebar-user-meta">
            <div className="sidebar-user-name">{user?.name || "Student"}</div>
            <div className="sidebar-user-role">{user?.role || "student"}</div>
          </div>
          <button
            type="button"
            className="logout-btn"
            onClick={handleLogout}
            title="Sign out"
            aria-label="Sign out"
          >
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      <div style={{ flex: 1, minWidth: 0 }}>
        <header className="mobile-bar">
          <div style={{ display: "flex", alignItems: "center", gap: 10, fontWeight: 800 }}>
            <div className="brand-mark" style={{ width: 28, height: 28 }}>
              <Sparkles size={15} />
            </div>
            <span>CareerPilot AI</span>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setDrawerOpen((v) => !v)}
            aria-label="Toggle navigation"
          >
            {drawerOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </header>

        <main className="main-area">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
