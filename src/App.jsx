import { useEffect, useState } from 'react'
import ModeSwitcher from './components/ModeSwitcher.jsx'
import CaptionBar from './components/CaptionBar.jsx'
import StatusPill from './components/StatusPill.jsx'
import SignMode from './components/SignMode.jsx'
import SurroundingsMode from './components/SurroundingsMode.jsx'
import ListenPanel from './components/ListenPanel.jsx'
import { checkHealth, isMockMode } from './services/api.js'
import useSpeech from './hooks/useSpeech.js'

export default function App() {
  const [mode, setMode] = useState('sign')
  const [caption, setCaption] = useState('')
  const [backendStatus, setBackendStatus] = useState('checking')
  const [classCount, setClassCount] = useState(0)
  const {
    speak,
    supported,
    listening,
    finalText,
    interimText,
    sttError,
    startListening,
    stopListening,
    clearTranscript,
  } = useSpeech()

  function handleOutput(text) {
    setCaption(text)
    speak(text)
  }

  function handleModeChange(next) {
    if (mode === 'listen' && next !== 'listen') stopListening()
    setMode(next)
  }

  useEffect(() => {
    if (mode === 'listen' && finalText.trim()) {
      setCaption(finalText.trim())
    }
  }, [finalText, mode])

  useEffect(() => {
    let cancelled = false
    let timer = 0

    async function run() {
      try {
        const data = await checkHealth()
        if (cancelled) return
        // Always take classes from /health — never hardcode the glossary in UI
        setClassCount(Array.isArray(data?.classes) ? data.classes.length : 0)
        if (isMockMode()) {
          setBackendStatus('mock')
        } else {
          setBackendStatus(data?.status === 'ok' ? 'connected' : 'error')
        }
      } catch {
        if (!cancelled) {
          setClassCount(0)
          setBackendStatus(isMockMode() ? 'mock' : 'error')
          // Keep trying so phone reconnects when laptop IP/backend comes back
          timer = window.setTimeout(run, 4000)
        }
      }
    }

    run()
    return () => {
      cancelled = true
      if (timer) window.clearTimeout(timer)
    }
  }, [])

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="app-header">
        <div className="header-inner">
          <span className="header-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M4 7h16M4 12h16M4 17h16" />
            </svg>
          </span>

          <div className="brand-lockup">
            <div className="brand-line">
              <svg className="brand-wave" viewBox="0 0 38 20" aria-hidden="true">
                <path d="M2 10h3m2-4v8m4-11v14m4-9v4m4-8v12m4-9v6m4-3h5" />
              </svg>
              <h1><span>Silent</span> Voice_AI</h1>
              <svg className="brand-wave brand-wave-right" viewBox="0 0 38 20" aria-hidden="true">
                <path d="M2 10h3m2-4v8m4-11v14m4-9v4m4-8v12m4-9v6m4-3h5" />
              </svg>
            </div>
            <p>Empowering Communication. Enabling Independence.</p>
          </div>

          <span className="header-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M12 8.7a3.3 3.3 0 1 0 0 6.6 3.3 3.3 0 0 0 0-6.6Z" />
              <path d="M19 13.2v-2.4l-2-.5a7 7 0 0 0-.7-1.6l1.1-1.8-1.7-1.7-1.8 1.1a7 7 0 0 0-1.6-.7l-.5-2H9.4l-.5 2a7 7 0 0 0-1.6.7L5.5 5.2 3.8 6.9l1.1 1.8a7 7 0 0 0-.7 1.6l-2 .5v2.4l2 .5a7 7 0 0 0 .7 1.6l-1.1 1.8 1.7 1.7 1.8-1.1a7 7 0 0 0 1.6.7l.5 2h2.4l.5-2a7 7 0 0 0 1.6-.7l1.8 1.1 1.7-1.7-1.1-1.8a7 7 0 0 0 .7-1.6l2-.5Z" />
            </svg>
          </span>
        </div>
        <div className="header-status">
          <StatusPill status={backendStatus} classCount={classCount} />
        </div>
      </header>

      <main
        id="main-content"
        tabIndex={-1}
        className="app-main"
      >
        <div className="welcome-copy">
          <h2>Hello!</h2>
          <p>How can we assist you today?</p>
        </div>

        <ModeSwitcher mode={mode} onChange={handleModeChange} />

        <section
          role="tabpanel"
          id={`panel-${mode}`}
          aria-labelledby={`tab-${mode}`}
          className="mode-panel"
        >
          {mode === 'sign' && <SignMode onSentence={handleOutput} />}
          {mode === 'surroundings' && (
            <SurroundingsMode onDescription={handleOutput} />
          )}
          {mode === 'listen' && (
            <ListenPanel
              supported={supported}
              listening={listening}
              finalText={finalText}
              interimText={interimText}
              error={sttError}
              onStart={startListening}
              onStop={stopListening}
              onClear={clearTranscript}
            />
          )}
        </section>

        <CaptionBar text={caption} onSpeak={speak} />
      </main>
    </div>
  )
}
