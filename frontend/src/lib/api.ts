import axios from "axios";

import type { CustomizationOptions, CustomizedResume, ParseResponse } from "@/lib/types";

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  timeout: 120000,
});

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) {
      return detail;
    }
    if (error.code === "ECONNABORTED") {
      return "The request timed out. Please try again.";
    }
    if (!error.response) {
      return "Cannot reach the server. Check that the backend is running.";
    }
  }
  return "Something went wrong. Please try again.";
}

export async function parseResume(file: File): Promise<ParseResponse> {
  const body = new FormData();
  body.append("file", file);
  const response = await api.post<ParseResponse>("/api/v1/resume/parse", body, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function customizeResume(input: {
  jobDescription: string;
  resumeText: string;
  options: CustomizationOptions;
  regenerate: boolean;
}): Promise<CustomizedResume> {
  const response = await api.post<CustomizedResume>("/api/v1/resume/customize", {
    job_description: input.jobDescription,
    resume_text: input.resumeText,
    options: input.options,
    regenerate: input.regenerate,
  });
  return response.data;
}

export async function downloadResume(kind: "pdf" | "docx", resume: CustomizedResume): Promise<Blob> {
  const response = await api.post(`/api/v1/resume/download/${kind}`, { resume }, { responseType: "blob" });
  return response.data;
}
