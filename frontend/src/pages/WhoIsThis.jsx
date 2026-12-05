import { useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';

// The face-recognition endpoint (POST /api/recognize/) is built in the next
// step. This page already handles camera capture and photo upload, so it
// only needs the endpoint wired in.
export default function WhoIsThis() {
  const { id } = useParams();
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [photo, setPhoto] = useState(null);
  const [cameraOn, setCameraOn] = useState(false);
  const [result, setResult] = useState('');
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
      setResult('Could not open the camera. You can upload a photo instead.');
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
      if (blob) setPhoto(URL.createObjectURL(blob));
    }, 'image/jpeg');
    stopCamera();
  }

  function uploadPhoto(e) {
    const file = e.target.files?.[0];
    if (file) setPhoto(URL.createObjectURL(file));
  }

  function identify() {
    if (!photo) return;
    setBusy(true);
    setResult('');
    // Placeholder until POST /api/recognize/ lands.
    setTimeout(() => {
      setResult(
        'Face recognition is being connected — soon this photo will be matched against the people your caretaker added, and you will see their name and relationship here.',
      );
      setBusy(false);
    }, 600);
  }

  return (
    <div className="container narrow">
      <p>
        <Link to={`/patient/${id}/home`}>← Back</Link>
      </p>
      <h1>Who Is This?</h1>
      <p className="muted">Take a photo of the person in front of you.</p>
      <div className="notice">
        Face recognition is being connected — it will match against the known
        people your caretaker added.
      </div>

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
          <img src={photo} alt="Captured" className="preview" />
          <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
            <button type="button" className="green" onClick={identify} disabled={busy}>
              {busy ? 'Checking…' : 'Who is this?'}
            </button>
            <button
              type="button"
              className="secondary"
              onClick={() => {
                setPhoto(null);
                setResult('');
              }}
            >
              Retake
            </button>
          </div>
        </>
      )}

      <canvas ref={canvasRef} style={{ display: 'none' }} />
      {result && (
        <div className="answer" style={{ marginTop: '1.25rem' }}>
          {result}
        </div>
      )}
    </div>
  );
}
