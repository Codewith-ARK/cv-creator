from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator, EmailStr, HttpUrl
import re

class Record(BaseModel):
    model_config = {'extra':'forbid','str_strip_whitespace':True}
    description: str = Field(default='',max_length=15000)
    skill_ids: list[int] = Field(default_factory=list,max_length=200)
    legacy_id: int | None = None
    @field_validator('skill_ids')
    @classmethod
    def unique(cls,v):
        if len(v)!=len(set(v)): raise ValueError('Duplicate skills')
        return v

class Dates(Record):
    start_date: str | None = None
    end_date: str | None = None
    is_current: bool = False
    @field_validator('start_date','end_date')
    @classmethod
    def month(cls,v):
        if v is not None and not re.fullmatch(r'(?!0000)\d{4}-(0[1-9]|1[0-2])',v): raise ValueError('Use YYYY-MM')
        return v
    @model_validator(mode='after')
    def chronology(self):
        if self.is_current and self.end_date: raise ValueError('Current records cannot have an end date')
        if self.start_date and self.end_date and self.start_date>self.end_date: raise ValueError('End date precedes start date')
        return self

class Experience(Dates):
    job_title: str = Field(min_length=1,max_length=200)
    company_name: str = Field(min_length=1,max_length=200)
    start_date: str
    employment_type: Literal['full-time','part-time','contract','freelance','internship','self-employed'] | None = None
    workplace_type: Literal['remote','hybrid','on-site'] | None = None
    city: str = ''
    country: str = ''
    company_url: HttpUrl | None = None
    company_description: str = ''
    responsibilities: list[str] = Field(default_factory=list,max_length=100)
    achievements: list[str] = Field(default_factory=list,max_length=100)
    @model_validator(mode='after')
    def end_required(self):
        if not self.is_current and not self.end_date: raise ValueError('Provide end date or mark current')
        return self

class Education(Dates):
    institution_name: str = Field(min_length=1,max_length=200)
    degree: str = Field(min_length=1,max_length=200)
    field_of_study: str = ''
    education_level: str = ''
    location: str = ''
    grade: str = ''
    grading_scale: str = ''
    institution_url: HttpUrl | None = None
    achievements: list[str] = Field(default_factory=list,max_length=100)

class Project(Dates):
    name: str = Field(min_length=1,max_length=200)
    role: str = ''
    project_type: str = ''
    status: Literal['ongoing','completed','paused','archived'] = 'ongoing'
    short_description: str = ''
    responsibilities: list[str] = Field(default_factory=list,max_length=100)
    achievements: list[str] = Field(default_factory=list,max_length=100)
    repository_url: HttpUrl | None = None
    live_url: HttpUrl | None = None
    @model_validator(mode='after')
    def status_dates(self):
        if self.status=='ongoing' and self.end_date: raise ValueError('Ongoing projects cannot have an end date')
        return self

class Certification(Record):
    name: str = Field(min_length=1,max_length=200)
    issuer: str = Field(min_length=1,max_length=200)
    issue_date: str | None = None
    expiration_date: str | None = None
    does_not_expire: bool = False
    credential_id: str = ''
    credential_url: HttpUrl | None = None
    issuer_url: HttpUrl | None = None
    _month = field_validator('issue_date','expiration_date')(Dates.month.__func__)
    @model_validator(mode='after')
    def expiry(self):
        if self.does_not_expire and self.expiration_date: raise ValueError('Non-expiring credential cannot have expiration date')
        if self.issue_date and self.expiration_date and self.issue_date>self.expiration_date: raise ValueError('Expiration precedes issue')
        return self

class Language(Record):
    name: str = Field(min_length=1,max_length=100)
    proficiency: Literal['basic','conversational','professional','fluent','native']

class Profile(BaseModel):
    model_config={'extra':'forbid','str_strip_whitespace':True}
    first_name: str = Field(min_length=1,max_length=100)
    last_name: str = Field(min_length=1,max_length=100)
    middle_name: str = ''
    headline: str = Field(default='', max_length=80)
    @field_validator('headline', mode='before')
    @classmethod
    def headline_length(cls, value):
        if isinstance(value, str) and len(value) > 80:
            raise ValueError('Professional title must be 80 characters or fewer, including spaces.')
        return value
    summary: str = ''
    email: EmailStr | None = None
    phone: str = Field(default='', max_length=64)
    @field_validator('phone')
    @classmethod
    def valid_phone(cls, value):
        from .contact import normalize_phone
        return normalize_phone(value)
    country: str = ''
    region: str = ''
    city: str = ''
    postal_code: str = ''
    address: str = ''
    website: HttpUrl | None = None
    legacy_id: int | None = None

class Link(BaseModel):
    model_config={'extra':'forbid','str_strip_whitespace':True}
    label: str = Field(min_length=1,max_length=100)
    url: HttpUrl

class Group(BaseModel):
    model_config={'extra':'forbid','str_strip_whitespace':True}
    name: str = Field(min_length=1,max_length=100)
    legacy_id: int | None = None
    initial_skills: list[str] = Field(default_factory=list,max_length=100)

class Skill(BaseModel):
    model_config={'extra':'forbid','str_strip_whitespace':True}
    name: str = Field(min_length=1,max_length=100)
    group_id: int
    proficiency: Literal['beginner','intermediate','advanced','expert'] | None = None
    first_used: str | None = None
    last_used: str | None = None
    description: str = ''
    _month = field_validator('first_used','last_used')(Dates.month.__func__)
    @model_validator(mode='after')
    def dates(self):
        if self.first_used and self.last_used and self.first_used>self.last_used: raise ValueError('Last used precedes first used')
        return self

TYPES={'experiences':Experience,'educations':Education,'projects':Project,'certifications':Certification,'languages':Language}
