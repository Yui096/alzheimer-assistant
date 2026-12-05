import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { API_URL, knownPeople, memories, patients as patientsApi } from '../api';

export default function PatientDetail() {
  const { id } = useParams();
  const [patient, setPatient] = useState(null);
  const [people, setPeople] = useState([]);
  const [mems, setMems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [personForm, setPersonForm] = useState({
    name: '',
    relationship: '',
    notes: '',
    photo: null,
  });
  const [personError, setPersonError] = useState('');
  const [personWarning, setPersonWarning] = useState('');
  const [memoryForm, setMemoryForm] = useState({ title: '', content: '' });
  const [memoryError, setMemoryError] = useState('');

  function load() {
    setLoading(true);
    Promise.all([
      patientsApi.get(id),
      knownPeople.list(),
      memories.list(),
    ])
      .then(([p, allPeople, allMems]) => {
        setPatient(p);
        setPeople(allPeople.filter((x) => x.patient === Number(id)));
        setMems(allMems.filter((x) => x.patient === Number(id)));
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(load, [id]);

  async function addPerson(e) {
    e.preventDefault();
    setPersonError('');
    setPersonWarning('');
    const data = new FormData();
    data.append('patient', id);
    data.append('name', personForm.name);
    data.append('relationship', personForm.relationship);
    data.append('notes', personForm.notes);
    if (personForm.photo) data.append('photo', personForm.photo);
    try {
      const created = await knownPeople.create(data);
      // The backend still adds the person if the photo storage (S3)
      // is down, and says so in photo_warning — show it, don't hide it.
      if (created?.photo_warning) setPersonWarning(created.photo_warning);
      setPersonForm({ name: '', relationship: '', notes: '', photo: null });
      e.target.reset();
      load();
    } catch (err) {
      setPersonError(err.message || 'Could not add this person.');
    }
  }

  async function addMemory(e) {
    e.preventDefault();
    setMemoryError('');
    try {
      await memories.create({
        patient: Number(id),
        title: memoryForm.title,
        content: memoryForm.content,
        source_type: 'TEXT',
      });
      setMemoryForm({ title: '', content: '' });
      load();
    } catch (err) {
      setMemoryError(err.message || 'Could not add this memory.');
    }
  }

  async function deletePerson(personId) {
    if (!window.confirm('Remove this person?')) return;
    await knownPeople.remove(personId);
    load();
  }

  async function deleteMemory(memoryId) {
    if (!window.confirm('Delete this memory?')) return;
    await memories.remove(memoryId);
    load();
  }

  if (loading) return <div className="container">Loading…</div>;
  if (error) return <div className="container"><div className="error">{error}</div></div>;
  if (!patient) return <div className="container">Patient not found.</div>;

  const name = `${patient.user.first_name || patient.user.username} ${patient.user.last_name || ''}`.trim();

  return (
    <div className="container">
      <p>
        <Link to="/dashboard" className="back-link">← Back to dashboard</Link>
      </p>
      <div className="page-head">
        <div className="person" style={{ alignItems: 'center' }}>
          <span className="avatar" style={{ width: 72, height: 72, fontSize: '1.9rem' }}>
            {name.charAt(0)}
          </span>
          <div>
            <h1 style={{ marginBottom: '0.15rem' }}>{name}</h1>
            <p className="muted" style={{ marginBottom: 0 }}>
              @{patient.user.username} · {patient.user.email}
              {patient.date_of_birth ? ` · Born ${patient.date_of_birth}` : ''}
            </p>
          </div>
        </div>
        {patient.notes && <p style={{ marginTop: '0.75rem' }}>{patient.notes}</p>}
        <p>
          <Link className="btn secondary" to={`/patient/${id}/home`}>
            Open patient view
          </Link>
        </p>
      </div>

      <div className="card">
        <h2>Known people {people.length > 0 && `(${people.length})`}</h2>
        <p className="muted">
          Family and friends the patient should recognise. Photos are used by
          face recognition ("Who Is This?").
        </p>
        {people.length === 0 && (
          <div className="empty">No known people added yet.</div>
        )}
        <div className="grid">
          {people.map((p) => (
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
              </div>
              <button type="button" className="danger" onClick={() => deletePerson(p.id)}>
                Remove
              </button>
            </div>
          ))}
        </div>
        <form onSubmit={addPerson} style={{ marginTop: '1rem' }}>
          {personError && <div className="error">{personError}</div>}
          {personWarning && (
            <div className="error" style={{ borderColor: '#b45309', color: '#92400e', background: '#fef3c7' }}>
              {personWarning}
            </div>
          )}
          <label htmlFor="person-name">Name</label>
          <input
            id="person-name"
            value={personForm.name}
            onChange={(e) => setPersonForm({ ...personForm, name: e.target.value })}
            required
          />
          <label htmlFor="relationship">Relationship</label>
          <input
            id="relationship"
            value={personForm.relationship}
            onChange={(e) => setPersonForm({ ...personForm, relationship: e.target.value })}
            placeholder="Son, daughter, friend…"
            required
          />
          <label htmlFor="notes">Notes</label>
          <input
            id="notes"
            value={personForm.notes}
            onChange={(e) => setPersonForm({ ...personForm, notes: e.target.value })}
          />
          <label htmlFor="photo">Photo</label>
          <input
            id="photo"
            type="file"
            accept="image/*"
            onChange={(e) =>
              setPersonForm({ ...personForm, photo: e.target.files?.[0] || null })
            }
          />
          <button type="submit" className="green">Add person</button>
        </form>
      </div>

      <div className="card">
        <h2>Memories {mems.length > 0 && `(${mems.length})`}</h2>
        <p className="muted">
          Stories, facts and routines the memory assistant will answer from.
        </p>
        {mems.length === 0 && (
          <div className="empty">No memories added yet.</div>
        )}
        {mems.map((m) => (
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
        <form onSubmit={addMemory} style={{ marginTop: '1rem' }}>
          {memoryError && <div className="error">{memoryError}</div>}
          <label htmlFor="memory-title">Title</label>
          <input
            id="memory-title"
            value={memoryForm.title}
            onChange={(e) => setMemoryForm({ ...memoryForm, title: e.target.value })}
            required
          />
          <label htmlFor="memory-content">Details</label>
          <textarea
            id="memory-content"
            rows={3}
            value={memoryForm.content}
            onChange={(e) => setMemoryForm({ ...memoryForm, content: e.target.value })}
          />
          <button type="submit" className="green">Add memory</button>
        </form>
      </div>
    </div>
  );
}
