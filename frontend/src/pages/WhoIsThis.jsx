import { useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { apiJson } from '../api';

export default function WhoIsThis() {
  const { id } = useParams();
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [photo, setPhoto] = useState(null); // { url, blob }
  const [cameraOn, setCameraOn] = useState(false);
  const [match, setMatch] = useState(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function startCamera() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
        setCameraOn(true);
      }
    } catch {
      setMessage('Could not open the camera. You can upload a photo instead.');
    }
  }

  function stopCamera() {
    const stream = videoRef.current?.srcObject;
    stream?.getTracks().forEach((t) => t.stop());
    setCameraOn(false);
  }

  function takePhoto() {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas) return;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    canvas.toBlob((blob) => {
      if (blob) setPhoto({ url: URL.createObjectURL(blob), blob });
    }, 'image/jpeg');
    stopCamera();
  }

  function uploadPhoto(e) {
    const file = e.target.files?.[0];
    if (file) setPhoto({ url: URL.createObjectURL(file), blob: file });
  }

  async function identify() {
    if (!photo) return;
    setBusy(true);
    setMatch(null);
    setMessage('');
    setError('');
    try {
      const form = new FormData();
      form.append('patient_id', id);
      form.append('photo', photo.blob, 'photo.jpg');
      const data = await apiJson('/api/recognize/', {
        method: 'POST',
        body: form,
        isForm: true,
      });
      setMatch(data.match);
      setMessage(data.message);
    } catch (err) {
      setError(err.message || 'Face recognition failed. Please try again.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container narrow">
      <p>
        <Link to={`/patient/${id}/home`}>← Back</Link>
      </p>
      <h1>Who Is This?</h1>
      <p className="muted">Take a photo of the person in front of you.</p>
      {error && <div className="error">{error}</div>}

      {!photo && (
        <>
          <video ref={videoRef} className="camera" playsInline muted />
          <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
            {!cameraOn ? (
              <button type="button" onClick={startCamera}>
                📷 Open camera
              </button>
            ) : (
              <button type="button" className="green" onClick={takePhoto}>
                Take photo
              </button>
            )}
            <label className="btn secondary" style={{ cursor: 'pointer' }}>
              Upload a photo
              <input
                type="file"
                accept="image/*"
                onChange={uploadPhoto}
                style={{ display: 'none' }}
              />
            </label>
          </div>
        </>
      )}

      {photo && (
        <>
          <img src={photo.url} alt="Captured" className="preview" />
          <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
            <button type="button" className="green" onClick={identify} disabled={busy}>
              {busy ? 'Checking…' : 'Who is this?'}
            </button>
            <button
              type="button"
              className="secondary"
              onClick={() => {
                setPhoto(null);
                setMatch(null);
                setMessage('');
                setError('');
              }}
            >
              Retake
            </button>
          </div>
        </>
      )}

      <canvas ref={canvasRef} style={{ display: 'none' }} />
      {message && (
        <div className="answer" style={{ marginTop: '1.25rem' }}>
          {match ? (
            <>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>
                {match.name}
              </div>
              <div>{match.relationship}</div>
              {match.notes && <div className="muted">{match.notes}</div>}
            </>
          ) : (
            message
          )}
        </div>
      )}
    </div>
  );
}
