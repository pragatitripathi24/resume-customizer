"""Request and response models for resume parsing, customization, and download."""

from pydantic import BaseModel, Field, field_validator


class ContactInfo(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    website: str = ""


class TechnicalSkills(BaseModel):
    frontend: list[str] = Field(default_factory=list)
    backend: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    other: list[str] = Field(default_factory=list)


class WorkExperienceItem(BaseModel):
    company: str = ""
    title: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    bullets: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    technologies: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field: str = ""
    start_date: str = ""
    end_date: str = ""
    details: str = ""


class Certification(BaseModel):
    name: str = ""
    issuer: str = ""
    date: str = ""


class KeywordAnalysis(BaseModel):
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    suggested_keywords: list[str] = Field(default_factory=list)


class CustomizationOptions(BaseModel):
    customize_summary: bool = True
    optimize_skills: bool = True
    improve_experience: bool = True
    optimize_ats_keywords: bool = True


class CustomizedResume(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    professional_summary: str = ""
    technical_skills: TechnicalSkills = Field(default_factory=TechnicalSkills)
    work_experience: list[WorkExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    keyword_analysis: KeywordAnalysis = Field(default_factory=KeywordAnalysis)
    match_score: int = Field(default=0, ge=0, le=100)
    improvement_suggestions: list[str] = Field(default_factory=list)


class CustomizeRequest(BaseModel):
    job_description: str
    resume_text: str
    options: CustomizationOptions = Field(default_factory=CustomizationOptions)
    regenerate: bool = False

    @field_validator("job_description")
    @classmethod
    def validate_job_description(cls, value: str) -> str:
        text = " ".join(value.split())
        if not text:
            raise ValueError("Paste a job description before optimizing.")
        if len(text) < 80:
            raise ValueError(
                "Job description is too short. Paste the full description (at least 80 characters)."
            )
        if len(text) > 20000:
            raise ValueError("Job description is too long. Please keep it under 20,000 characters.")
        return text

    @field_validator("resume_text")
    @classmethod
    def validate_resume_text(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("Upload a resume with readable text before optimizing.")
        if len(text) < 40:
            raise ValueError("The resume does not contain enough readable text to customize.")
        if len(text) > 80000:
            raise ValueError("The resume text is too long to process.")
        return text


class DownloadRequest(BaseModel):
    resume: CustomizedResume


class FileMetadata(BaseModel):
    filename: str
    size_bytes: int
    extension: str
    detected_type: str
    page_count: int | None = None
    char_count: int


class ParseResponse(BaseModel):
    text: str
    metadata: FileMetadata
    contact: ContactInfo


class HealthResponse(BaseModel):
    status: str
    service: str
    gemini_configured: bool
    model: str
