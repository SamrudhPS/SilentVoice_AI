export default function CaptionBar({ text = '', onSpeak }) {
  const hasText = Boolean(text)

  return (
    <section
      aria-label="Caption output"
      className="caption-card"
    >
      <div className="caption-inner">
        <span className="caption-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <path d="M5 9v6M9 6v12M13 4v16M17 7v10M21 10v4" />
          </svg>
        </span>
        <p
          aria-live="polite"
          aria-atomic="true"
          className="caption-text"
        >
          {hasText ? text : 'Captions will appear here.'}
        </p>
        <button
          type="button"
          aria-label="Replay caption aloud"
          disabled={!hasText || !onSpeak}
          onClick={() => onSpeak?.(text)}
          className="button-orange"
        >
          Replay
        </button>
      </div>
    </section>
  )
}
