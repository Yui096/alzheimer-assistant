import { useEffect, useState } from 'react';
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
import { patients as patientsApi } from './api';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import PatientDetail from './pages/PatientDetail';
import PatientHome from './pages/PatientHome';
import AskQuestion from './pages/AskQuestion';
import WhoIsThis from './pages/WhoIsThis';
import MemoriesPage from './pages/MemoriesPage';
import PeoplePage from './pages/PeoplePage';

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

/* Sidebar for caretaker pages: dashboard, memories, people, patients. */
function Sidebar({ open, onClose }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [patientList, setPatientList] = useState([]);
  const initial = (user?.username || '?').charAt(0).toUpperCase();

  useEffect(() => {
    if (user?.role === 'CARETAKER') {
      patientsApi
        .list()
        .then(setPatientList)
        .catch(() => setPatientList([]));
    }
  }, [user]);

  return (
    <>
      <div className={`scrim${open ? ' show' : ''}`} onClick={onClose} />
      <aside className={`sidebar${open ? ' open' : ''}`}>
        <Link to="/dashboard" className="sidebar-brand" onClick={onClose}>
          <span className="brand-mark">🧠</span>
          <span>Smart Alzheimer's Care</span>
        </Link>
        <nav className="sidebar-nav">
          <div className="nav-label">Menu</div>
          <NavLink to="/dashboard" end className="nav-item" onClick={onClose}>
            <span className="nav-icon">🏠</span> Dashboard
          </NavLink>
          <NavLink to="/memories" className="nav-item" onClick={onClose}>
            <span className="nav-icon">💭</span> Memories
          </NavLink>
          <NavLink to="/people" className="nav-item" onClick={onClose}>
            <span className="nav-icon">👥</span> Known people
          </NavLink>
          <div className="nav-label">Patients</div>
          <div className="nav-sub">
            {patientList.map((p) => {
              const name = `${p.user.first_name || p.user.username} ${p.user.last_name || ''}`.trim();
              return (
                <NavLink
                  key={p.id}
                  to={`/patients/${p.id}`}
                  className="nav-item"
                  onClick={onClose}
                >
                  <span className="nav-icon">👤</span> {name}
                </NavLink>
              );
            })}
            <Link to="/dashboard?new=1" className="nav-item" onClick={onClose}>
              <span className="nav-icon">＋</span> Add patient
            </Link>
          </div>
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

/* Chooses the shell: sidebar for caretaker pages, plain header otherwise. */
function Layout({ children }) {
  const { user } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const isCaretakerArea =
    user?.role === 'CARETAKER' &&
    (location.pathname === '/dashboard' ||
      location.pathname === '/memories' ||
      location.pathname === '/people' ||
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
            ☰ Menu
          </button>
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
              path="/memories"
              element={
                <RequireAuth>
                  <MemoriesPage />
                </RequireAuth>
              }
            />
            <Route
              path="/people"
              element={
                <RequireAuth>
                  <PeoplePage />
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
