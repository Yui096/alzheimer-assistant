import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { apiJson } from '../api';

export default function AskQuestion() {
  const { id } = useParams();
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function ask(e) {
    e.preventDefault();
    if (!question.trim()) return;
    setBusy(true);
    setAnswer('');
    setSources([]);
    setError('');
    try {
      const data = await apiJson('/api/ask/', {
        method: 'POST',
        body: { patient_id: Number(id), question: question.trim() },
      });
      setAnswer(data.answer);
      setSources(data.sources || []);
    } catch (err) {
      setError(err.message || 'The memory assistant is unavailable right now.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container narrow">
      <p>
        <Link to={`/patient/${id}/home`}>← Back</Link>
      </p>
      <h1>Ask a Question</h1>
      <p className="muted">
        Ask about your family, your memories, or your daily routine. Answers
        come from the memories your caretaker added.
      </p>
      {error && <div className="error">{error}</div>}
      <form onSubmit={ask} className="ask-box">
        <label htmlFor="question">Your question</label>
        <textarea
          id="question"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Who is my son? When is my doctor's appointment?"
        />
        <button type="submit" disabled={busy || !question.trim()}>
          {busy ? 'Thinking…' : 'Ask'}
        </button>
      </form>
      {answer && (
        <div style={{ marginTop: '1.25rem' }}>
          <div className="answer">
            <div className="answer-label">From your memories</div>
            {answer}
          </div>
          {sources.length > 0 && (
            <p className="sources">Answered from: {sources.join(', ')}</p>
          )}
        </div>
      )}
    </div>
  );
}
