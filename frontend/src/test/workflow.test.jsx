import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import * as authService from "../services/authService.js";
import * as analysisService from "../services/analysisService.js";
import { setToken } from "../services/tokenStorage.js";
import { apiError, renderApp, student } from "./renderApp.jsx";

vi.mock("../services/authService.js");
vi.mock("../services/analysisService.js");
vi.mock("../services/api.js", async (orig) => ({ ...(await orig()), getHealth: () => Promise.resolve({ status: "ok" }) }));

const SAMPLE_ANALYSIS = {
  id: "ana-1",
  opportunity_id: "opp-1",
  opportunity_type: "internship",
  title: "Urgent Python Internship",
  company_name: null,
  application_url: null,
  source_channel: "text",
  analyzed_text: "Pay registration fee of Rs 2000 via UPI and contact on WhatsApp.",
  prediction: "Potentially Fraudulent",
  risk_score: 88,
  risk_level: "critical",
  confidence: 0.91,
  ml_prediction: "fraudulent",
  ml_fraud_probability: 0.72,
  ml_risk_score: 72,
  rule_risk_score: 64,
  model_version: "phase7-linear_svm-v1",
  model_provider: "linear_svm",
  suspicious_indicators: [
    { id: "fee_request", label: "Registration or upfront fee requested", category: "payment", severity: "critical", weight: 40, matched_text: "registration fee", reason: "Legitimate internships do not charge fees." },
  ],
  highlighted_segments: [{ text: "registration fee", reason: "Fee ask", severity: "critical" }],
  verification_checks: [{ name: "Payment & Fee Check", status: "fail", detail: "Detected upfront fee wording." }],
  verification_summary: {
    company: { status: "unavailable", detail: "No company name provided." },
    recruiter: { status: "suspicious", detail: "WhatsApp contact detected." },
    email: { status: "unavailable", detail: "No email found." },
    url: { status: "unavailable", detail: "No URL provided." },
  },
  positive_indicators: ["Structured check completed."],
  top_ml_features: [{ feature: "registration", contribution: 0.42, direction: "fraud" }],
  evidence: ["Registration or upfront fee requested"],
  explanation: "Classified as Potentially Fraudulent due to upfront fee request.",
  next_steps: ["Do not pay any registration fee."],
  is_saved: false,
  saved_report_id: null,
  analyzed_at: "2026-12-12T10:00:00Z",
};

beforeEach(() => {
  vi.resetAllMocks();
  setToken("tok-valid", false);
  authService.meRequest.mockResolvedValue(student);
});

describe("ScamShield end-to-end frontend workflows", () => {
  it("submits text analysis and renders real Results with Save Report", async () => {
    analysisService.analyzeTextRequest.mockResolvedValue(SAMPLE_ANALYSIS);
    analysisService.saveReportRequest.mockResolvedValue({ id: "rep-1", analysis_id: "ana-1", title: "Urgent Python Internship" });
    const user = userEvent.setup();
    renderApp("/analyze");

    const box = await screen.findByLabelText(/Opportunity description/i);
    await user.type(box, "Pay registration fee of Rs 2000 via UPI and contact on WhatsApp.");
    await user.click(screen.getByRole("button", { name: /Analyze opportunity/i }));

    expect(await screen.findByText("Potentially Fraudulent")).toBeInTheDocument();
    expect(screen.getByText("Positive Trust Indicators")).toBeInTheDocument();
    expect(screen.getByText("Top ML Classifier Signals")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Save report/i }));
    await waitFor(() => expect(analysisService.saveReportRequest).toHaveBeenCalledWith({ analysisId: "ana-1", title: "Urgent Python Internship" }));
  });

  it("loads History, filters items, and handles API error retry", async () => {
    analysisService.getHistoryRequest
      .mockRejectedValueOnce(apiError(503, "Database temporarily unavailable"))
      .mockResolvedValueOnce({
        items: [{ id: "ana-1", opportunity_id: "opp-1", title: "Urgent Python Internship", opportunity_type: "internship", prediction: "Potentially Fraudulent", risk_score: 88, risk_level: "critical", source_channel: "text", analyzed_at: "2026-12-12T10:00:00Z", is_saved: false }],
        total: 1,
        skip: 0,
        limit: 100,
      });

    const user = userEvent.setup();
    renderApp("/history");

    expect(await screen.findByText("Could not load history")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Try again/i }));
    expect(await screen.findAllByText("Urgent Python Internship")).not.toHaveLength(0);
  });

  it("renames and removes Saved Reports", async () => {
    analysisService.getSavedReportsRequest.mockResolvedValue({
      items: [{ id: "rep-1", analysis_id: "ana-1", title: "Old Report Name", opportunity_type: "internship", risk_score: 88, risk_level: "critical", prediction: "Potentially Fraudulent", created_at: "2026-12-12T10:00:00Z" }],
      total: 1,
      skip: 0,
      limit: 100,
    });
    analysisService.renameSavedReportRequest.mockResolvedValue({ id: "rep-1", title: "Updated Report Name" });
    analysisService.deleteSavedReportRequest.mockResolvedValue({ message: "Report deleted." });

    const user = userEvent.setup();
    renderApp("/saved");

    expect(await screen.findByText("Old Report Name")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Rename Old Report Name/i }));
    const input = await screen.findByLabelText("Report title");
    await user.clear(input);
    await user.type(input, "Updated Report Name");
    await user.click(screen.getByRole("button", { name: /Save title/i }));

    expect(await screen.findByText("Updated Report Name")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Remove Updated Report Name/i }));
    await user.click(await screen.findByRole("button", { name: /Remove report/i }));
    await waitFor(() => expect(analysisService.deleteSavedReportRequest).toHaveBeenCalledWith("rep-1"));
  });
});
