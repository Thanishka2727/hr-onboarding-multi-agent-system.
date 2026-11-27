import { useState } from "react";

const DOC_STATUS_CLASS = {
  Missing: "doc-status-pill doc-missing",
  Uploaded: "doc-status-pill doc-uploaded",
  Approved: "doc-status-pill doc-approved",
  Rejected: "doc-status-pill doc-rejected",
};

export default function DocumentsPanel({
  mode,
  employee,
  documents,
  isLoading,
  error,
  notice,
  uploadingDocType,
  reviewingDocId,
  onUploadDocument,
  onReviewDocument,
  onViewFile,
}) {
  const [rejectingDocId, setRejectingDocId] = useState(null);
  const [rejectComment, setRejectComment] = useState("");
  const [rejectFormError, setRejectFormError] = useState("");

  function handleFilePicked(documentType, event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    onUploadDocument(documentType, file);
  }

  function startReject(docId) {
    setRejectingDocId(docId);
    setRejectComment("");
    setRejectFormError("");
  }

  function cancelReject() {
    setRejectingDocId(null);
    setRejectComment("");
    setRejectFormError("");
  }

  async function submitReject(docId) {
    const trimmed = rejectComment.trim();
    if (!trimmed) {
      setRejectFormError("Please enter a rejection reason.");
      return;
    }
    setRejectFormError("");
    await onReviewDocument(docId, "Rejected", trimmed);
    setRejectingDocId(null);
    setRejectComment("");
  }

  const approvedCount = documents.filter((d) => d.status === "Approved").length;
  const isHrMode = mode === "hr";

  return (
    <section className="card">
      <div className="card-header table-header">
        <div>
          <h2>{isHrMode ? "Employee Documents" : "My Documents"}</h2>
          <p className="card-subtitle">
            {employee
              ? `${employee.employee_name} (${employee.employee_id}) • ${
                  employee.employee_type || "Fresher"
                } — ${approvedCount}/${documents.length} approved`
              : "Click 'Documents' next to an employee above to review their uploaded files."}
          </p>
        </div>
        {employee && documents.length > 0 && (
          <span className="count-badge">
            {approvedCount}/{documents.length} Approved
          </span>
        )}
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

      {!employee ? (
        <div className="empty-state">
          No employee selected. Click <strong>Documents</strong> next to any
          employee in the table above.
        </div>
      ) : isLoading ? (
        <div className="empty-state">Loading documents...</div>
      ) : (
        <div className="table-wrapper">
          <table className="employee-table task-table">
            <thead>
              <tr>
                <th>Document Type</th>
                <th>Status</th>
                <th>File</th>
                <th>Review Comment</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {documents.map((doc) => {
                const isUploading = uploadingDocType === doc.document_type;
                const isReviewing = reviewingDocId === doc.id;
                const isRejectingThis = rejectingDocId === doc.id;
                const hasFile = doc.id !== null && doc.status !== "Missing";

                return (
                  <tr key={doc.document_type}>
                    <td className="employee-name">{doc.document_type}</td>
                    <td>
                      <span
                        className={
                          DOC_STATUS_CLASS[doc.status] || "doc-status-pill"
                        }
                      >
                        {doc.status}
                      </span>
                    </td>
                    <td>
                      {hasFile ? (
                        <span className="sub-meta">{doc.original_filename}</span>
                      ) : (
                        <span className="sub-meta">Not uploaded</span>
                      )}
                    </td>
                    <td className="task-description">
                      {doc.review_comment ? (
                        <span className="rejection-comment">
                          {doc.review_comment}
                        </span>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      <div className="doc-actions-col">
                        <div className="row-actions">
                          {hasFile && (
                            <button
                              type="button"
                              className="btn-secondary btn-sm"
                              onClick={() => onViewFile(doc.id)}
                            >
                              View File
                            </button>
                          )}

                          {!isHrMode && (
                            <label className="btn-accent btn-sm file-upload-btn">
                              {isUploading
                                ? "Uploading..."
                                : hasFile
                                  ? "Re-upload"
                                  : "Upload"}
                              <input
                                type="file"
                                accept=".pdf,.png,.jpg,.jpeg"
                                disabled={isUploading}
                                onChange={(e) =>
                                  handleFilePicked(doc.document_type, e)
                                }
                                hidden
                              />
                            </label>
                          )}

                          {isHrMode && hasFile && (
                            <>
                              <button
                                type="button"
                                className="btn-complete btn-sm"
                                disabled={isReviewing || doc.status === "Approved"}
                                onClick={() =>
                                  onReviewDocument(doc.id, "Approved", "")
                                }
                              >
                                Approve
                              </button>
                              <button
                                type="button"
                                className="btn-reject btn-sm"
                                disabled={isReviewing}
                                onClick={() => startReject(doc.id)}
                              >
                                Reject
                              </button>
                            </>
                          )}
                        </div>

                        {isHrMode && isRejectingThis && (
                          <div className="reject-comment-box">
                            <input
                              type="text"
                              placeholder="Enter rejection reason..."
                              value={rejectComment}
                              onChange={(e) => setRejectComment(e.target.value)}
                              disabled={isReviewing}
                            />
                            {rejectFormError && (
                              <span className="field-error">
                                {rejectFormError}
                              </span>
                            )}
                            <div className="row-actions">
                              <button
                                type="button"
                                className="btn-reject btn-sm"
                                disabled={isReviewing}
                                onClick={() => submitReject(doc.id)}
                              >
                                {isReviewing ? "Saving..." : "Confirm Reject"}
                              </button>
                              <button
                                type="button"
                                className="btn-secondary btn-sm"
                                disabled={isReviewing}
                                onClick={cancelReject}
                              >
                                Cancel
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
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
