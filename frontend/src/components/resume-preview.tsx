import { FileText } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { dateRange, skillGroups } from "@/lib/format";
import type { CustomizedResume } from "@/lib/types";

export function MatchScore({ score }: { score: number }) {
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.max(0, Math.min(100, score)) / 100) * circumference;

  return (
    <div className="flex items-center gap-3">
      <svg width="88" height="88" viewBox="0 0 88 88" aria-hidden="true">
        <circle cx="44" cy="44" r={radius} fill="none" stroke="#e4e4e7" strokeWidth="8" />
        <circle
          cx="44"
          cy="44"
          r={radius}
          fill="none"
          stroke="#18181b"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 44 44)"
        />
        <text x="44" y="49" textAnchor="middle" className="fill-zinc-900 text-[18px] font-semibold">
          {score}
        </text>
      </svg>
      <div>
        <p className="text-sm font-medium text-zinc-900">Estimated JD match</p>
        <p className="mt-1 max-w-xs text-xs leading-5 text-zinc-500">
          Based on verified skill and keyword overlap. This is not an official ATS score.
        </p>
      </div>
    </div>
  );
}

export function ResumePreview({ resume }: { resume: CustomizedResume }) {
  const contact = [
    resume.contact.location,
    resume.contact.phone,
    resume.contact.email,
    resume.contact.linkedin,
    resume.contact.github,
    resume.contact.website,
  ].filter(Boolean);
  const skills = skillGroups(resume.technical_skills);

  return (
    <article className="rounded-xl border border-zinc-200 bg-white px-6 py-7 shadow-sm sm:px-8">
      {resume.contact.name ? (
        <h2 className="text-2xl font-semibold tracking-tight text-zinc-950">{resume.contact.name}</h2>
      ) : null}
      {contact.length ? <p className="mt-1 text-xs leading-5 text-zinc-500">{contact.join("  ·  ")}</p> : null}

      {resume.professional_summary ? (
        <section className="mt-6">
          <h3 className="border-b border-zinc-200 pb-1 text-xs font-semibold tracking-[0.14em] text-zinc-500">
            PROFESSIONAL SUMMARY
          </h3>
          <p className="mt-3 text-sm leading-6 text-zinc-800">{resume.professional_summary}</p>
        </section>
      ) : null}

      {skills.length ? (
        <section className="mt-6">
          <h3 className="border-b border-zinc-200 pb-1 text-xs font-semibold tracking-[0.14em] text-zinc-500">
            TECHNICAL SKILLS
          </h3>
          <dl className="mt-3 space-y-2">
            {skills.map((group) => (
              <div key={group.label} className="text-sm leading-6">
                <dt className="inline font-medium text-zinc-900">{group.label}: </dt>
                <dd className="inline text-zinc-700">{group.values.join(", ")}</dd>
              </div>
            ))}
          </dl>
        </section>
      ) : null}

      {resume.work_experience.length ? (
        <section className="mt-6">
          <h3 className="border-b border-zinc-200 pb-1 text-xs font-semibold tracking-[0.14em] text-zinc-500">
            WORK EXPERIENCE
          </h3>
          <div className="mt-3 space-y-4">
            {resume.work_experience.map((job, index) => (
              <div key={`${job.company}-${job.title}-${index}`}>
                <p className="text-sm font-semibold text-zinc-950">
                  {[job.title, job.company].filter(Boolean).join(" — ")}
                </p>
                <p className="text-xs text-zinc-500">
                  {[dateRange(job.start_date, job.end_date), job.location].filter(Boolean).join("  ·  ")}
                </p>
                <ul className="mt-2 space-y-1">
                  {job.bullets.map((bullet) => (
                    <li key={bullet} className="text-sm leading-6 text-zinc-800">
                      • {bullet}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {resume.projects.length ? (
        <section className="mt-6">
          <h3 className="border-b border-zinc-200 pb-1 text-xs font-semibold tracking-[0.14em] text-zinc-500">
            PROJECTS
          </h3>
          <div className="mt-3 space-y-4">
            {resume.projects.map((project) => (
              <div key={project.name}>
                <p className="text-sm font-semibold text-zinc-950">{project.name}</p>
                {project.technologies.length ? (
                  <p className="text-xs text-zinc-500">{project.technologies.join(", ")}</p>
                ) : null}
                {project.description ? <p className="mt-1 text-sm leading-6 text-zinc-800">{project.description}</p> : null}
                <ul className="mt-1 space-y-1">
                  {project.bullets.map((bullet) => (
                    <li key={bullet} className="text-sm leading-6 text-zinc-800">
                      • {bullet}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {resume.education.length ? (
        <section className="mt-6">
          <h3 className="border-b border-zinc-200 pb-1 text-xs font-semibold tracking-[0.14em] text-zinc-500">
            EDUCATION
          </h3>
          <div className="mt-3 space-y-3">
            {resume.education.map((item, index) => (
              <div key={`${item.institution}-${index}`}>
                <p className="text-sm font-semibold text-zinc-950">
                  {[[item.degree, item.field].filter(Boolean).join(", "), item.institution].filter(Boolean).join(" — ")}
                </p>
                <p className="text-xs text-zinc-500">{dateRange(item.start_date, item.end_date)}</p>
                {item.details ? <p className="mt-1 text-sm text-zinc-700">{item.details}</p> : null}
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {resume.certifications.length ? (
        <section className="mt-6">
          <h3 className="border-b border-zinc-200 pb-1 text-xs font-semibold tracking-[0.14em] text-zinc-500">
            CERTIFICATIONS
          </h3>
          <ul className="mt-3 space-y-1">
            {resume.certifications.map((item) => (
              <li key={`${item.name}-${item.issuer}`} className="text-sm leading-6 text-zinc-800">
                • {[item.name, item.issuer].filter(Boolean).join(" — ")}
                {item.date ? ` (${item.date})` : ""}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {!resume.contact.name && !resume.professional_summary && !skills.length ? (
        <div className="flex items-center gap-2 text-sm text-zinc-500">
          <FileText className="size-4" />
          The model did not return displayable resume sections.
        </div>
      ) : null}

      <div className="mt-6 flex flex-wrap gap-2">
        {resume.keyword_analysis.matched_keywords.slice(0, 8).map((keyword) => (
          <Badge key={keyword}>{keyword}</Badge>
        ))}
      </div>
    </article>
  );
}
