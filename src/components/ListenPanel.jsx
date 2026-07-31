export default function ListenPanel({
  supported,
  listening,
  finalText,
  interimText,
  error,
  onStart,
  onStop,
  onClear,
}) {
  if (!supported) {
    return (
      <div className="feature-content feature-green">
        <div className="feature-heading">
          <div>
            <p className="feature-kicker">Speech to text</p>
            <h2>Communication Bridge</h2>
          </div>
        </div>
        <div
          role="note"
          className="alert-card alert-note"
        >
          Speech recognition is not supported in this browser. Try Chrome or Edge
          on desktop to let a hearing partner speak while you read the words.
        </div>
      </div>
    )
  }

  return (
    <div className="feature-content feature-green">
      <div className="feature-heading">
        <div>
          <p className="feature-kicker">Speech to text</p>
          <h2>Communication Bridge</h2>
        </div>
        <p
          role="status"
          aria-live="polite"
          className={`recording-pill${listening ? ' is-recording' : ''}`}
        >
          <span aria-hidden="true">{listening ? '◉' : '○'}</span>
          <span>{listening ? 'Recording' : 'Idle'}</span>
        </p>
      </div>

      <p className="feature-intro">
        A hearing partner can speak here. You read the live transcript below.
      </p>

      {error && (
        <div
          role="alert"
          className="alert-card alert-error"
        >
          {error}
        </div>
      )}

      <div
        aria-live="polite"
        aria-atomic="false"
        className="transcript-card"
      >
        {!finalText && !interimText ? (
          <span className="empty-copy">Transcript will appear here…</span>
        ) : (
          <>
            <span className="transcript-final">{finalText}</span>
            <span className="transcript-interim">{interimText}</span>
          </>
        )}
      </div>

      <div className="panel-actions">
        <button
          type="button"
          aria-label={listening ? 'Stop listening' : 'Start listening'}
          aria-pressed={listening}
          onClick={listening ? onStop : onStart}
          className="button-primary button-primary-green"
        >
          {listening ? 'Stop' : 'Start'}
        </button>
        <button
          type="button"
          aria-label="Clear transcript"
          disabled={!finalText && !interimText}
          onClick={onClear}
          className="button-secondary"
        >
          Clear
        </button>
      </div>
    </div>
  )
}
