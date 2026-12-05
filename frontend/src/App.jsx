import { useState } from 'react';
import {
  BrowserRouter,
  Routes,
  Route,
  Link,
  NavLink,
  Navigate,
  useLocation,
  useNavigate,
} from 'react-router-dom';
import { AuthProvider, useAuth } from './auth';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import PatientDetail from './pages/PatientDetail';
import PatientHome from './pages/PatientHome';
import AskQuestion from './pages/AskQuestion';
import WhoIsThis from './pages/WhoIsThis';

/* Simple top bar for patient and auth pages — kept deliberately plain. */
function SimpleHeader() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  return (
    <header className="header">
      <Link to="/" className="brand">
        <span className="brand-mark">🧠</span>
        <span>Smart Alzheimer's Care</span>
      </Link>
      <span className="user">
        {user && (
          <>
            <span>{user.username}</span>
            <span className="role-badge">{user.role}</span>
            <button
              type="button"
              onClick={() => {
                logout();
                navigate('/login');
              }}
            >
              Log out
            </button>
          </>
        )}
      </span>
    </header>
  );
}

/* Sidebar for caretaker pages: dashboard + patient management. */
function Sidebar({ open, onClose }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const initial = (user?.username || '?').charAt(0).toUpperCase();
  return (
    <>
      <div className={`scrim${open ? ' show' : ''}`} onClick={onClose} />
      <aside className={`sidebar${open ? ' open' : ''}`}>
        <Link to="/dashboard" className="sidebar-brand" onClick={onClose}>
          <span className="brand-mark">🧠</span>
          <span>Smart Alzheimer's Care</span>
        </Link>
        <nav className="sidebar-nav">
          <div className="nav-label">Care</div>
          <NavLink to="/dashboard" end className="nav-item" onClick={onClose}>
            <span className="nav-icon">🏠</span> Dashboard
          </NavLink>
        </nav>
        <div className="sidebar-foot">
          {user && (
            <div className="sidebar-user">
              <span className="avatar">{initial}</span>
              <div>
                <div className="name">{user.username}</div>
                <div className="role">{user.role}</div>
              </div>
            </div>
          )}
          <button
            type="button"
            className="secondary block"
            onClick={() => {
              logout();
              navigate('/login');
            }}
          >
            Log out
          </button>
        </div>
      </aside>
    </>
  );
}

function pageTitle(pathname) {
  if (pathname === '/dashboard') return 'Dashboard';
  if (pathname.startsWith('/patients/')) return 'Patient profile';
  return 'Smart Alzheimer\'s Care';
}

/* Chooses the shell: sidebar for caretaker pages, plain header otherwise. */
function Layout({ children }) {
  const { user } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const isCaretakerArea =
    user?.role === 'CARETAKER' &&
    (location.pathname === '/dashboard' ||
      location.pathname.startsWith('/patients/'));

  if (!isCaretakerArea) {
    return (
      <>
        <SimpleHeader />
        <main className="content">{children}</main>
        <footer className="footer">
          Smart Alzheimer's Patient Care System · Built for families
        </footer>
      </>
    );
  }

  return (
    <div className="layout">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main">
        <div className="topbar">
          <button
            type="button"
            className="hamburger"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open menu"
          >
            ☰
          </button>
          <span className="page-title">{pageTitle(location.pathname)}</span>
        </div>
        <main className="content">{children}</main>
        <footer className="footer">
          Smart Alzheimer's Patient Care System · Built for families
        </footer>
      </div>
    </div>
  );
}

function RequireAuth({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="container">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <div className="container">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === 'PATIENT' && user.patient_profile_id) {
    return <Navigate to={`/patient/${user.patient_profile_id}/home`} replace />;
  }
  return <Navigate to="/dashboard" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<HomeRedirect />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route
              path="/dashboard"
              element={
                <RequireAuth>
                  <Dashboard />
                </RequireAuth>
              }
            />
            <Route
              path="/patients/:id"
              element={
                <RequireAuth>
                  <PatientDetail />
                </RequireAuth>
              }
            />
            <Route
              path="/patient/:id/home"
              element={
                <RequireAuth>
                  <PatientHome />
                </RequireAuth>
              }
            />
            <Route
              path="/patient/:id/ask"
              element={
                <RequireAuth>
                  <AskQuestion />
                </RequireAuth>
              }
            />
            <Route
              path="/patient/:id/who-is-this"
              element={
                <RequireAuth>
                  <WhoIsThis />
                </RequireAuth>
              }
            />
            <Route path="*" element={<div className="container">Page not found.</div>} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AuthProvider>
  );
}
