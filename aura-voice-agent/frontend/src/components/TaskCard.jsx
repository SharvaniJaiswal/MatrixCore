import './TaskCard.css'

export default function TaskCard({ task, updating }) {
  if (!task) {
    return (
      <div className="task-card empty">
        <h3>Current Task</h3>
        <p className="empty-msg">No active task yet</p>
      </div>
    )
  }

  const details = task.details || {}
  const status = task.status || 'unfinished'

  return (
    <div className={`task-card ${updating ? 'updating' : ''}`}>
      <h3>Current Task</h3>
      {updating && <div className="updating-badge">Updating memory...</div>}
      <div className="task-row">
        <span className="icon">🦷</span>
        <span className="task-name">{task.task || 'Task'}</span>
      </div>
      {details.date && (
        <div className="task-row">
          <span className="icon">📅</span>
          <span>{details.date}</span>
        </div>
      )}
      {details.time && (
        <div className="task-row">
          <span className="icon">🕔</span>
          <span>{details.time}</span>
        </div>
      )}
      <div className="task-row status-row">
        <span className={`status-badge ${status}`}>
          {status === 'unfinished' ? '🟢 Unfinished' : '✅ Completed'}
        </span>
      </div>
      {task.corrections?.length > 0 && (
        <div className="corrections">
          <span className="corr-label">Corrections:</span>
          {task.corrections.map((c, i) => (
            <span key={i} className="corr-item">{c}</span>
          ))}
        </div>
      )}
    </div>
  )
}
