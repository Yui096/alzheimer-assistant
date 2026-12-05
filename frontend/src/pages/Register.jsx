import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth';

export default function Register() {
  const { registerCaretaker } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    username: '',
    first_name: '',
    last_name: '',
    email: '',
    password: '',
  });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  function update(field) {
    return (e) => setForm({ ...form, [field]: e.target.value });
  }

  async function submit(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await registerCaretaker(form);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Registration failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container narrow">
      <div className="auth-hero">
        <div className="brand-mark">🧠</div>
        <h1>Join as a caretaker</h1>
        <p>Set up your account, then add the patients you care for.</p>
      </div>
      <div className="card">
        <h1>Caretaker registration</h1>
        <p className="muted">
          Create your caretaker account. You will add patient accounts from your
          dashboard afterwards.
        </p>
        {error && <div className="error">{error}</div>}
        <form onSubmit={submit}>
          <label htmlFor="username">Username</label>
          <input id="username" value={form.username} onChange={update('username')} required />
          <label htmlFor="first_name">First name</label>
          <input id="first_name" value={form.first_name} onChange={update('first_name')} />
          <label htmlFor="last_name">Last name</label>
          <input id="last_name" value={form.last_name} onChange={update('last_name')} />
          <label htmlFor="email">Email</label>
          <input id="email" type="email" value={form.email} onChange={update('email')} required />
          <label htmlFor="password">Password (at least 8 characters)</label>
          <input
            id="password"
            type="password"
            value={form.password}
            onChange={update('password')}
            minLength={8}
            required
          />
          <button type="submit" className="full" disabled={busy}>
            {busy ? 'Creating account…' : 'Register'}
          </button>
        </form>
        <p style={{ marginTop: '1rem' }}>
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </div>
    </div>
  );
}
