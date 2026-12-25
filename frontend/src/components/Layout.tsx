import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { BookIcon, BotIcon, DashboardIcon, HistoryIcon, StoreIcon } from "./Icons";

const navItems = [
  { to: "/", label: "Tổng quan", icon: DashboardIcon, end: true },
  { to: "/stores", label: "Quản lý cửa hàng", icon: StoreIcon, end: false },
  { to: "/knowledge", label: "Kho dữ liệu", icon: BookIcon, end: false },
  { to: "/playground", label: "Chatbot Playground", icon: BotIcon, end: false },
  { to: "/conversations", label: "Lịch sử hội thoại", icon: HistoryIcon, end: false },
];

export function Layout() {
  const { admin, logout } = useAuth();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-mark">
            <BotIcon size={20} />
          </div>
          <div>
            <div className="brand-title">Multi-Shop AI</div>
            <div className="brand-subtitle">Quản trị kho tri thức</div>
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="Menu chính">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-card">
            <div className="user-info">
              <div className="user-name">{admin?.full_name || admin?.username}</div>
              <div className="user-role">@{admin?.username}</div>
            </div>
            <button type="button" className="btn-logout" onClick={logout}>
              Đăng xuất
            </button>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <div className="page-container">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
