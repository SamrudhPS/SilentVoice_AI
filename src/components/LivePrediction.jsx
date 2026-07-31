export default function LivePrediction({ word, confidencePct }) {
  return (
    <div
      aria-live="off"
      className="prediction-card"
    >
      <div className="prediction-head">
        <div>
          <p className="eyebrow">
            Live prediction
          </p>
          <p className="prediction-word">
            {word.replaceAll('_', ' ')}
          </p>
        </div>
        <p className="confidence-label">
          Confidence {confidencePct}%
        </p>
      </div>
      <div
        className="confidence-track"
        role="meter"
        aria-label="Prediction confidence"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={confidencePct}
      >
        <div
          className="confidence-fill"
          style={{ width: `${confidencePct}%` }}
        />
      </div>
    </div>
  )
}
