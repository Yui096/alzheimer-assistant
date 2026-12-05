import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const user = await login(username, password);
      if (user.role === 'PATIENT' && user.patient_profile_id) {
        navigate(`/patient/${user.patient_profile_id}/home`);
      } else {
        navigate('/dashboard');
      }
    } catch (err) {
      setError(err.message || 'Login failed. Check your username and password.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container narrow">
      <div className="auth-hero">
        <div className="brand-mark">🧠</div>
        <h1>Welcome back</h1>
        <p>A gentle memory companion for the people you love.</p>
      </div>
      <div className="card">
        <h1>Log in</h1>
        <p className="muted">Caretakers and patients use the same login.</p>
        {error && <div className="error">{error}</div>}
        <form onSubmit={submit}>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            required
          />
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
          <button type="submit" className="full" disabled={busy}>
            {busy ? 'Logging in…' : 'Log in'}
          </button>
        </form>
        <p style={{ marginTop: '1rem' }}>
          Caretaker without an account? <Link to="/register">Register here</Link>
        </p>
      </div>
    </div>
  );
}
