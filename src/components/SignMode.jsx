import { useEffect, useRef, useState } from 'react'
import CameraFeed from './CameraFeed.jsx'
import WordChips from './WordChips.jsx'
import LivePrediction from './LivePrediction.jsx'
import useGestureRecognizer from '../hooks/useGestureRecognizer.js'
import { buildSentence, predict, resetPredict } from '../services/api.js'

const PREDICT_INTERVAL_MS = 80

const GESTURE_HINTS = [
  'Fist → YES',
  'Open palm → STOP',
  'Point up → YOU',
  'Thumbs up → WANT',
  'Thumbs down → NO',
  'Victory (V) → HELP',
  'I-L-Y → THANK YOU',
  'Pinky up → I',
  '3 fingers (W) → WATER',
]

function formatGloss(word) {
  return String(word || '').replaceAll('_', ' ')
}

export default function SignMode({ onSentence }) {
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const lastPredictRef = useRef(0)
  const inFlightRef = useRef(false)
  const lastAcceptedRef = useRef(null)

  const [liveWord, setLiveWord] = useState('—')
  const [confidence, setConfidence] = useState(0)
  const [words, setWords] = useState([])
  const [building, setBuilding] = useState(false)
  const [buildError, setBuildError] = useState(null)

  const { handsRef, gesturesRef, status, error } = useGestureRecognizer({
    videoRef,
    canvasRef,
    enabled: true,
  })

  useEffect(() => {
    resetPredict()
    return () => {
      resetPredict()
    }
  }, [])

  useEffect(() => {
    if (status !== 'ready') return undefined

    let raf = 0
    let cancelled = false

    async function runPredict(now) {
      if (inFlightRef.current) return
      if (now - lastPredictRef.current < PREDICT_INTERVAL_MS) return

      lastPredictRef.current = now
      inFlightRef.current = true

      try {
        const result = await predict(handsRef.current ?? [], gesturesRef.current ?? [])
        if (cancelled) return

        setLiveWord(result.word || '—')
        setConfidence(typeof result.confidence === 'number' ? result.confidence : 0)

        if (result.emit && result.stable_word && result.stable_word !== 'NEUTRAL') {
          const next = result.stable_word
          if (lastAcceptedRef.current !== next) {
            lastAcceptedRef.current = next
            setWords((prev) => [...prev, next])
          }
        }

        if (result.word === 'NEUTRAL') {
          lastAcceptedRef.current = null
        }
      } catch {
        if (!cancelled) {
          setLiveWord('—')
          setConfidence(0)
        }
      } finally {
        inFlightRef.current = false
      }
    }

    function tick(now) {
      runPredict(now)
      raf = requestAnimationFrame(tick)
    }

    raf = requestAnimationFrame(tick)
    return () => {
      cancelled = true
      cancelAnimationFrame(raf)
    }
  }, [status, handsRef, gesturesRef])

  function handleClear() {
    setWords([])
    lastAcceptedRef.current = null
    resetPredict()
  }

  function handleBackspace() {
    setWords((prev) => prev.slice(0, -1))
    lastAcceptedRef.current = null
    resetPredict()
  }

  async function handleBuild() {
    if (words.length === 0 || building) return
    setBuilding(true)
    setBuildError(null)
    try {
      const result = await buildSentence(words)
      let sentence = (result?.sentence || '').trim()
      if (sentence && !/[.!?]$/.test(sentence)) sentence += '.'
      sentence = sentence.replace(/\s+/g, ' ')
      onSentence?.(sentence)
      setWords([])
      lastAcceptedRef.current = null
      resetPredict()
    } catch (err) {
      setBuildError(err?.message || 'Could not build sentence')
    } finally {
      setBuilding(false)
    }
  }

  const confidencePct = Math.round(Math.max(0, Math.min(1, confidence)) * 100)
  const preview = words.map(formatGloss).join(' ')

  return (
    <div className="feature-content">
      <div className="feature-heading">
        <div>
          <p className="feature-kicker">Real-time recognition</p>
          <h2>Sign Language Assistance</h2>
        </div>
        <p role="status" className={`recognizer-status status-${status}`}>
          <span aria-hidden="true" />
          {status === 'loading' && 'Loading gesture recognizer…'}
          {status === 'ready' && 'Ready — hold a pose'}
          {status === 'error' && 'Gesture recognizer unavailable'}
          {status === 'idle' && 'Preparing…'}
        </p>
      </div>

      <p className="gesture-hints">
        {GESTURE_HINTS.join(' · ')}
      </p>

      {(error || buildError) && (
        <div
          role="alert"
          className="alert-card alert-error"
        >
          {error || buildError}
        </div>
      )}

      <CameraFeed active videoRef={videoRef} canvasRef={canvasRef} />
      <LivePrediction word={liveWord} confidencePct={confidencePct} />
      <WordChips words={words} onClear={handleClear} onBackspace={handleBackspace} />

      {preview && (
        <p className="sentence-preview" aria-live="polite">
          Sentence draft: <span>{preview}</span>
        </p>
      )}

      <button
        type="button"
        aria-label="Build sentence from signed words"
        disabled={words.length === 0 || building}
        onClick={handleBuild}
        className="button-primary"
      >
        <span>{building ? 'Building…' : 'Build sentence'}</span>
        <span aria-hidden="true">→</span>
      </button>
    </div>
  )
}
