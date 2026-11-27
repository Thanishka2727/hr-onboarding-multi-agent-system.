export default function DepartmentTasksPanel({
  title,
  subtitle,
  tasks,
  isLoading,
  error,
  notice,
  updatingTaskId,
  onMarkCompleted,
}) {
  const pendingCount = tasks.filter((t) => t.status === "Pending").length;
  const completedCount = tasks.filter((t) => t.status === "Completed").length;

  return (
    <section className="card">
      <div className="card-header table-header">
        <div>
          <h2>{title}</h2>
          <p className="card-subtitle">{subtitle}</p>
        </div>
        <div className="task-summary-pills">
          <span className="task-status-pill status-pending">
            Pending: {pendingCount}
          </span>
          <span className="task-status-pill status-completed">
            Completed: {completedCount}
          </span>
        </div>
      </div>

      {notice && (
        <div
          className={`alert ${
            notice.type === "error" ? "alert-error" : "alert-success"
          }`}
          role="status"
        >
          {notice.text}
        </div>
      )}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {isLoading ? (
        <div className="empty-state">Loading department tasks...</div>
      ) : tasks.length === 0 ? (
        <div className="empty-state">
          No onboarding tasks assigned to your department(s) yet.
        </div>
      ) : (
        <div className="table-wrapper">
          <table className="employee-table task-table">
            <thead>
              <tr>
                <th>Task ID</th>
                <th>Employee</th>
                <th>Task Title</th>
                <th>Description</th>
                <th>Department</th>
                <th>Due Date</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {tasks.map((task) => {
                const isPending = task.status === "Pending";
                const isUpdating = updatingTaskId === task.task_id;

                return (
                  <tr key={task.task_id}>
                    <td>
                      <span className="id-badge">#{task.task_id}</span>
                    </td>
                    <td>
                      <div className="employee-name">{task.employee_name}</div>
                      <div className="sub-meta">{task.employee_id}</div>
                    </td>
                    <td className="employee-name">{task.task_title}</td>
                    <td className="task-description">{task.description}</td>
                    <td>
                      <span className="dept-pill">{task.assigned_department}</span>
                    </td>
                    <td className="due-date-cell">{task.due_date}</td>
                    <td>
                      <span
                        className={`task-status-pill ${
                          isPending ? "status-pending" : "status-completed"
                        }`}
                      >
                        {task.status}
                      </span>
                    </td>
                    <td>
                      {isPending ? (
                        <button
                          type="button"
                          className="btn-complete btn-sm"
                          disabled={isUpdating}
                          onClick={() => onMarkCompleted(task.task_id)}
                        >
                          {isUpdating ? "Updating..." : "Mark as Completed"}
                        </button>
                      ) : (
                        <span className="completed-note">Done</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
