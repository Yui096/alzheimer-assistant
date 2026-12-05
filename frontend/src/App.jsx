import { BrowserRouter, Routes, Route, Link, Navigate, useNavigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './auth';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import PatientDetail from './pages/PatientDetail';
import PatientHome from './pages/PatientHome';
import AskQuestion from './pages/AskQuestion';
import WhoIsThis from './pages/WhoIsThis';

function Header() {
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
        <Header />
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
        <footer className="footer">
          Smart Alzheimer's Patient Care System · Built for families
        </footer>
      </BrowserRouter>
    </AuthProvider>
  );
}
