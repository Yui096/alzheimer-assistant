import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { memories, patients as patientsApi } from '../api';

export default function MemoriesPage() {
  const [mems, setMems] = useState([]);
  const [patientNames, setPatientNames] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  function load() {
    setLoading(true);
    Promise.all([memories.list(), patientsApi.list()])
      .then(([allMems, patients]) => {
        setMems(allMems);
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

  async function deleteMemory(memoryId) {
    if (!window.confirm('Delete this memory?')) return;
    await memories.remove(memoryId);
    load();
  }

  const grouped = {};
  mems.forEach((m) => {
    (grouped[m.patient] = grouped[m.patient] || []).push(m);
  });
  const patientIds = Object.keys(grouped).map(Number);

  return (
    <div className="container">
      <div className="page-head">
        <h1>All memories</h1>
        <p className="muted">
          Every memory you added, across all your patients. The memory
          assistant answers from these.
        </p>
      </div>
      {error && <div className="error">{error}</div>}
      {loading ? (
        <p>Loading memories…</p>
      ) : mems.length === 0 ? (
        <div className="empty">
          No memories yet. Add them from a patient's page.
        </div>
      ) : (
        patientIds.map((pid) => (
          <div key={pid}>
            <div className="group-head">
              {patientNames[pid] || `Patient ${pid}`} ·{' '}
              <Link to={`/patients/${pid}`}>Open patient →</Link>
            </div>
            {grouped[pid].map((m) => (
              <div key={m.id} className="memory-item row">
                <div>
                  <strong>{m.title}</strong>
                  <div className="muted">{m.content}</div>
                </div>
                <button type="button" className="danger" onClick={() => deleteMemory(m.id)}>
                  Delete
                </button>
              </div>
            ))}
          </div>
        ))
      )}
    </div>
  );
}
