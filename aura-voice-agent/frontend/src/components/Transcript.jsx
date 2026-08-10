import './Transcript.css'

export default function Transcript({ userText, auraText }) {
  return (
    <div className="transcript">
      {userText && (
        <div className="transcript-line user">
          <span className="label">You</span>
          <p>"{userText}"</p>
        </div>
      )}
      {auraText && (
        <div className="transcript-line aura">
          <span className="label">AURA</span>
          <p>"{auraText}"</p>
        </div>
      )}
      {!userText && !auraText && (
        <p className="transcript-placeholder">Tap TALK and speak your request...</p>
      )}
    </div>
  )
}
