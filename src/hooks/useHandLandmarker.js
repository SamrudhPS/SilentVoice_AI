import { useEffect, useRef, useState } from 'react'
import { FilesetResolver, HandLandmarker } from '@mediapipe/tasks-vision'
import { drawHand } from './drawHand.js'

const WASM_URL =
  'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21/wasm'
const MODEL_URL =
  'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'

function prefersReducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/**
 * HandLandmarker (VIDEO, up to 2 hands). Detects on a selfie-mirrored
 * offscreen canvas so handedness matches training (record.py).
 */
export default function useHandLandmarker({ videoRef, canvasRef, enabled = true }) {
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState(null)
  const landmarkerRef = useRef(null)
  const handsRef = useRef([])
  const processCanvasRef = useRef(null)
  const rafRef = useRef(0)
  const lastTsRef = useRef(-1)

  useEffect(() => {
    let cancelled = false

    async function init() {
      setStatus('loading')
      setError(null)
      try {
        const vision = await FilesetResolver.forVisionTasks(WASM_URL)
        const landmarker = await HandLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: MODEL_URL,
            delegate: 'GPU',
          },
          runningMode: 'VIDEO',
          numHands: 2,
        })
        if (cancelled) {
          landmarker.close()
          return
        }
        landmarkerRef.current = landmarker
        processCanvasRef.current = document.createElement('canvas')
        setStatus('ready')
      } catch (err) {
        if (!cancelled) {
          setStatus('error')
          setError(err?.message || 'Failed to load hand tracker')
        }
      }
    }

    init()

    return () => {
      cancelled = true
      if (landmarkerRef.current) {
        landmarkerRef.current.close()
        landmarkerRef.current = null
      }
      processCanvasRef.current = null
    }
  }, [])

  useEffect(() => {
    if (!enabled || status !== 'ready') return undefined

    const reduceMotion = prefersReducedMotion()

    function tick() {
      const video = videoRef?.current
      const canvas = canvasRef?.current
      const landmarker = landmarkerRef.current
      const processCanvas = processCanvasRef.current

      if (
        video &&
        canvas &&
        processCanvas &&
        landmarker &&
        video.readyState >= 2 &&
        video.videoWidth > 0
      ) {
        const now = performance.now()
        // detectForVideo requires strictly increasing timestamps
        if (now > lastTsRef.current) {
          lastTsRef.current = now

          const width = video.videoWidth
          const height = video.videoHeight

          if (processCanvas.width !== width || processCanvas.height !== height) {
            processCanvas.width = width
            processCanvas.height = height
          }

          // Mirror into offscreen canvas before detect — matches training selfie-view
          const pctx = processCanvas.getContext('2d')
          pctx.save()
          pctx.scale(-1, 1)
          pctx.drawImage(video, -width, 0, width, height)
          pctx.restore()

          const result = landmarker.detectForVideo(processCanvas, now)

          handsRef.current = (result.landmarks || []).map((landmarks, i) => {
            const raw = result.handedness?.[i]?.[0]?.categoryName
            // MediaPipe occasionally returns Unknown — treat as Right for feature slots
            const handedness = raw === 'Left' ? 'Left' : 'Right'
            return {
              handedness,
              landmarks: landmarks.map((lm) => [lm.x, lm.y, lm.z ?? 0]),
            }
          })

          if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width
            canvas.height = height
          }

          const ctx = canvas.getContext('2d')
          ctx.clearRect(0, 0, width, height)

          // Overlay is NOT CSS-mirrored — landmarks are already in selfie space
          if (!reduceMotion) {
            ctx.shadowColor = 'rgba(94, 236, 192, 0.55)'
            ctx.shadowBlur = 8
          } else {
            ctx.shadowBlur = 0
          }

          for (const landmarks of result.landmarks || []) {
            drawHand(ctx, landmarks, width, height, reduceMotion)
          }
          ctx.shadowBlur = 0
        }
      }

      rafRef.current = requestAnimationFrame(tick)
    }

    rafRef.current = requestAnimationFrame(tick)

    return () => {
      cancelAnimationFrame(rafRef.current)
      const canvas = canvasRef?.current
      if (canvas) {
        const ctx = canvas.getContext('2d')
        ctx?.clearRect(0, 0, canvas.width, canvas.height)
      }
      handsRef.current = []
    }
  }, [enabled, status, videoRef, canvasRef])

  return { handsRef, status, error }
}
