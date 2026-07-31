import { useEffect, useRef, useState } from 'react'
import { FilesetResolver, GestureRecognizer } from '@mediapipe/tasks-vision'
import { drawHand } from './drawHand.js'

const WASM_URL =
  'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21/wasm'
/** Official Google pretrained gesture model (not synthetic). */
const MODEL_URL =
  'https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task'

function prefersReducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

async function createRecognizer(vision, delegate) {
  return GestureRecognizer.createFromOptions(vision, {
    baseOptions: {
      modelAssetPath: MODEL_URL,
      delegate,
    },
    runningMode: 'VIDEO',
    numHands: 2,
    minHandDetectionConfidence: 0.5,
    minHandPresenceConfidence: 0.5,
    minTrackingConfidence: 0.5,
  })
}

/**
 * MediaPipe GestureRecognizer — pretrained closed-fist / open-palm / pointing /
 * thumbs / victory / ILY detection, plus 21 landmarks for overlay + fallback.
 */
export default function useGestureRecognizer({
  videoRef,
  canvasRef,
  enabled = true,
}) {
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState(null)
  const recognizerRef = useRef(null)
  const handsRef = useRef([])
  const gesturesRef = useRef([])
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
        let recognizer
        try {
          recognizer = await createRecognizer(vision, 'GPU')
        } catch {
          recognizer = await createRecognizer(vision, 'CPU')
        }
        if (cancelled) {
          recognizer.close()
          return
        }
        recognizerRef.current = recognizer
        processCanvasRef.current = document.createElement('canvas')
        setStatus('ready')
      } catch (err) {
        if (!cancelled) {
          setStatus('error')
          setError(err?.message || 'Failed to load gesture recognizer')
        }
      }
    }

    init()

    return () => {
      cancelled = true
      if (recognizerRef.current) {
        recognizerRef.current.close()
        recognizerRef.current = null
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
      const recognizer = recognizerRef.current
      const processCanvas = processCanvasRef.current

      if (
        video &&
        canvas &&
        processCanvas &&
        recognizer &&
        video.readyState >= 2 &&
        video.videoWidth > 0
      ) {
        const now = performance.now()
        if (now > lastTsRef.current) {
          lastTsRef.current = now

          const width = video.videoWidth
          const height = video.videoHeight

          if (processCanvas.width !== width || processCanvas.height !== height) {
            processCanvas.width = width
            processCanvas.height = height
          }

          // Selfie-mirror before inference so handedness matches UI overlay
          const pctx = processCanvas.getContext('2d')
          pctx.save()
          pctx.scale(-1, 1)
          pctx.drawImage(video, -width, 0, width, height)
          pctx.restore()

          const result = recognizer.recognizeForVideo(processCanvas, now)

          const handednessList = result.handedness || result.handednesses || []

          handsRef.current = (result.landmarks || []).map((landmarks, i) => {
            const raw = handednessList?.[i]?.[0]?.categoryName
            const handedness = raw === 'Left' ? 'Left' : 'Right'
            return {
              handedness,
              landmarks: landmarks.map((lm) => [lm.x, lm.y, lm.z ?? 0]),
            }
          })

          gesturesRef.current = (result.gestures || []).map((gestureList, i) => {
            const top = gestureList?.[0]
            const raw = handednessList?.[i]?.[0]?.categoryName
            const handedness = raw === 'Left' ? 'Left' : 'Right'
            const name = top?.categoryName || 'None'
            const score = typeof top?.score === 'number' ? top.score : 0
            return { handedness, name, score }
          })

          if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width
            canvas.height = height
          }

          const ctx = canvas.getContext('2d')
          ctx.clearRect(0, 0, width, height)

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
      gesturesRef.current = []
    }
  }, [enabled, status, videoRef, canvasRef])

  return { handsRef, gesturesRef, status, error }
}
