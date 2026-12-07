"use client";

import {
  Copy,
  FileText,
  Loader2,
  RefreshCw,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { toast } from "sonner";

import { MatchScore, ResumePreview } from "@/components/resume-preview";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { customizeResume, downloadResume, getErrorMessage, parseResume } from "@/lib/api";
import { formatFileSize, formatResumeText } from "@/lib/format";
import { defaultOptions, type CustomizationOptions, type CustomizedResume, type ParseResponse } from "@/lib/types";

const MAX_BYTES = 10 * 1024 * 1024;
const MIN_JD = 80;

const OPTIONS: { key: keyof CustomizationOptions; label: string; hint: string }[] = [
  { key: "customize_summary", label: "Customize Summary", hint: "Rewrite the summary around this role." },
  { key: "optimize_skills", label: "Optimize Skills", hint: "Reorder skills you already have." },
  { key: "improve_experience", label: "Improve Experience Bullets", hint: "Sharpen wording without new facts." },
  { key: "optimize_ats_keywords", label: "Optimize ATS Keywords", hint: "Use supported job keywords naturally." },
];

export function Workspace() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [jobDescription, setJobDescription] = useState("");
  const [options, setOptions] = useState<CustomizationOptions>(defaultOptions);
  const [file, setFile] = useState<File | null>(null);
  const [parsed, setParsed] = useState<ParseResponse | null>(null);
  const [result, setResult] = useState<CustomizedResume | null>(null);
  const [parsing, setParsing] = useState(false);
  const [optimizing, setOptimizing] = useState(false);
  const [downloading, setDownloading] = useState<"pdf" | "docx" | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [jdError, setJdError] = useState("");
  const [fileError, setFileError] = useState("");

  const jdLength = jobDescription.trim().length;
  const canOptimize = Boolean(parsed) && jdLength >= MIN_JD && !parsing && !optimizing;

  const keywordGroups = useMemo(() => {
    if (!result) return [];
    return [
      { title: "Matched", items: result.keyword_analysis.matched_keywords, className: "border-emerald-200 bg-emerald-50 text-emerald-800" },
      { title: "Missing", items: result.keyword_analysis.missing_keywords, className: "border-rose-200 bg-rose-50 text-rose-800" },
      { title: "Suggested", items: result.keyword_analysis.suggested_keywords, className: "border-amber-200 bg-amber-50 text-amber-800" },
    ];
  }, [result]);

  async function acceptFile(next: File | null) {
    setFileError("");
    setResult(null);
    setParsed(null);
    if (!next) {
      setFile(null);
      return;
    }
    const extension = next.name.split(".").pop()?.toLowerCase();
    if (extension !== "pdf" && extension !== "docx") {
      setFile(null);
      setFileError("Only PDF and DOCX resumes are supported.");
      toast.error("Only PDF and DOCX resumes are supported.");
      return;
    }
    if (next.size > MAX_BYTES) {
      setFile(null);
      setFileError("File is too large. Maximum size is 10 MB.");
      toast.error("File is too large. Maximum size is 10 MB.");
      return;
    }
    if (next.size === 0) {
      setFile(null);
      setFileError("The uploaded file is empty.");
      toast.error("The uploaded file is empty.");
      return;
    }
    setFile(next);
    setParsing(true);
    try {
      const response = await parseResume(next);
      setParsed(response);
      toast.success("Resume text extracted.");
    } catch (error) {
      setFile(null);
      const message = getErrorMessage(error);
      setFileError(message);
      toast.error(message);
    } finally {
      setParsing(false);
    }
  }

  function validateJobDescription() {
    const text = jobDescription.trim();
    if (!text) {
      setJdError("Paste a job description before optimizing.");
      return false;
    }
    if (text.length < MIN_JD) {
      setJdError("Job description is too short. Paste the full description (at least 80 characters).");
      return false;
    }
    setJdError("");
    return true;
  }

  async function optimize(regenerate: boolean) {
    if (!validateJobDescription()) {
      toast.error("Add a complete job description first.");
      return;
    }
    if (!parsed) {
      setFileError("Upload a PDF or DOCX resume first.");
      toast.error("Upload a resume first.");
      return;
    }
    setOptimizing(true);
    try {
      const customized = await customizeResume({
        jobDescription,
        resumeText: parsed.text,
        options,
        regenerate,
      });
      setResult(customized);
      toast.success(regenerate ? "Another version is ready." : "Resume customized.");
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setOptimizing(false);
    }
  }

  async function download(kind: "pdf" | "docx") {
    if (!result) return;
    setDownloading(kind);
    try {
      const blob = await downloadResume(kind, result);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      const name = (result.contact.name || "resume").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      link.href = url;
      link.download = `${name || "resume"}-optimized.${kind}`;
      link.click();
      URL.revokeObjectURL(url);
      toast.success(`${kind.toUpperCase()} downloaded.`);
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setDownloading(null);
    }
  }

  async function copyText() {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(formatResumeText(result));
      toast.success("Resume text copied.");
    } catch {
      toast.error("Could not copy the resume text.");
    }
  }

  return (
    <div className="min-h-full">
      <header className="sticky top-0 z-20 border-b border-zinc-200/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex size-9 items-center justify-center rounded-lg bg-zinc-900 text-white">
              <FileText className="size-4" />
            </div>
            <div>
              <p className="text-sm font-semibold tracking-tight">ResumeAI</p>
              <p className="text-xs text-zinc-500">AI-powered Resume Optimization</p>
            </div>
          </div>
          <nav className="flex items-center gap-4 text-sm text-zinc-600">
            <a className="hover:text-zinc-950" href="#how-it-works">How it works</a>
            <a className="hidden hover:text-zinc-950 sm:inline" href="#features">Features</a>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
        <div className="max-w-2xl">
          <p className="text-xs font-medium uppercase tracking-[0.16em] text-zinc-500">Resume workspace</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-zinc-950 sm:text-4xl">
            Tailor your resume to the role.
          </h1>
          <p className="mt-3 text-sm leading-6 text-zinc-600 sm:text-base">
            Paste a job description, upload your resume, and get a factual rewrite aimed at that role. Nothing is invented.
          </p>
        </div>

        <div className="mt-8 grid items-start gap-6 lg:grid-cols-2">
          <Card>
            <CardContent className="space-y-6">
              <div>
                <div className="mb-2 flex items-center justify-between gap-3">
                  <Label htmlFor="job-description">Job description</Label>
                  <span className={jdLength > 0 && jdLength < MIN_JD ? "text-xs text-amber-700" : "text-xs text-zinc-500"}>
                    {jobDescription.length.toLocaleString()} / 20,000
                  </span>
                </div>
                <Textarea
                  id="job-description"
                  value={jobDescription}
                  maxLength={20000}
                  aria-invalid={Boolean(jdError)}
                  aria-describedby="jd-help"
                  placeholder="Paste the complete job description, including responsibilities and required skills."
                  onChange={(event) => {
                    setJobDescription(event.target.value);
                    if (jdError) setJdError("");
                  }}
                />
                <p id="jd-help" className={jdError ? "mt-2 text-xs text-rose-600" : "mt-2 text-xs text-zinc-500"}>
                  {jdError || "Use the full posting. Very short descriptions are rejected."}
                </p>
              </div>

              <div>
                <Label>Resume upload</Label>
                <button
                  type="button"
                  onClick={() => inputRef.current?.click()}
                  onDragOver={(event) => {
                    event.preventDefault();
                    setDragOver(true);
                  }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={(event) => {
                    event.preventDefault();
                    setDragOver(false);
                    void acceptFile(event.dataTransfer.files?.[0] ?? null);
                  }}
                  className={`mt-2 flex w-full flex-col items-center rounded-xl border border-dashed px-4 py-8 text-center transition-colors ${
                    dragOver ? "border-zinc-900 bg-zinc-50" : "border-zinc-300 bg-zinc-50/60 hover:bg-zinc-50"
                  }`}
                >
                  <Upload className="size-5 text-zinc-500" />
                  <span className="mt-3 text-sm font-medium text-zinc-900">Drop a PDF or DOCX here</span>
                  <span className="mt-1 text-xs text-zinc-500">or click to browse · 10 MB maximum</span>
                </button>
                <input
                  ref={inputRef}
                  type="file"
                  accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                  className="sr-only"
                  onChange={(event) => {
                    void acceptFile(event.target.files?.[0] ?? null);
                    event.target.value = "";
                  }}
                />
                {parsing ? <p className="mt-3 text-sm text-zinc-500">Reading the resume…</p> : null}
                {file && parsed ? (
                  <div className="mt-3 flex items-center justify-between gap-3 rounded-xl border border-zinc-200 px-3 py-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-zinc-900">{parsed.metadata.filename}</p>
                      <p className="text-xs text-zinc-500">
                        {formatFileSize(parsed.metadata.size_bytes)} · {parsed.metadata.detected_type.toUpperCase()} ·{" "}
                        {parsed.metadata.char_count.toLocaleString()} characters
                      </p>
                    </div>
                    <Button type="button" variant="ghost" size="icon" aria-label="Remove resume" onClick={() => void acceptFile(null)}>
                      <Trash2 className="size-4" />
                    </Button>
                  </div>
                ) : null}
                {fileError ? <p className="mt-2 text-xs text-rose-600">{fileError}</p> : null}
              </div>

              <fieldset>
                <legend className="text-sm font-medium text-zinc-900">Customization options</legend>
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  {OPTIONS.map((option) => (
                    <label key={option.key} className="flex cursor-pointer gap-3 rounded-xl border border-zinc-200 px-3 py-3 hover:bg-zinc-50">
                      <Checkbox
                        checked={options[option.key]}
                        onCheckedChange={(checked) =>
                          setOptions((current) => ({ ...current, [option.key]: checked === true }))
                        }
                        aria-label={option.label}
                      />
                      <span>
                        <span className="block text-sm font-medium text-zinc-900">{option.label}</span>
                        <span className="mt-1 block text-xs leading-5 text-zinc-500">{option.hint}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </fieldset>

              <Button type="button" className="w-full" disabled={!canOptimize} onClick={() => void optimize(false)}>
                {optimizing ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}
                Optimize My Resume
              </Button>
            </CardContent>
          </Card>

          <Card className="min-h-[640px]">
            <CardContent>
              {optimizing ? (
                <div className="space-y-4" aria-live="polite">
                  <Skeleton className="h-8 w-48" />
                  <Skeleton className="h-24 w-full" />
                  <Skeleton className="h-40 w-full" />
                  <Skeleton className="h-64 w-full" />
                </div>
              ) : null}

              {!optimizing && !result ? (
                <div className="flex min-h-[560px] flex-col items-center justify-center px-4 text-center">
                  <div className="flex size-12 items-center justify-center rounded-2xl bg-zinc-100 text-zinc-700">
                    <Sparkles className="size-5" />
                  </div>
                  <h2 className="mt-4 text-lg font-semibold text-zinc-950">Your customized resume will appear here</h2>
                  <p className="mt-2 max-w-sm text-sm leading-6 text-zinc-500">
                    After optimization you can review the rewrite, check keyword alignment, and download PDF or DOCX.
                  </p>
                </div>
              ) : null}

              {!optimizing && result ? (
                <div className="space-y-5">
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                    <MatchScore score={result.match_score} />
                    <div className="flex flex-wrap gap-2">
                      <Button type="button" size="sm" variant="secondary" disabled={downloading !== null} onClick={() => void download("pdf")}>
                        {downloading === "pdf" ? "Preparing…" : "Download PDF"}
                      </Button>
                      <Button type="button" size="sm" variant="secondary" disabled={downloading !== null} onClick={() => void download("docx")}>
                        {downloading === "docx" ? "Preparing…" : "Download DOCX"}
                      </Button>
                      <Button type="button" size="sm" variant="secondary" onClick={() => void copyText()}>
                        <Copy className="size-4" />
                        Copy
                      </Button>
                      <Button type="button" size="sm" variant="ghost" disabled={optimizing} onClick={() => void optimize(true)}>
                        <RefreshCw className="size-4" />
                        Generate Another Version
                      </Button>
                    </div>
                  </div>

                  <div className="grid gap-3 sm:grid-cols-3">
                    {keywordGroups.map((group) => (
                      <div key={group.title} className="rounded-xl border border-zinc-200 p-3">
                        <p className="text-xs font-semibold uppercase tracking-wide text-zinc-500">{group.title}</p>
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {group.items.length ? (
                            group.items.map((item) => (
                              <span key={item} className={`rounded-full border px-2 py-0.5 text-xs ${group.className}`}>
                                {item}
                              </span>
                            ))
                          ) : (
                            <span className="text-xs text-zinc-400">None</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>

                  {result.improvement_suggestions.length ? (
                    <div className="rounded-xl bg-zinc-50 px-4 py-3">
                      <p className="text-sm font-medium text-zinc-900">Improvement suggestions</p>
                      <ul className="mt-2 space-y-1">
                        {result.improvement_suggestions.map((suggestion) => (
                          <li key={suggestion} className="text-sm leading-6 text-zinc-600">
                            • {suggestion}
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}

                  <ResumePreview resume={result} />
                </div>
              ) : null}
            </CardContent>
          </Card>
        </div>

        <section id="how-it-works" className="mt-16 scroll-mt-20">
          <h2 className="text-xl font-semibold tracking-tight">How it works</h2>
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            {[
              ["1. Add the role", "Paste the full job description so the rewrite has real requirements to follow."],
              ["2. Upload your resume", "PDF and DOCX files are read on the server and are not stored."],
              ["3. Review and download", "Check the match notes, then export a clean PDF or editable DOCX."],
            ].map(([title, copy]) => (
              <div key={title} className="rounded-2xl border border-zinc-200 bg-white p-5">
                <p className="text-sm font-semibold text-zinc-950">{title}</p>
                <p className="mt-2 text-sm leading-6 text-zinc-600">{copy}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="features" className="mt-10 scroll-mt-20">
          <h2 className="text-xl font-semibold tracking-tight">Features</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {[
              "Section-by-section customization",
              "Estimated job-description match score",
              "Matched, missing, and suggested keywords",
              "PDF and DOCX downloads",
              "No invented employers, skills, or metrics",
              "Files stay in memory and are discarded",
            ].map((feature) => (
              <div key={feature} className="flex items-center gap-3 rounded-xl border border-zinc-200 bg-white px-4 py-3 text-sm text-zinc-700">
                <Badge>Included</Badge>
                {feature}
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
