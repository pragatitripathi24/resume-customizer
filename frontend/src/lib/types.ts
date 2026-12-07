export interface ContactInfo {
  name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  website: string;
}

export interface TechnicalSkills {
  frontend: string[];
  backend: string[];
  databases: string[];
  tools: string[];
  other: string[];
}

export interface WorkExperienceItem {
  company: string;
  title: string;
  location: string;
  start_date: string;
  end_date: string;
  bullets: string[];
}

export interface ProjectItem {
  name: string;
  description: string;
  technologies: string[];
  bullets: string[];
}

export interface EducationItem {
  institution: string;
  degree: string;
  field: string;
  start_date: string;
  end_date: string;
  details: string;
}

export interface Certification {
  name: string;
  issuer: string;
  date: string;
}

export interface KeywordAnalysis {
  matched_keywords: string[];
  missing_keywords: string[];
  suggested_keywords: string[];
}

export interface CustomizationOptions {
  customize_summary: boolean;
  optimize_skills: boolean;
  improve_experience: boolean;
  optimize_ats_keywords: boolean;
}

export interface CustomizedResume {
  contact: ContactInfo;
  professional_summary: string;
  technical_skills: TechnicalSkills;
  work_experience: WorkExperienceItem[];
  projects: ProjectItem[];
  education: EducationItem[];
  certifications: Certification[];
  keyword_analysis: KeywordAnalysis;
  match_score: number;
  improvement_suggestions: string[];
}

export interface FileMetadata {
  filename: string;
  size_bytes: number;
  extension: string;
  detected_type: string;
  page_count: number | null;
  char_count: number;
}

export interface ParseResponse {
  text: string;
  metadata: FileMetadata;
  contact: ContactInfo;
}

export const defaultOptions: CustomizationOptions = {
  customize_summary: true,
  optimize_skills: true,
  improve_experience: true,
  optimize_ats_keywords: true,
};
