import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { API_URL, knownPeople, patients as patientsApi } from '../api';

export default function PeoplePage() {
  const [people, setPeople] = useState([]);
  const [patientNames, setPatientNames] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  function load() {
    setLoading(true);
    Promise.all([knownPeople.list(), patientsApi.list()])
      .then(([allPeople, patients]) => {
        setPeople(allPeople);
        const names = {};
        patients.forEach((p) => {
          names[p.id] = `${p.user.first_name || p.user.username} ${p.user.last_name || ''}`.trim();
        });
        setPatientNames(names);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  async function deletePerson(personId) {
    if (!window.confirm('Remove this person?')) return;
    await knownPeople.remove(personId);
    load();
  }

  const grouped = {};
  people.forEach((p) => {
    (grouped[p.patient] = grouped[p.patient] || []).push(p);
  });
  const patientIds = Object.keys(grouped).map(Number);

  return (
    <div className="container">
      <div className="page-head">
        <h1>Known people</h1>
        <p className="muted">
          Family and friends your patients should recognise. Their photos are
          used by face recognition ("Who Is This?").
        </p>
      </div>
      {error && <div className="error">{error}</div>}
      {loading ? (
        <p>Loading people…</p>
      ) : people.length === 0 ? (
        <div className="empty">
          No known people yet. Add them from a patient's page.
        </div>
      ) : (
        patientIds.map((pid) => (
          <div key={pid}>
            <div className="group-head">
              {patientNames[pid] || `Patient ${pid}`} ·{' '}
              <Link to={`/patients/${pid}`}>Open patient →</Link>
            </div>
            <div className="grid">
              {grouped[pid].map((p) => (
                <div key={p.id} className="card person person-card" style={{ marginBottom: 0 }}>
                  {p.photo ? (
                    <img src={p.photo.startsWith('http') ? p.photo : API_URL + p.photo} alt={p.name} />
                  ) : (
                    <span className="avatar">{p.name.charAt(0)}</span>
                  )}
                  <div style={{ flex: 1 }}>
                    <strong>{p.name}</strong>
                    <div className="muted">{p.relationship}</div>
                    {p.notes && <div className="muted">{p.notes}</div>}
                    <div className="action-row" style={{ justifyContent: 'flex-start' }}>
                      <button type="button" className="danger" onClick={() => deletePerson(p.id)}>
                        Remove
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))
      )}
    </div>
  );
}
