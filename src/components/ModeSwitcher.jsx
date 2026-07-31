const MODES = [
  {
    id: 'sign',
    label: 'Sign Language Assistance',
    ariaLabel: 'Sign language assistance',
    description: 'Recognize sign language and convert it to text or speech.',
    tone: 'cyan',
    icon: (
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <path d="M20 43c-5-4-8-10-8-17V14c0-2 1-3 3-3s3 1 3 3v9-13c0-2 1-3 3-3s3 1 3 3v12-15c0-2 1-3 3-3s3 1 3 3v15-12c0-2 1-3 3-3s3 1 3 3v18l3-4c2-3 5-3 7-1l1 1-9 16c-3 5-7 8-13 8h-1" />
        <path d="M39 31h13c3 0 5 2 5 5v8c0 3-2 5-5 5h-7l-6 5v-5h-2c-2 0-4-1-5-3" />
        <path d="M44 38h8M44 42h5" />
      </svg>
    ),
  },
  {
    id: 'listen',
    label: 'Communication Bridge',
    ariaLabel: 'Communication bridge',
    description: 'Enable seamless two-way communication between people.',
    tone: 'green',
    icon: (
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <path d="M8 15h29v20H22L12 43v-8H8V15Z" />
        <path d="M27 30h29v20h-5v8l-10-8H27V30Z" />
        <circle cx="17" cy="25" r="1.5" />
        <circle cx="23" cy="25" r="1.5" />
        <circle cx="29" cy="25" r="1.5" />
        <circle cx="36" cy="40" r="1.5" />
        <circle cx="42" cy="40" r="1.5" />
        <circle cx="48" cy="40" r="1.5" />
      </svg>
    ),
  },
  {
    id: 'surroundings',
    label: 'Vision Assistance',
    ariaLabel: 'Vision assistance',
    description: 'Get AI-powered descriptions of your surroundings.',
    tone: 'orange',
    icon: (
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <path d="M4 32s10-16 28-16 28 16 28 16-10 16-28 16S4 32 4 32Z" />
        <circle cx="32" cy="32" r="9" />
        <circle cx="32" cy="32" r="3" />
      </svg>
    ),
  },
]

export default function ModeSwitcher({ mode, onChange }) {
  function selectMode(nextId) {
    onChange(nextId)
    // Move focus with roving tabindex so arrow keys stay on the active tab
    requestAnimationFrame(() => {
      document.getElementById(`tab-${nextId}`)?.focus()
    })
  }

  function handleKeyDown(event) {
    const index = MODES.findIndex((m) => m.id === mode)
    if (index < 0) return

    let next = index
    if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
      next = (index + 1) % MODES.length
    } else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
      next = (index - 1 + MODES.length) % MODES.length
    } else if (event.key === 'Home') {
      next = 0
    } else if (event.key === 'End') {
      next = MODES.length - 1
    } else {
      return
    }

    event.preventDefault()
    selectMode(MODES[next].id)
  }

  return (
    <div
      role="tablist"
      aria-label="App modes"
      className="mode-grid"
      onKeyDown={handleKeyDown}
    >
      {MODES.map((item) => {
        const selected = mode === item.id
        return (
          <button
            key={item.id}
            type="button"
            role="tab"
            id={`tab-${item.id}`}
            aria-label={item.ariaLabel}
            aria-selected={selected}
            aria-controls={`panel-${item.id}`}
            tabIndex={selected ? 0 : -1}
            onClick={() => selectMode(item.id)}
            className={`mode-card mode-card-${item.tone}${selected ? ' is-active' : ''}`}
          >
            <span className="mode-icon">{item.icon}</span>
            <span className="mode-title">{item.label}</span>
            <span className="mode-description">{item.description}</span>
            <span className="mode-arrow" aria-hidden="true">→</span>
          </button>
        )
      })}
    </div>
  )
}
