import api from "./api.js";

export const analyzeTextRequest = ({ opportunityType, title, companyName, recruiterName, recruiterEmail, description, applicationUrl, sourceChannel = "text" }) =>
  api.post("/analyze", {
    opportunity_type: opportunityType,
    title: title ?? "",
    company_name: companyName ?? "",
    recruiter_name: recruiterName ?? "",
    recruiter_email: recruiterEmail ?? "",
    description,
    application_url: applicationUrl ?? "",
    source_channel: sourceChannel,
  }).then((r) => r.data);

export const analyzeUrlRequest = ({ opportunityType, url, title, companyName, recruiterName, recruiterEmail, description }) =>
  api.post("/analyze/url", {
    opportunity_type: opportunityType,
    url,
    title: title ?? "",
    company_name: companyName ?? "",
    recruiter_name: recruiterName ?? "",
    recruiter_email: recruiterEmail ?? "",
    description: description ?? "",
  }).then((r) => r.data);

export const analyzeUploadRequest = ({ file, opportunityType, title, companyName, extractedText, extractOnly = false }) => {
  const form = new FormData();
  form.append("file", file);
  form.append("opportunity_type", opportunityType ?? "job");
  if (title) form.append("title", title);
  if (companyName) form.append("company_name", companyName);
  if (extractedText) form.append("extracted_text", extractedText);
  form.append("extract_only", String(Boolean(extractOnly)));
  return api.post("/analyze/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  }).then((r) => r.data);
};

export const getDashboardRequest = () => api.get("/dashboard").then((r) => r.data);

export const getHistoryRequest = (params = {}) =>
  api.get("/history", { params }).then((r) => r.data);

export const getAnalysisDetailRequest = (id) =>
  api.get(`/history/${id}`).then((r) => r.data);

export const deleteHistoryRequest = (id) =>
  api.delete(`/history/${id}`).then((r) => r.data);

export const saveReportRequest = ({ analysisId, title, notes }) =>
  api.post("/reports", { analysis_id: analysisId, title, notes }).then((r) => r.data);

export const getSavedReportsRequest = (params = {}) =>
  api.get("/reports", { params }).then((r) => r.data);

export const deleteSavedReportRequest = (reportId) =>
  api.delete(`/reports/${reportId}`).then((r) => r.data);

export const renameSavedReportRequest = (reportId, { title, notes }) =>
  api.patch(`/reports/${reportId}`, { title, notes }).then((r) => r.data);

export const downloadSavedReportRequest = (reportId) =>
  api.get(`/reports/${reportId}/download`, { responseType: "text" }).then((r) => r.data);
