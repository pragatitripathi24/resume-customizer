import type { CustomizedResume, TechnicalSkills } from "@/lib/types";

const SKILL_LABELS: { key: keyof TechnicalSkills; label: string }[] = [
  { key: "frontend", label: "Frontend" },
  { key: "backend", label: "Backend" },
  { key: "databases", label: "Databases" },
  { key: "tools", label: "Tools" },
  { key: "other", label: "Other" },
];

export function skillGroups(skills: TechnicalSkills) {
  return SKILL_LABELS.map((item) => ({ label: item.label, values: skills[item.key] })).filter(
    (item) => item.values.length > 0,
  );
}

export function dateRange(start: string, end: string) {
  if (start && end) return `${start} – ${end}`;
  return start || end;
}

export function formatResumeText(resume: CustomizedResume): string {
  const lines: string[] = [];
  if (resume.contact.name) lines.push(resume.contact.name);
  const contact = [
    resume.contact.location,
    resume.contact.phone,
    resume.contact.email,
    resume.contact.linkedin,
    resume.contact.github,
    resume.contact.website,
  ].filter(Boolean);
  if (contact.length) lines.push(contact.join(" | "));

  if (resume.professional_summary) {
    lines.push("", "PROFESSIONAL SUMMARY", resume.professional_summary);
  }

  const groups = skillGroups(resume.technical_skills);
  if (groups.length) {
    lines.push("", "TECHNICAL SKILLS");
    for (const group of groups) {
      lines.push(`${group.label}: ${group.values.join(", ")}`);
    }
  }

  if (resume.work_experience.length) {
    lines.push("", "WORK EXPERIENCE");
    for (const job of resume.work_experience) {
      const title = [job.title, job.company].filter(Boolean).join(" — ");
      const meta = [dateRange(job.start_date, job.end_date), job.location].filter(Boolean).join(" | ");
      if (title) lines.push(title);
      if (meta) lines.push(meta);
      for (const bullet of job.bullets) lines.push(`• ${bullet}`);
      lines.push("");
    }
  }

  if (resume.projects.length) {
    lines.push("PROJECTS");
    for (const project of resume.projects) {
      if (project.name) lines.push(project.name);
      if (project.technologies.length) lines.push(project.technologies.join(", "));
      if (project.description) lines.push(project.description);
      for (const bullet of project.bullets) lines.push(`• ${bullet}`);
      lines.push("");
    }
  }

  if (resume.education.length) {
    lines.push("EDUCATION");
    for (const item of resume.education) {
      const degree = [item.degree, item.field].filter(Boolean).join(", ");
      const title = [degree, item.institution].filter(Boolean).join(" — ");
      if (title) lines.push(title);
      const meta = dateRange(item.start_date, item.end_date);
      if (meta) lines.push(meta);
      if (item.details) lines.push(item.details);
    }
  }

  if (resume.certifications.length) {
    lines.push("", "CERTIFICATIONS");
    for (const item of resume.certifications) {
      const label = [item.name, item.issuer].filter(Boolean).join(" — ");
      lines.push(`• ${item.date ? `${label} (${item.date})` : label}`);
    }
  }

  return lines.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

export function formatFileSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
