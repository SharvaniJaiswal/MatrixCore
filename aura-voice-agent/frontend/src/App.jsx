import { useCallback, useEffect, useRef, useState } from 'react'
import VoiceOrb from './components/VoiceOrb.jsx'
import Transcript from './components/Transcript.jsx'
import TaskCard from './components/TaskCard.jsx'
import { sendVoiceMessage, checkHealth } from './api.js'

const SpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition

export default function App() {
  const [connected, setConnected] = useState(false)
  const [orbStatus, setOrbStatus] = useState('idle')
  const [userText, setUserText] = useState('')
  const [auraText, setAuraText] = useState('')
  const [currentTask, setCurrentTask] = useState(null)
  const [memoryRetrieved, setMemoryRetrieved] = useState(false)
  const [isUpdating, setIsUpdating] = useState(false)
  const [error, setError] = useState(null)
  const [isListening, setIsListening] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)

  const audioRef = useRef(null)
  const recognitionRef = useRef(null)
  const abortRef = useRef(null)

  useEffect(() => {
    checkHealth()
      .then(setConnected)
      .catch(() => setConnected(false))
    const interval = setInterval(() => {
      checkHealth().then(setConnected).catch(() => setConnected(false))
    }, 10000)
    return () => clearInterval(interval)
  }, [])

  const stopAudio = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      audioRef.current = null
    }
    if (abortRef.current) {
      abortRef.current.abort()
      abortRef.current = null
    }
    setIsSpeaking(false)
  }, [])

  const playAudio = useCallback(
    (base64, mimeType) => {
      return new Promise((resolve, reject) => {
        stopAudio()
        const blob = base64ToBlob(base64, mimeType)
        const url = URL.createObjectURL(blob)
        const audio = new Audio(url)
        audioRef.current = audio
        setIsSpeaking(true)
        setOrbStatus('speaking')
        audio.onended = () => {
          URL.revokeObjectURL(url)
          setIsSpeaking(false)
          setOrbStatus('idle')
          audioRef.current = null
          resolve()
        }
        audio.onerror = () => {
          URL.revokeObjectURL(url)
          setIsSpeaking(false)
          setOrbStatus('idle')
          reject(new Error('Audio playback failed'))
        }
        audio.play().catch(reject)
      })
    },
    [stopAudio],
  )

  const handleTranscript = useCallback(
    async (text) => {
      if (!text.trim()) return

      setError(null)
      setUserText(text)
      setOrbStatus('processing')

      // Barge-in: stop AURA if user speaks while agent is talking
      if (isSpeaking) {
        stopAudio()
        setOrbStatus('interrupted')
        setIsUpdating(true)
      }

      const controller = new AbortController()
      abortRef.current = controller

      try {
        const result = await sendVoiceMessage(text)

        if (controller.signal.aborted) return

        setAuraText(result.response_text)
        setCurrentTask(result.current_task)
        setMemoryRetrieved(result.memory_retrieved)
        setIsUpdating(result.is_correction)

        if (result.is_correction) {
          setTimeout(() => setIsUpdating(false), 2000)
        }

        await playAudio(result.audio_base64, result.mime_type)
      } catch (err) {
        if (err.name !== 'AbortError') {
          setError(err.message)
          setOrbStatus('idle')
        }
      } finally {
        abortRef.current = null
        if (!isSpeaking) setOrbStatus('idle')
      }
    },
    [isSpeaking, stopAudio, playAudio],
  )

  const startListening = useCallback(() => {
    if (!SpeechRecognition) {
      setError('Speech recognition not supported. Use Chrome or Edge.')
      return
    }

    stopAudio()

    const recognition = new SpeechRecognition()
    recognition.continuous = false
    recognition.interimResults = false
    recognition.lang = 'en-US'

    recognition.onstart = () => {
      setIsListening(true)
      setOrbStatus('listening')
      setError(null)
    }

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript
      handleTranscript(transcript)
    }

    recognition.onerror = (event) => {
      setIsListening(false)
      setOrbStatus('idle')
      if (event.error !== 'aborted') {
        setError(`Mic error: ${event.error}`)
      }
    }

    recognition.onend = () => {
      setIsListening(false)
      if (orbStatus === 'listening') setOrbStatus('idle')
    }

    recognitionRef.current = recognition
    recognition.start()
  }, [handleTranscript, stopAudio, orbStatus])

  const handleTalkClick = () => {
    if (isListening) {
      recognitionRef.current?.stop()
      return
    }
    if (isSpeaking) {
      // Interrupt: stop speech and start listening
      stopAudio()
      setOrbStatus('interrupted')
      startListening()
      return
    }
    startListening()
  }

  return (
    <div className="app">
      <header className="header">
        <h1>AURA</h1>
        <p>Adaptive User Response Agent</p>
      </header>

      <div className="status-bar">
        <div className="status-pill">
          <span className={`status-dot ${connected ? 'connected' : ''}`} />
          {connected ? 'Backend connected' : 'Backend offline'}
        </div>
        {isListening && (
          <div className="status-pill">
            <span className="status-dot listening" />
            Mic active
          </div>
        )}
        {isSpeaking && (
          <div className="status-pill">
            <span className="status-dot speaking" />
            AURA speaking
          </div>
        )}
        {memoryRetrieved && (
          <div className="status-pill">
            <span className="status-dot memory" />
            Memory Retrieved ✓
          </div>
        )}
      </div>

      <main className="main">
        <VoiceOrb status={orbStatus} />
        <Transcript userText={userText} auraText={auraText} />
        <TaskCard task={currentTask} updating={isUpdating} />

        {error && <div className="error-banner">{error}</div>}

        <button
          className={`talk-btn ${isSpeaking ? 'interrupt' : ''}`}
          onClick={handleTalkClick}
          disabled={!connected && !isSpeaking}
        >
          {isListening ? '⏹ STOP' : isSpeaking ? '⚡ INTERRUPT' : '🎙️ TALK'}
        </button>
      </main>
    </div>
  )
}

function base64ToBlob(base64, mimeType) {
  const bytes = atob(base64)
  const arr = new Uint8Array(bytes.length)
  for (let i = 0; i < bytes.length; i++) arr[i] = bytes.charCodeAt(i)
  return new Blob([arr], { type: mimeType })
}
