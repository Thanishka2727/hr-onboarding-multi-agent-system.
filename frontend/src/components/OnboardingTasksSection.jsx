function TaskTable({
  title,
  tasks,
  emptyText,
  allowEdit,
  editableDepartment,
  updatingTaskId,
  onMarkCompleted,
}) {
  return (
    <div className="task-group">
      <div className="task-group-header">
        <h3>{title}</h3>
        <span className="task-group-count">{tasks.length}</span>
      </div>

      {tasks.length === 0 ? (
        <p className="task-group-empty">{emptyText}</p>
      ) : (
        <div className="table-wrapper">
          <table className="employee-table task-table">
            <thead>
              <tr>
                <th>Task ID</th>
                <th>Task Title</th>
                <th>Description</th>
                <th>Assigned Department</th>
                <th>Due Date</th>
                <th>Status</th>
                {allowEdit && <th>Action</th>}
              </tr>
            </thead>
            <tbody>
              {tasks.map((task) => {
                const isPending = task.status === "Pending";
                const isUpdating = updatingTaskId === task.task_id;
                const canUpdateTask =
                  !editableDepartment ||
                  task.assigned_department === editableDepartment;

                return (
                  <tr key={task.task_id}>
                    <td>
                      <span className="id-badge">#{task.task_id}</span>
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
                    {allowEdit && (
                      <td>
                        {isPending ? (
                          canUpdateTask ? (
                            <button
                              type="button"
                              className="btn-complete btn-sm"
                              disabled={isUpdating}
                              onClick={() => onMarkCompleted(task.task_id)}
                            >
                              {isUpdating ? "Updating..." : "Mark as Completed"}
                            </button>
                          ) : (
                            <span className="waiting-label">
                              Waiting on {task.assigned_department}
                            </span>
                          )
                        ) : (
                          <span className="completed-note">Done</span>
                        )}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function OnboardingTasksSection({
  selectedEmployee,
  tasks,
  progress = null,
  allowEdit = true,
  editableDepartment = null,
  isLoading,
  error,
  notice,
  updatingTaskId,
  onMarkCompleted,
}) {
  const pendingTasks = tasks.filter((task) => task.status === "Pending");
  const completedTasks = tasks.filter((task) => task.status === "Completed");

  return (
    <section className="card">
      <div className="card-header table-header">
        <div>
          <h2>Onboarding Tasks</h2>
          <p className="card-subtitle">
            {selectedEmployee
              ? `Showing tasks for ${selectedEmployee.employee_name} (${selectedEmployee.employee_id}) • ${selectedEmployee.department} — ${selectedEmployee.job_role}`
              : "Select an employee or click 'Generate Onboarding Tasks' above to view their onboarding plan."}
          </p>
        </div>

        {selectedEmployee && (
          <div className="task-summary-pills">
            <span className="task-status-pill status-pending">
              Pending: {pendingTasks.length}
            </span>
            <span className="task-status-pill status-completed">
              Completed: {completedTasks.length}
            </span>
          </div>
        )}
      </div>

      {progress && (
        <div className="progress-panel" aria-label="Onboarding progress">
          <div className="progress-meta">
            <span>
              Checklist Progress:{" "}
              <strong>
                {progress.completed} / {progress.total}
              </strong>{" "}
              completed
            </span>
            <strong>{progress.percent}%</strong>
          </div>
          <div className="progress-track">
            <div
              className="progress-fill"
              style={{ width: `${Math.min(100, Math.max(0, progress.percent))}%` }}
            />
          </div>
        </div>
      )}

      {notice && (
        <div
          className={`alert ${
            notice.type === "warning"
              ? "alert-warning"
              : notice.type === "error"
                ? "alert-error"
                : "alert-success"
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

      {!selectedEmployee ? (
        <div className="empty-state">
          No employee selected. Click <strong>Generate Onboarding Tasks</strong> or{" "}
          <strong>View Tasks</strong> next to any registered employee above.
        </div>
      ) : isLoading ? (
        <div className="empty-state">Loading onboarding tasks...</div>
      ) : tasks.length === 0 ? (
        <div className="empty-state">
          No onboarding tasks generated yet for{" "}
          <strong>{selectedEmployee.employee_name}</strong>.
        </div>
      ) : (
        <div className="task-groups">
          <TaskTable
            title="Pending Tasks"
            tasks={pendingTasks}
            emptyText="All onboarding tasks have been completed."
            allowEdit={allowEdit}
            editableDepartment={editableDepartment}
            updatingTaskId={updatingTaskId}
            onMarkCompleted={onMarkCompleted}
          />
          <TaskTable
            title="Completed Tasks"
            tasks={completedTasks}
            emptyText="No tasks completed yet."
            allowEdit={allowEdit}
            editableDepartment={editableDepartment}
            updatingTaskId={updatingTaskId}
            onMarkCompleted={onMarkCompleted}
          />
        </div>
      )}
    </section>
  );
}
