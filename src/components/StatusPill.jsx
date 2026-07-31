export default function StatusPill({ status, classCount }) {
  const baseLabel = {
    checking: 'Checking backend…',
    mock: 'Mock mode',
    connected: 'Connected',
    error: 'Backend offline',
  }[status]

  const label =
    (status === 'connected' || status === 'mock') &&
    typeof classCount === 'number' &&
    classCount > 0
      ? `${baseLabel} · ${classCount} classes`
      : baseLabel

  const tone = {
    checking: 'status-checking',
    mock: 'status-mock',
    connected: 'status-connected',
    error: 'status-error',
  }[status]

  const icon = {
    checking: '…',
    mock: '◐',
    connected: '●',
    error: '○',
  }[status]

  return (
    <p
      role="status"
      aria-live="polite"
      className={`status-pill ${tone}`}
    >
      <span aria-hidden="true">{icon}</span>
      <span>{label}</span>
    </p>
  )
}
