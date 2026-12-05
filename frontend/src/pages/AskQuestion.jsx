import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';

// The RAG memory-assistant endpoint (/api/ask/) is built in the next step.
// Until then this page collects the question and shows what it will answer
// from, so the patient flow is already demoable end to end.
export default function AskQuestion() {
  const { id } = useParams();
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [busy, setBusy] = useState(false);

  function ask(e) {
    e.preventDefault();
    if (!question.trim()) return;
    setBusy(true);
    setAnswer('');
    // Placeholder until POST /api/ask/ lands: echo the question back with a
    // clear note, instead of pretending to answer.
    setTimeout(() => {
      setAnswer(
        `You asked: "${question.trim()}". The memory assistant is being connected — soon it will answer from the memories your caretaker added for you.`,
      );
      setBusy(false);
    }, 600);
  }

  return (
    <div className="container narrow">
      <p>
        <Link to={`/patient/${id}/home`}>← Back</Link>
      </p>
      <h1>Ask a Question</h1>
      <p className="muted">
        Ask about your family, your memories, or your daily routine.
      </p>
      <div className="notice">
        The memory assistant (RAG) is being connected — answers will come from
        the memories your caretaker added.
      </div>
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
        <div className="answer" style={{ marginTop: '1.25rem' }}>
          {answer}
        </div>
      )}
    </div>
  );
}
