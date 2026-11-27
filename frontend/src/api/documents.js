import { fetchBlob, requestJson } from "./client";

export function fetchEmployeeDocuments(employeeId) {
  return requestJson(
    `/api/employees/${encodeURIComponent(employeeId)}/documents`,
    {},
    "Failed to load documents."
  );
}

export function uploadEmployeeDocument(employeeId, documentType, file) {
  const formData = new FormData();
  formData.append("document_type", documentType);
  formData.append("file", file);

  return requestJson(
    `/api/employees/${encodeURIComponent(employeeId)}/documents`,
    {
      method: "POST",
      body: formData,
    },
    "Failed to upload document."
  );
}

export function reviewEmployeeDocument(documentId, status, comment = "") {
  return requestJson(
    `/api/documents/${documentId}/review`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        status,
        comment: comment.trim() || null,
      }),
    },
    "Failed to review document."
  );
}

export async function openDocumentFile(documentId) {
  const blob = await fetchBlob(
    `/api/documents/${documentId}/file`,
    "Failed to open document file."
  );
  const url = URL.createObjectURL(blob);
  window.open(url, "_blank", "noopener,noreferrer");
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
