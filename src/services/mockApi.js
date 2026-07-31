const SCRIPT = ['I', 'WANT', 'WATER', 'NEUTRAL']

let predictCalls = 0
let scriptIndex = 0

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function checkHealth() {
  await delay(120)
  // Mirror live /health shape; classes come from the server — UI must not hardcode them
  return {
    status: 'ok',
    classes: [
      'I',
      'WANT',
      'WATER',
      'HELP',
      'YES',
      'NO',
      'THANK_YOU',
      'STOP',
      'YOU',
      'NEUTRAL',
    ],
    model_loaded: true,
    mock: true,
  }
}

export async function predict(hands = []) {
  await delay(40)
  predictCalls += 1

  // Emit roughly every 25 calls to mimic a held sign at human pace
  const shouldEmit = predictCalls % 25 === 0
  const word = SCRIPT[scriptIndex % SCRIPT.length]
  const handCount = Array.isArray(hands) ? hands.length : 0

  if (shouldEmit) {
    scriptIndex += 1
    return {
      word,
      confidence: 0.88 + Math.random() * 0.1,
      emit: true,
      stable_word: word,
      hands_seen: handCount,
    }
  }

  return {
    word,
    confidence: 0.55 + Math.random() * 0.35,
    emit: false,
    stable_word: word,
    hands_seen: handCount,
  }
}

export async function buildSentence(glosses) {
  await delay(600)
  const joined = glosses.join(' ').toLowerCase().replaceAll('_', ' ')
  return {
    sentence: joined
      ? `I heard: ${joined}.`
      : 'No signs yet.',
  }
}

export async function describeScene(_imageBase64) {
  await delay(400)
  // Match live stub so Surroundings graceful path can be tested under mock too
  return { error: 'not implemented' }
}
