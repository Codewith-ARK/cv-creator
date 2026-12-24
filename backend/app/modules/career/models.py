from sqlalchemy import Column, Integer, String, Text, Boolean, JSON, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB
JSON_CONTENT = JSON().with_variant(JSONB(), "postgresql")
from ...models import Base

class Stamp:
    created_at=Column(DateTime,nullable=False,server_default=func.current_timestamp())
    updated_at=Column(DateTime,nullable=False,server_default=func.current_timestamp(),onupdate=func.current_timestamp())

class Entry(Stamp,Base):
    __tablename__='career_entries'
    id=Column(Integer,primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
    type=Column(String(30),nullable=False)
    archived_at=Column(DateTime,nullable=True)

class Experience(Base):
    __tablename__='experiences'
    entry_id=Column(Integer,ForeignKey('career_entries.id',ondelete='CASCADE'),primary_key=True)
    description=Column(Text,nullable=True)
    start_date=Column(Text,nullable=False)
    end_date=Column(Text,nullable=True)
    is_current=Column(Boolean,nullable=True)
    job_title=Column(Text,nullable=False)
    company_name=Column(Text,nullable=False)
    employment_type=Column(Text,nullable=True)
    workplace_type=Column(Text,nullable=True)
    city=Column(Text,nullable=True)
    country=Column(Text,nullable=True)
    company_url=Column(Text,nullable=True)
    company_description=Column(Text,nullable=True)
    responsibilities=Column(JSON_CONTENT,nullable=True)
    achievements=Column(JSON_CONTENT,nullable=True)

class Education(Base):
    __tablename__='educations'
    entry_id=Column(Integer,ForeignKey('career_entries.id',ondelete='CASCADE'),primary_key=True)
    description=Column(Text,nullable=True)
    start_date=Column(Text,nullable=True)
    end_date=Column(Text,nullable=True)
    is_current=Column(Boolean,nullable=True)
    institution_name=Column(Text,nullable=False)
    degree=Column(Text,nullable=False)
    field_of_study=Column(Text,nullable=True)
    education_level=Column(Text,nullable=True)
    location=Column(Text,nullable=True)
    grade=Column(Text,nullable=True)
    grading_scale=Column(Text,nullable=True)
    institution_url=Column(Text,nullable=True)
    achievements=Column(JSON_CONTENT,nullable=True)

class Project(Base):
    __tablename__='projects'
    entry_id=Column(Integer,ForeignKey('career_entries.id',ondelete='CASCADE'),primary_key=True)
    description=Column(Text,nullable=True)
    start_date=Column(Text,nullable=True)
    end_date=Column(Text,nullable=True)
    is_current=Column(Boolean,nullable=True)
    name=Column(Text,nullable=False)
    role=Column(Text,nullable=True)
    project_type=Column(Text,nullable=True)
    status=Column(Text,nullable=True)
    short_description=Column(Text,nullable=True)
    responsibilities=Column(JSON_CONTENT,nullable=True)
    achievements=Column(JSON_CONTENT,nullable=True)
    repository_url=Column(Text,nullable=True)
    live_url=Column(Text,nullable=True)

class Certification(Base):
    __tablename__='certifications'
    entry_id=Column(Integer,ForeignKey('career_entries.id',ondelete='CASCADE'),primary_key=True)
    description=Column(Text,nullable=True)
    name=Column(Text,nullable=False)
    issuer=Column(Text,nullable=False)
    issue_date=Column(Text,nullable=True)
    expiration_date=Column(Text,nullable=True)
    does_not_expire=Column(Boolean,nullable=True)
    credential_id=Column(Text,nullable=True)
    credential_url=Column(Text,nullable=True)
    issuer_url=Column(Text,nullable=True)

class Language(Base):
    __tablename__='languages'
    entry_id=Column(Integer,ForeignKey('career_entries.id',ondelete='CASCADE'),primary_key=True)
    description=Column(Text,nullable=True)
    name=Column(Text,nullable=False)
    proficiency=Column(Text,nullable=False)

DETAILS={'experiences':Experience,'educations':Education,'projects':Project,'certifications':Certification,'languages':Language}

class CareerProfile(Stamp,Base):
    __tablename__='career_profiles'
    user_id=Column(Integer,ForeignKey('users.id'),primary_key=True)
    first_name=Column(Text,nullable=False)
    last_name=Column(Text,nullable=False)
    middle_name=Column(Text,nullable=True)
    headline=Column(Text,nullable=True)
    summary=Column(Text,nullable=True)
    email=Column(Text,nullable=True)
    phone=Column(Text,nullable=True)
    country=Column(Text,nullable=True)
    region=Column(Text,nullable=True)
    city=Column(Text,nullable=True)
    postal_code=Column(Text,nullable=True)
    address=Column(Text,nullable=True)
    website=Column(Text,nullable=True)

class ProfileLink(Stamp,Base):
    __tablename__='profile_links'
    id=Column(Integer,primary_key=True)
    user_id=Column(Integer,ForeignKey('career_profiles.user_id',ondelete='CASCADE'),nullable=False)
    label=Column(Text,nullable=False)
    url=Column(Text,nullable=False)

class SkillGroup(Stamp,Base):
    __tablename__='skill_groups'
    id=Column(Integer,primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
    name=Column(Text,nullable=False)
    __table_args__=(UniqueConstraint('user_id','name'),)

class SkillRecord(Stamp,Base):
    __tablename__='skills'
    id=Column(Integer,primary_key=True)
    group_id=Column(Integer,ForeignKey('skill_groups.id'),nullable=False,index=True)
    name=Column(Text,nullable=False)
    proficiency=Column(Text,nullable=True)
    first_used=Column(Text,nullable=True)
    last_used=Column(Text,nullable=True)
    description=Column(Text,nullable=True)
    __table_args__=(UniqueConstraint('group_id','name'),)

class EntrySkill(Base):
    __tablename__='career_entry_skills'
    entry_id=Column(Integer,ForeignKey('career_entries.id',ondelete='CASCADE'),primary_key=True)
    skill_id=Column(Integer,ForeignKey('skills.id',ondelete='CASCADE'),primary_key=True)

class LegacyLink(Base):
    __tablename__='legacy_entry_links'
    block_id=Column(Integer,ForeignKey('items.id'),primary_key=True)
    original_payload=Column(Text,nullable=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False)
    resource=Column(String(30),nullable=False)
    resource_id=Column(Integer,nullable=False)
    __table_args__=(UniqueConstraint('user_id','resource','resource_id'),)
