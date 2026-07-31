import { useEffect, useRef, useState } from 'react'

function permissionMessage(error) {
  if (!error) return 'Camera access was denied.'
  if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
    return 'Camera permission was denied. Allow camera access in your browser settings, then reload.'
  }
  if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
    return 'No camera was found on this device.'
  }
  if (error.name === 'NotReadableError' || error.name === 'TrackStartError') {
    return 'The camera is already in use by another application.'
  }
  return `Could not start the camera: ${error.message || error.name}`
}

export default function CameraFeed({
  active = true,
  videoRef: videoRefProp,
  canvasRef: canvasRefProp,
  children,
}) {
  const localVideoRef = useRef(null)
  const localCanvasRef = useRef(null)
  const videoRef = videoRefProp || localVideoRef
  const canvasRef = canvasRefProp || localCanvasRef
  const [error, setError] = useState(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    if (!active) return undefined

    let stream = null
    let cancelled = false

    async function start() {
      setError(null)
      setReady(false)

      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: true })
        if (cancelled) {
          stream.getTracks().forEach((track) => track.stop())
          return
        }

        const video = videoRef.current
        if (!video) return

        video.srcObject = stream
        await video.play()
        if (!cancelled) setReady(true)
      } catch (err) {
        if (!cancelled) setError(permissionMessage(err))
      }
    }

    start()

    return () => {
      cancelled = true
      setReady(false)
      if (stream) {
        stream.getTracks().forEach((track) => track.stop())
      }
      const video = videoRef.current
      if (video) video.srcObject = null
    }
  }, [active, videoRef])

  return (
    <div className="camera-wrap">
      {error ? (
        <div
          role="alert"
          className="alert-card alert-warning"
        >
          {error}
        </div>
      ) : (
        <div className="camera-frame">
          {/* Video CSS-mirrored for selfie view. Overlay is NOT — MediaPipe runs on a
              mirrored offscreen canvas, so landmark coords already match this view. */}
          <video
            ref={videoRef}
            className="camera-video"
            style={{ transform: 'scaleX(-1)' }}
            playsInline
            muted
            aria-label="Live camera feed"
          />
          <canvas
            ref={canvasRef}
            className="camera-canvas"
            aria-hidden="true"
          />
          {!ready && (
            <p className="camera-loading">
              Starting camera…
            </p>
          )}
          {children}
        </div>
      )}
    </div>
  )
}
