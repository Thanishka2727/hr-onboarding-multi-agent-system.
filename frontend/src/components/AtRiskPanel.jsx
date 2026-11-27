const RISK_CLASS = {
  High: "risk-badge risk-high",
  Medium: "risk-badge risk-medium",
  Low: "risk-badge risk-low",
};

export default function AtRiskPanel({
  risks,
  alerts,
  isLoading,
  isRunningCheck,
  error,
  checkNotice,
  onRunCheck,
}) {
  return (
    <section className="card">
      <div className="card-header table-header">
        <div>
          <h2>At Risk</h2>
          <p className="card-subtitle">
            Employees with pending tasks ordered by risk level before joining date.
          </p>
        </div>
        <button
          type="button"
          className="btn-accent btn-sm"
          disabled={isRunningCheck}
          onClick={onRunCheck}
        >
          {isRunningCheck ? "Running Check..." : "Run Check"}
        </button>
      </div>

      {checkNotice && (
        <div className="alert alert-success" role="status">
          {checkNotice}
        </div>
      )}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {isLoading ? (
        <div className="empty-state">Loading risk report...</div>
      ) : risks.length === 0 ? (
        <div className="empty-state">
          No employees currently have pending onboarding tasks.
        </div>
      ) : (
        <div className="table-wrapper">
          <table className="employee-table task-table">
            <thead>
              <tr>
                <th>Risk</th>
                <th>Employee</th>
                <th>Joining Date</th>
                <th>Days Left</th>
                <th>Pending Tasks</th>
              </tr>
            </thead>
            <tbody>
              {risks.map((item) => (
                <tr key={item.employee_id}>
                  <td>
                    <span className={RISK_CLASS[item.risk] || "risk-badge"}>
                      {item.risk}
                    </span>
                  </td>
                  <td>
                    <div className="employee-name">{item.employee_name}</div>
                    <div className="sub-meta">
                      {item.employee_id} • {item.department}
                    </div>
                  </td>
                  <td className="due-date-cell">{item.joining_date}</td>
                  <td>{item.days_left}</td>
                  <td>
                    <div className="pending-task-chips">
                      {item.pending_tasks.map((task, idx) => (
                        <span key={idx} className="pending-task-chip">
                          {task.task_title} ({task.assigned_department})
                        </span>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {alerts.length > 0 && (
        <div className="alerts-box">
          <h3>Stored High-Risk Alerts ({alerts.length})</h3>
          <ul className="alerts-list">
            {alerts.slice(0, 5).map((alert) => (
              <li key={alert.id}>
                <span className="risk-badge risk-high">{alert.risk}</span>{" "}
                <span>{alert.message}</span>
                <span className="sub-meta"> ({alert.created_at})</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
