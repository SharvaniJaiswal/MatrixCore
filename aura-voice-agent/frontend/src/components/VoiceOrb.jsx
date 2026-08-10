import './VoiceOrb.css'

export default function VoiceOrb({ status }) {
  const label = {
    idle: 'Ready',
    listening: 'Listening...',
    processing: 'Thinking...',
    speaking: 'Speaking...',
    interrupted: 'Updating...',
  }[status] || 'Ready'

  return (
    <div className="voice-orb-container">
      <div className={`voice-orb ${status}`}>
        <div className="orb-core" />
        <div className="orb-ring ring-1" />
        <div className="orb-ring ring-2" />
        <div className="orb-ring ring-3" />
      </div>
      <p className="orb-status">{label}</p>
    </div>
  )
}
