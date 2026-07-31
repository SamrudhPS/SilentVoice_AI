import { useRef, useState } from 'react'
import CameraFeed from './CameraFeed.jsx'
import { describeScene } from '../services/api.js'

/** Grab current video frame as JPEG base64 (no data: prefix). */
function frameToJpegBase64(video, quality = 0.8) {
  if (!video || video.videoWidth === 0) {
    throw new Error('Camera is not ready yet.')
  }

  const canvas = document.createElement('canvas')
  canvas.width = video.videoWidth
  canvas.height = video.videoHeight
  const ctx = canvas.getContext('2d')
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height)

  const dataUrl = canvas.toDataURL('image/jpeg', quality)
  return dataUrl.replace(/^data:image\/jpeg;base64,/, '')
}

export default function SurroundingsMode({ onDescription }) {
  const videoRef = useRef(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function handleCapture() {
    if (busy) return
    setBusy(true)
    setError(null)

    try {
      const imageBase64 = frameToJpegBase64(videoRef.current, 0.8)
      const result = await describeScene(imageBase64)

      if (!result?.description) {
        setError(result?.error || 'Groq could not describe the surroundings.')
        return
      }

      onDescription?.(result.description)
    } catch (err) {
      setError(err?.message || 'Could not describe the scene')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="feature-content feature-orange">
      <div className="feature-heading">
        <div>
          <p className="feature-kicker">AI-powered scene awareness</p>
          <h2>Vision Assistance</h2>
        </div>
      </div>
      <p className="feature-intro">
        Point the camera at your surroundings, then capture a clear description.
      </p>

      <CameraFeed active videoRef={videoRef} />

      {error && (
        <div
          role="alert"
          className="alert-card alert-error"
        >
          {error}
        </div>
      )}

      <button
        type="button"
        aria-label="Capture surroundings and describe aloud"
        disabled={busy}
        onClick={handleCapture}
        className="button-primary button-primary-orange"
      >
        <span>{busy ? 'Describing…' : 'Capture surroundings'}</span>
        <span aria-hidden="true">→</span>
      </button>
    </div>
  )
}
