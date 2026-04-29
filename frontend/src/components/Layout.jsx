import { Outlet, NavLink, useNavigate } from "react-router-dom";
import { MessageSquare, FileText, LogOut } from "lucide-react";

export default function Layout() {
  const navigate = useNavigate();
  const user = JSON.parse(localStorage.getItem("user") || "{}");

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login");
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-logo">
          Asistente<br />
          <span>Ventanas IA</span>
        </div>

        <nav className="sidebar-nav">
          <NavLink
            to="/chat"
            className={({ isActive }) => "nav-item" + (isActive ? " active" : "")}
          >
            <MessageSquare size={16} />
            Chat
          </NavLink>

          {user.role === "admin" && (
            <NavLink
              to="/documents"
              className={({ isActive }) => "nav-item" + (isActive ? " active" : "")}
            >
              <FileText size={16} />
              Documentos
            </NavLink>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="user-name">{user.name || "Usuario"}</div>
          <div>{user.role === "admin" ? "Administrador" : "Usuario"}</div>
          <button className="logout-btn" onClick={logout}>
            <LogOut size={13} />
            Cerrar sesión
          </button>
        </div>
      </aside>

      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
