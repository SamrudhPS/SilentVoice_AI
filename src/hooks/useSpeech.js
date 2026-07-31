import { useCallback, useEffect, useRef, useState } from 'react'

function getSpeechRecognition() {
  if (typeof window === 'undefined') return null
  return window.SpeechRecognition || window.webkitSpeechRecognition || null
}

function hasNativeBridge() {
  return typeof window !== 'undefined' && !!window.SignBridgeNative?.speak
}

/**
 * TTS + STT — prefers Flutter native bridge on Android WebView,
 * falls back to Web Speech API on desktop browsers.
 */
export default function useSpeech() {
  const utterRef = useRef(null)
  const recognitionRef = useRef(null)
  const listeningRef = useRef(false)
  const nativeListeningRef = useRef(false)

  const [supported, setSupported] = useState(false)
  const [listening, setListening] = useState(false)
  const [finalText, setFinalText] = useState('')
  const [interimText, setInterimText] = useState('')
  const [sttError, setSttError] = useState(null)
  const [ttsError, setTtsError] = useState(null)

  const speak = useCallback((text) => {
    if (!text) return
    setTtsError(null)

    // Native Flutter TTS (Android WebView)
    if (hasNativeBridge()) {
      try {
        window.SignBridgeNative.speak(String(text))
        return
      } catch (err) {
        setTtsError(err?.message || 'Native TTS failed')
      }
    }

    if (typeof window === 'undefined' || !window.speechSynthesis) {
      setTtsError('Text-to-speech is unavailable')
      return
    }

    try {
      window.speechSynthesis.cancel()
      const utter = new SpeechSynthesisUtterance(text)
      utter.rate = 1
      utter.pitch = 1
      utter.onerror = () => setTtsError('Speech synthesis failed')
      utterRef.current = utter
      window.speechSynthesis.speak(utter)
    } catch (err) {
      setTtsError(err?.message || 'Speech synthesis failed')
    }
  }, [])

  const stopSpeaking = useCallback(() => {
    if (hasNativeBridge() && window.SignBridgeNative.stopSpeaking) {
      try {
        window.SignBridgeNative.stopSpeaking()
      } catch {
        /* ignore */
      }
    }
    if (typeof window !== 'undefined' && window.speechSynthesis) {
      window.speechSynthesis.cancel()
    }
  }, [])

  // Wire native STT callbacks from Flutter
  useEffect(() => {
    if (typeof window === 'undefined') return undefined

    window.SignBridgeNative = window.SignBridgeNative || {}
    window.SignBridgeNative._onSpeechPartial = (text) => {
      setInterimText(String(text || ''))
    }
    window.SignBridgeNative._onSpeechFinal = (text) => {
      const piece = String(text || '').trim()
      if (!piece) return
      setFinalText((prev) => `${prev}${piece} `.replace(/\s+/g, ' '))
      setInterimText('')
    }
    window.SignBridgeNative._onSpeechError = (msg) => {
      setSttError(String(msg || 'Speech recognition error'))
      nativeListeningRef.current = false
      listeningRef.current = false
      setListening(false)
    }
    window.SignBridgeNative._onSpeechEnded = () => {
      if (!nativeListeningRef.current) {
        setListening(false)
        setInterimText('')
      }
    }

    const nativeReady = hasNativeBridge() || !!window.SignBridgeNative?.startListening
    const webReady = !!getSpeechRecognition()
    setSupported(nativeReady || webReady)

    return () => {
      if (window.SignBridgeNative) {
        delete window.SignBridgeNative._onSpeechPartial
        delete window.SignBridgeNative._onSpeechFinal
        delete window.SignBridgeNative._onSpeechError
        delete window.SignBridgeNative._onSpeechEnded
      }
    }
  }, [])

  useEffect(() => {
    if (hasNativeBridge() || window.SignBridgeNative?.startListening) {
      setSupported(true)
      return undefined
    }

    const SpeechRecognition = getSpeechRecognition()
    if (!SpeechRecognition) {
      setSupported(false)
      return undefined
    }

    setSupported(true)
    const recognition = new SpeechRecognition()
    recognition.continuous = true
    recognition.interimResults = true
    recognition.lang = 'en-US'

    recognition.onresult = (event) => {
      let interim = ''
      let finals = ''
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const piece = event.results[i][0]?.transcript || ''
        if (event.results[i].isFinal) {
          finals += `${piece} `
        } else {
          interim += piece
        }
      }
      if (finals) {
        setFinalText((prev) => `${prev}${finals}`.replace(/\s+/g, ' ').trim() + ' ')
      }
      setInterimText(interim)
    }

    recognition.onerror = (event) => {
      if (event.error === 'aborted' || event.error === 'no-speech') return
      setSttError(event.error || 'Speech recognition error')
      listeningRef.current = false
      setListening(false)
    }

    recognition.onend = () => {
      setInterimText('')
      if (listeningRef.current) {
        try {
          recognition.start()
        } catch {
          listeningRef.current = false
          setListening(false)
        }
      } else {
        setListening(false)
      }
    }

    recognitionRef.current = recognition

    return () => {
      listeningRef.current = false
      try {
        recognition.stop()
      } catch {
        /* already stopped */
      }
      recognitionRef.current = null
    }
  }, [])

  const startListening = useCallback(() => {
    setSttError(null)

    if (window.SignBridgeNative?.startListening) {
      nativeListeningRef.current = true
      listeningRef.current = true
      setListening(true)
      try {
        window.SignBridgeNative.startListening()
      } catch (err) {
        setSttError(err?.message || 'Could not start listening')
        nativeListeningRef.current = false
        listeningRef.current = false
        setListening(false)
      }
      return
    }

    const recognition = recognitionRef.current
    if (!recognition) {
      setSttError('Speech recognition is not available')
      return
    }
    listeningRef.current = true
    setListening(true)
    try {
      recognition.start()
    } catch {
      /* already started */
    }
  }, [])

  const stopListening = useCallback(() => {
    listeningRef.current = false
    nativeListeningRef.current = false
    setListening(false)
    setInterimText('')

    if (window.SignBridgeNative?.stopListening) {
      try {
        window.SignBridgeNative.stopListening()
      } catch {
        /* ignore */
      }
    }

    try {
      recognitionRef.current?.stop()
    } catch {
      /* already stopped */
    }
  }, [])

  const clearTranscript = useCallback(() => {
    setFinalText('')
    setInterimText('')
  }, [])

  return {
    speak,
    stopSpeaking,
    supported,
    listening,
    finalText,
    interimText,
    sttError,
    ttsError,
    startListening,
    stopListening,
    clearTranscript,
  }
}
