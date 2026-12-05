import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { knownPeople, memories, patients as patientsApi } from '../api';
import { useAuth } from '../auth';

export default function Dashboard() {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const [list, setList] = useState([]);
  const [stats, setStats] = useState({ people: 0, memories: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    username: '',
    first_name: '',
    last_name: '',
    email: '',
    password: '',
    date_of_birth: '',
    notes: '',
  });
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  function load() {
    setLoading(true);
    Promise.all([patientsApi.list(), knownPeople.list(), memories.list()])
      .then(([patients, people, mems]) => {
        setList(patients);
        setStats({ people: people.length, memories: mems.length });
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  // /dashboard?new=1 (from the sidebar's "Add patient") opens the form.
  useEffect(() => {
    if (searchParams.get('new') === '1') setShowForm(true);
  }, [searchParams]);

  function update(field) {
    return (e) => setForm({ ...form, [field]: e.target.value });
  }

  async function createPatient(e) {
    e.preventDefault();
    setFormError('');
    setBusy(true);
    try {
      const payload = { ...form };
      if (!payload.date_of_birth) delete payload.date_of_birth;
      await patientsApi.create(payload);
      setForm({
        username: '',
        first_name: '',
        last_name: '',
        email: '',
        password: '',
        date_of_birth: '',
        notes: '',
      });
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(err.message || 'Could not create patient.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container">
      <div className="page-head">
        <h1>Caretaker dashboard</h1>
        <p className="muted">
          Welcome, {user?.username}. Manage your patients here
          {list.length > 0 && ` · ${list.length} patient${list.length === 1 ? '' : 's'}`}.
        </p>
      </div>
      {error && <div className="error">{error}</div>}

      <div className="stats">
        <div className="stat sky">
          <span className="stat-icon indigo">👥</span>
          <div>
            <div className="stat-num">{list.length}</div>
            <div className="stat-label">Patients</div>
          </div>
        </div>
        <div className="stat pink">
          <span className="stat-icon green">🖼️</span>
          <div>
            <div className="stat-num">{stats.people}</div>
            <div className="stat-label">Known people</div>
          </div>
        </div>
        <div className="stat yellow">
          <span className="stat-icon amber">💭</span>
          <div>
            <div className="stat-num">{stats.memories}</div>
            <div className="stat-label">Memories saved</div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="row">
          <h2 style={{ margin: 0 }}>My patients</h2>
          <button type="button" onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Cancel' : '+ Add patient'}
          </button>
        </div>

        {showForm && (
          <form onSubmit={createPatient} style={{ marginTop: '1rem' }}>
            {formError && <div className="error">{formError}</div>}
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
            <label htmlFor="date_of_birth">Date of birth</label>
            <input
              id="date_of_birth"
              type="date"
              value={form.date_of_birth}
              onChange={update('date_of_birth')}
            />
            <label htmlFor="notes">Notes</label>
            <textarea id="notes" value={form.notes} onChange={update('notes')} rows={2} />
            <button type="submit" disabled={busy}>
              {busy ? 'Creating…' : 'Create patient account'}
            </button>
          </form>
        )}

        {loading ? (
          <p>Loading patients…</p>
        ) : list.length === 0 ? (
          <div className="empty">
            No patients yet. Add your first patient above to get started.
          </div>
        ) : (
          <div className="grid" style={{ marginTop: '1rem' }}>
            {list.map((p) => {
              const name = `${p.user.first_name || p.user.username} ${p.user.last_name || ''}`.trim();
              return (
                <div key={p.id} className="card person person-card" style={{ marginBottom: 0 }}>
                  <span className="avatar">{name.charAt(0)}</span>
                  <div style={{ flex: 1 }}>
                    <strong>{name}</strong>
                    <div className="muted">
                      @{p.user.username}
                      {p.date_of_birth ? ` · Born ${p.date_of_birth}` : ''}
                    </div>
                    {p.notes && <div className="muted">{p.notes}</div>}
                    <div className="action-row" style={{ justifyContent: 'flex-start' }}>
                      <Link className="btn" to={`/patients/${p.id}`}>
                        Manage
                      </Link>
                      <Link className="btn secondary" to={`/patient/${p.id}/home`}>
                        Patient view
                      </Link>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
