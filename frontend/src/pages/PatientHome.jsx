import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { patients as patientsApi } from '../api';

export default function PatientHome() {
  const { id } = useParams();
  const [patient, setPatient] = useState(null);

  useEffect(() => {
    patientsApi
      .get(id)
      .then(setPatient)
      .catch(() => setPatient(null));
  }, [id]);

  const firstName = patient?.user?.first_name || 'there';

  return (
    <div className="container narrow patient-home">
      <h1>Hello, {firstName} 👋</h1>
      <p style={{ fontSize: '1.2rem' }}>What would you like to do?</p>
      <div className="big-actions">
        <Link className="big-action ask" to={`/patient/${id}/ask`}>
          💬 Ask a Question
          <small>Ask about your family, memories and daily routine</small>
        </Link>
        <Link className="big-action who" to={`/patient/${id}/who-is-this`}>
          📷 Who Is This?
          <small>Take a photo to recognise a familiar person</small>
        </Link>
      </div>
    </div>
  );
}
