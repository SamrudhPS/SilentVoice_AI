export default function WordChips({ words, onClear, onBackspace }) {
  return (
    <div className="word-buffer">
      <div className="word-chip-list" aria-label="Signed word buffer">
        {words.length === 0 ? (
          <p className="empty-copy">No words yet — hold a sign.</p>
        ) : (
          words.map((word, index) => (
            <span
              key={`${word}-${index}`}
              className="word-chip"
            >
              {word.replaceAll('_', ' ')}
            </span>
          ))
        )}
      </div>
      <div className="buffer-actions">
        <button
          type="button"
          aria-label="Delete last signed word"
          disabled={words.length === 0}
          onClick={onBackspace}
          className="button-secondary"
        >
          Delete
        </button>
        <button
          type="button"
          aria-label="Clear signed words"
          disabled={words.length === 0}
          onClick={onClear}
          className="button-secondary"
        >
          Clear
        </button>
      </div>
    </div>
  )
}
