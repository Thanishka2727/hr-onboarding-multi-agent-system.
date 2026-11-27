export default function AuditLogPanel({ logs, isLoading, error }) {
  return (
    <section className="card">
      <div className="card-header table-header">
        <div>
          <h2>Audit Log</h2>
          <p className="card-subtitle">
            Last 20 recorded security and onboarding actions (newest first).
          </p>
        </div>
        <span className="count-badge">{logs.length} Entries</span>
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {isLoading ? (
        <div className="empty-state">Loading audit log...</div>
      ) : logs.length === 0 ? (
        <div className="empty-state">No audit events recorded yet.</div>
      ) : (
        <div className="table-wrapper">
          <table className="employee-table task-table">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>User</th>
                <th>Action</th>
                <th>Entity</th>
                <th>Entity ID</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((entry) => (
                <tr key={entry.id}>
                  <td className="due-date-cell">{entry.timestamp}</td>
                  <td>{entry.user_email || "—"}</td>
                  <td>
                    <span className="id-badge">{entry.action}</span>
                  </td>
                  <td>{entry.entity}</td>
                  <td>{entry.entity_id || "—"}</td>
                  <td className="task-description">{entry.details || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
