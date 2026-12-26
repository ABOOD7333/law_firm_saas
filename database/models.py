from typing import Optional, List
from sqlalchemy import Column, CheckConstraint, ForeignKey, Index, Integer, REAL, Table, Text, UniqueConstraint, text, Float, LargeBinary
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from core.security_center.crypto_fields import EncryptedString, EncryptedText

class Base(DeclarativeBase):
    pass

# Junction table for Roles and Permissions
law_role_permissions = Table(
    'law_role_permissions',
    Base.metadata,
    Column('role_id', ForeignKey('law_roles.id', ondelete='CASCADE'), primary_key=True),
    Column('permission_id', ForeignKey('law_permissions.id', ondelete='CASCADE'), primary_key=True)
)

class AccessProfiles(Base):
    __tablename__ = 'access_profiles'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    email_verified: Mapped[int] = mapped_column(Integer, CheckConstraint('email_verified IN (0, 1)'), nullable=False, server_default=text('0'))
    reset_verified: Mapped[int] = mapped_column(Integer, CheckConstraint('reset_verified IN (0, 1)'), nullable=False, server_default=text('0'))
    state: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'draft'"))
    protection_type: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'Ø±Ø¨Ø· Ø§Ù„Ø¬Ù‡Ø§Ø² Ø§Ù„Ø­Ø§Ù„ÙŠ'"))
    preferred_theme: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'light'"))
    role: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'Ù…Ø­Ø§Ù…Ù�'"))
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    locked_until: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'), index=True)
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    can_view_all_cases: Mapped[int] = mapped_column(Integer, CheckConstraint('can_view_all_cases IN (0, 1)'), nullable=False, server_default=text('0'))
    is_2fa_enabled: Mapped[int] = mapped_column(Integer, CheckConstraint('is_2fa_enabled IN (0, 1)'), nullable=False, server_default=text('0'))
    age: Mapped[Optional[int]] = mapped_column(Integer)
    birth_date: Mapped[Optional[str]] = mapped_column(Text, index=True)
    device_fingerprint: Mapped[Optional[str]] = mapped_column(Text, index=True)
    device_name: Mapped[Optional[str]] = mapped_column(Text, index=True)
    security_question: Mapped[Optional[str]] = mapped_column(Text, index=True)
    last_login_at: Mapped[Optional[str]] = mapped_column(Text, index=True)
    last_login_device: Mapped[Optional[str]] = mapped_column(Text, index=True)
    access_pin_hash: Mapped[Optional[str]] = mapped_column(Text, index=True)
    office_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_offices.id'), index=True)
    role_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_roles.id'))
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    linked_owner_id: Mapped[Optional[int]] = mapped_column(Integer)
    job_title: Mapped[Optional[str]] = mapped_column(Text, index=True)
    username: Mapped[Optional[str]] = mapped_column(Text, index=True)
    lawyer_name: Mapped[Optional[str]] = mapped_column(Text, index=True)
    case_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    is_superadmin: Mapped[int] = mapped_column(Integer, CheckConstraint('is_superadmin IN (0, 1)'), nullable=False, server_default=text('0'))
    permissions_json: Mapped[Optional[str]] = mapped_column(Text)

    specializations: Mapped[List['LawSpecializations']] = relationship('LawSpecializations', secondary='law_user_specializations', back_populates='users')

class AuthVerificationTokens(Base):
    __tablename__ = 'auth_verification_tokens'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('access_profiles.id', ondelete='CASCADE'), nullable=False)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    token_type: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[str] = mapped_column(Text, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    consumed_at: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

class AuthOtpTokens(Base):
    """Short-lived email/SMS OTPs, including pre-registration identifiers."""
    __tablename__ = 'auth_otp_tokens'
    __table_args__ = (
        Index('ix_auth_otp_identifier_purpose_state', 'identifier', 'purpose', 'consumed_at', 'expires_at'),
        Index(
            'uq_auth_otp_active_identifier_purpose', 'identifier', 'purpose', unique=True,
            sqlite_where=text('consumed_at IS NULL'),
            postgresql_where=text('consumed_at IS NULL'),
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    identifier: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    purpose: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True, server_default=text("'legacy'"))
    expires_at: Mapped[str] = mapped_column(Text, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    consumed_at: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

class PendingRegistrations(Base):
    __tablename__ = 'pending_registrations'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True, index=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))


class AuthSessions(Base):
    __tablename__ = 'auth_sessions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_token: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('access_profiles.id', ondelete='CASCADE'), nullable=False)
    device_id: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    expires_at: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token: Mapped[Optional[str]] = mapped_column(Text, unique=True, index=True)

class AppSettings(Base):
    __tablename__ = 'app_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    setting_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    setting_value: Mapped[Optional[str]] = mapped_column(Text, index=True)

class LawAuditLog(Base):
    __tablename__ = 'law_audit_log'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    table_name: Mapped[str] = mapped_column(Text, nullable=False)
    action_name: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'), index=True)
    record_key: Mapped[Optional[str]] = mapped_column(Text, index=True)
    actor_name: Mapped[Optional[str]] = mapped_column(Text, index=True)
    details: Mapped[Optional[str]] = mapped_column(Text)
    actor_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    office_id: Mapped[Optional[int]] = mapped_column(Integer, index=True)
    session_uuid: Mapped[Optional[str]] = mapped_column(Text)
    entity_type: Mapped[Optional[str]] = mapped_column(Text)
    entity_id: Mapped[Optional[int]] = mapped_column(Integer)
    old_values_json: Mapped[Optional[str]] = mapped_column(Text)
    new_values_json: Mapped[Optional[str]] = mapped_column(Text)
    device_context: Mapped[Optional[str]] = mapped_column(Text)
    prev_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    entry_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)

class LawCases(Base):
    __tablename__ = 'law_cases'
    __table_args__ = (
        Index('uq_law_cases_office_case_number', 'office_id', 'case_number', unique=True),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    case_number: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(Text)
    case_type_key: Mapped[Optional[str]] = mapped_column(Text)
    status_key: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'draft'"))
    visibility_mode: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'private'"))
    open_date: Mapped[Optional[str]] = mapped_column(Text)
    close_date: Mapped[Optional[str]] = mapped_column(Text)
    estimated_fee: Mapped[Optional[float]] = mapped_column(REAL, server_default=text('0'))
    claim_amount: Mapped[Optional[float]] = mapped_column(REAL, server_default=text('0'))
    lead_lawyer_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    is_deleted: Mapped[int] = mapped_column(Integer, CheckConstraint('is_deleted IN (0, 1)'), nullable=False, server_default=text('0'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    deleted_at: Mapped[Optional[str]] = mapped_column(Text)
    row_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))
    matter_category: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'litigation'"))
    court_name: Mapped[Optional[str]] = mapped_column(Text)
    consultation_scope: Mapped[Optional[str]] = mapped_column(Text)
    legal_opinion: Mapped[Optional[str]] = mapped_column(Text)
    consultation_client_name: Mapped[Optional[str]] = mapped_column(Text)
    opponent_party_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_parties.id', ondelete='SET NULL'), index=True)
    law_hearings: Mapped[List['LawHearings']] = relationship('LawHearings', back_populates='law_case')
    law_documents: Mapped[List['LawDocuments']] = relationship('LawDocuments', back_populates='law_case')
    law_pleadings: Mapped[List['LawPleadings']] = relationship('LawPleadings', back_populates='law_case')
    law_judgments: Mapped[List['LawJudgments']] = relationship('LawJudgments', back_populates='law_case')
    law_transactions: Mapped[List['LawTransactions']] = relationship('LawTransactions', back_populates='law_case')
    law_tasks: Mapped[List['LawTasks']] = relationship('LawTasks', back_populates='law_case')
    law_executions: Mapped[List['LawExecutions']] = relationship('LawExecutions', back_populates='law_case')
    law_correspondences: Mapped[List['LawCorrespondences']] = relationship('LawCorrespondences', back_populates='law_case')
    law_notes: Mapped[List['LawNotes']] = relationship('LawNotes', back_populates='law_case')
    law_legal_references: Mapped[List['LawLegalReferences']] = relationship('LawLegalReferences', back_populates='law_case')
    law_limitations: Mapped[List['LawLimitations']] = relationship('LawLimitations', back_populates='law_case')
    law_power_of_attorneys: Mapped[List['LawPowerOfAttorney']] = relationship('LawPowerOfAttorney', back_populates='law_case')
    law_clients: Mapped[List['LawClients']] = relationship('LawClients', back_populates='law_case')
    law_expenses: Mapped[List['LawExpenses']] = relationship('LawExpenses', back_populates='law_case')
    law_timesheets: Mapped[List['LawTimesheets']] = relationship('LawTimesheets', back_populates='law_case')
    law_requests: Mapped[List['LawRequest']] = relationship('LawRequest', back_populates='law_case')

class LawClients(Base):
    __tablename__ = 'law_clients'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='SET NULL'), index=True)
    case_number: Mapped[Optional[str]] = mapped_column(Text)
    office_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_offices.id'), index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    client_type: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'individual'")) # individual (فرد) / company (شركة أو مؤسسة)
    nationality: Mapped[Optional[str]] = mapped_column(Text)
    national_id: Mapped[Optional[str]] = mapped_column(EncryptedString)
    cr_number: Mapped[Optional[str]] = mapped_column(EncryptedString) # السجل التجاري للشركات
    legal_rep_name: Mapped[Optional[str]] = mapped_column(Text) # ممثل الشركة / المفوض
    phone: Mapped[Optional[str]] = mapped_column(Text)
    alt_phone: Mapped[Optional[str]] = mapped_column(Text)
    email: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[Optional[str]] = mapped_column(Text)
    address: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    username: Mapped[Optional[str]] = mapped_column(Text)
    portal_access: Mapped[int] = mapped_column(Integer, server_default=text('1')) # 1 = متاح له الدخول, 0 = معطل
    photo_path: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    tax_number: Mapped[Optional[str]] = mapped_column(EncryptedString)
    industry: Mapped[Optional[str]] = mapped_column(Text)
    parent_company_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_clients.id', ondelete='SET NULL'), index=True)
    website: Mapped[Optional[str]] = mapped_column(Text)
    capital: Mapped[Optional[float]] = mapped_column(REAL, server_default=text('0.0'))

    law_case: Mapped[Optional['LawCases']] = relationship('LawCases', back_populates='law_clients')
    parent_company: Mapped[Optional['LawClients']] = relationship('LawClients', remote_side=[id], foreign_keys=[parent_company_id])
    representatives: Mapped[List['LawClientRepresentatives']] = relationship('LawClientRepresentatives', back_populates='client', cascade='all, delete-orphan')

class LawClientRepresentatives(Base):
    __tablename__ = 'law_client_representatives'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey('law_clients.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    role_title: Mapped[str] = mapped_column(Text, nullable=False)
    national_id: Mapped[Optional[str]] = mapped_column(EncryptedString)
    phone: Mapped[Optional[str]] = mapped_column(Text)
    email: Mapped[Optional[str]] = mapped_column(Text)
    poa_number: Mapped[Optional[str]] = mapped_column(Text)
    poa_date: Mapped[Optional[str]] = mapped_column(Text)
    is_primary: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

    client: Mapped['LawClients'] = relationship('LawClients', back_populates='representatives')

class LawOffices(Base):
    __tablename__ = 'law_offices'
    disabled_modules_json: Mapped[Optional[str]] = mapped_column(Text)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    owner_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    status_key: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"))
    subscription_plan: Mapped[str] = mapped_column(Text, server_default=text("'trial'"))
    subscription_end: Mapped[Optional[str]] = mapped_column(Text)
    receipt_base64: Mapped[Optional[str]] = mapped_column(Text)
    receipt_status: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    is_deleted: Mapped[int] = mapped_column(Integer, CheckConstraint('is_deleted IN (0, 1)'), nullable=False, server_default=text('0'))
    country_code: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'YE'"), index=True)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

class LawParties(Base):
    __tablename__ = 'law_parties'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    role_key: Mapped[str] = mapped_column(Text, nullable=False)
    party_type: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'individual'"))
    nationality: Mapped[Optional[str]] = mapped_column(Text)
    id_number: Mapped[Optional[str]] = mapped_column(Text)
    cr_number: Mapped[Optional[str]] = mapped_column(Text)
    legal_capacity: Mapped[Optional[str]] = mapped_column(Text)
    representation_status: Mapped[Optional[str]] = mapped_column(Text)
    phone: Mapped[Optional[str]] = mapped_column(Text)
    alt_phone: Mapped[Optional[str]] = mapped_column(Text)
    email: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[Optional[str]] = mapped_column(Text)
    address: Mapped[Optional[str]] = mapped_column(Text)
    national_address: Mapped[Optional[str]] = mapped_column(Text)
    service_method: Mapped[Optional[str]] = mapped_column(Text)
    lawyer_name: Mapped[Optional[str]] = mapped_column(Text)
    lawyer_phone: Mapped[Optional[str]] = mapped_column(Text)
    lawyer_license_no: Mapped[Optional[str]] = mapped_column(Text)
    poa_number: Mapped[Optional[str]] = mapped_column(Text)
    poa_date: Mapped[Optional[str]] = mapped_column(Text)
    conflict_status: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'clear'"))
    internal_notes: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

class LawHearings(Base):
    __tablename__ = 'law_hearings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    hearing_at: Mapped[str] = mapped_column(Text, nullable=False)
    next_hearing_date: Mapped[Optional[str]] = mapped_column(Text)
    status_key: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    result_summary: Mapped[Optional[str]] = mapped_column(Text)
    attachment_path: Mapped[Optional[str]] = mapped_column(Text)
    report_number: Mapped[Optional[str]] = mapped_column(Text)
    court_name: Mapped[Optional[str]] = mapped_column(Text)
    court_case_number: Mapped[Optional[str]] = mapped_column(Text)
    litigation_level: Mapped[Optional[str]] = mapped_column(Text)
    hearing_time: Mapped[Optional[str]] = mapped_column(Text)
    judge_name: Mapped[Optional[str]] = mapped_column(Text)
    hearing_type: Mapped[Optional[str]] = mapped_column(Text)
    attendees_json: Mapped[Optional[str]] = mapped_column(Text)
    hearing_summary: Mapped[Optional[str]] = mapped_column(Text)
    client_requests: Mapped[Optional[str]] = mapped_column(Text)
    opponent_requests: Mapped[Optional[str]] = mapped_column(Text)
    pleadings_submitted: Mapped[Optional[str]] = mapped_column(Text)
    evidence_submitted: Mapped[Optional[str]] = mapped_column(Text)
    internal_notes: Mapped[Optional[str]] = mapped_column(Text)
    has_court_decision: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))
    decision_type: Mapped[Optional[str]] = mapped_column(Text)
    decision_text: Mapped[Optional[str]] = mapped_column(Text)
    has_judgment: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))
    judgment_number: Mapped[Optional[str]] = mapped_column(Text)
    judgment_date: Mapped[Optional[str]] = mapped_column(Text)
    post_hearing_actions: Mapped[Optional[str]] = mapped_column(Text)
    has_next_hearing: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))
    postponement_reason: Mapped[Optional[str]] = mapped_column(Text)
    next_hearing_requirements: Mapped[Optional[str]] = mapped_column(Text)
    attachments_json: Mapped[Optional[str]] = mapped_column(Text)
    report_status: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'approved'"))
    chamber_number: Mapped[Optional[str]] = mapped_column(Text)
    floor_number: Mapped[Optional[str]] = mapped_column(Text)
    show_in_client_portal: Mapped[int] = mapped_column(Integer, server_default=text('1'), nullable=False)
    minutes_type: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'primary'"))
    minutes_date: Mapped[Optional[str]] = mapped_column(Text)
    session_type: Mapped[Optional[str]] = mapped_column(Text)
    court_decision: Mapped[Optional[str]] = mapped_column(Text)
    judge_head: Mapped[Optional[str]] = mapped_column(Text)
    court_secretary: Mapped[Optional[str]] = mapped_column(Text)
    prosecutor_name: Mapped[Optional[str]] = mapped_column(Text)
    bench_judges_json: Mapped[Optional[str]] = mapped_column(Text)
    prosecution_details_json: Mapped[Optional[str]] = mapped_column(Text)
    decision_attachments_json: Mapped[Optional[str]] = mapped_column(Text)
    submitted_papers_json: Mapped[Optional[str]] = mapped_column(Text)
    attendees_list_json: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_hearings')

class LawDocuments(Base):
    __tablename__ = 'law_documents'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    document_type_key: Mapped[str] = mapped_column(Text, nullable=False)
    doc_code: Mapped[Optional[str]] = mapped_column(Text, index=True)
    client_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_clients.id', ondelete='SET NULL'), index=True)
    doc_date: Mapped[Optional[str]] = mapped_column(Text)
    received_date: Mapped[Optional[str]] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(Text)
    keywords: Mapped[Optional[str]] = mapped_column(Text)
    internal_notes: Mapped[Optional[str]] = mapped_column(Text)
    file_path: Mapped[Optional[str]] = mapped_column(Text)
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    file_type: Mapped[Optional[str]] = mapped_column(Text)
    is_archived: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    archived_at: Mapped[Optional[str]] = mapped_column(Text)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'))
    updated_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_documents')
    law_client: Mapped[Optional['LawClients']] = relationship('LawClients')
    versions: Mapped[List['LawDocumentVersions']] = relationship('LawDocumentVersions', back_populates='document', cascade='all, delete-orphan')

class LawDocumentVersions(Base):
    __tablename__ = 'law_document_versions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey('law_documents.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    file_path: Mapped[Optional[str]] = mapped_column(Text)
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    file_type: Mapped[Optional[str]] = mapped_column(Text)
    change_summary: Mapped[Optional[str]] = mapped_column(Text)
    is_current: Mapped[int] = mapped_column(Integer, server_default=text('1'), nullable=False)
    uploaded_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

    document: Mapped['LawDocuments'] = relationship('LawDocuments', back_populates='versions')
    uploader: Mapped[Optional['AccessProfiles']] = relationship('AccessProfiles', foreign_keys=[uploaded_by_user_id])

class LawPleadings(Base):
    __tablename__ = 'law_pleadings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    pleading_type_key: Mapped[str] = mapped_column(Text, nullable=False)
    content_html: Mapped[Optional[str]] = mapped_column(Text)
    version_no: Mapped[int] = mapped_column(Integer, server_default=text('1'))
    issue_date: Mapped[Optional[str]] = mapped_column(Text)
    status_key: Mapped[str] = mapped_column(Text, server_default=text("'draft'"))
    lead_lawyer_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_pleadings')
    lead_lawyer: Mapped[Optional['AccessProfiles']] = relationship('AccessProfiles', foreign_keys=[lead_lawyer_id])

class LawJudgments(Base):
    __tablename__ = 'law_judgments'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    judgment_date: Mapped[str] = mapped_column(Text, nullable=False)
    court_name: Mapped[Optional[str]] = mapped_column(Text)
    chamber_name: Mapped[Optional[str]] = mapped_column(Text)
    judge_name: Mapped[Optional[str]] = mapped_column(Text)
    decree_number: Mapped[Optional[str]] = mapped_column(Text)
    litigation_degree: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'ابتدائي'"))
    judgment_type: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'موضوعي'"))
    status_key: Mapped[Optional[str]] = mapped_column(Text)
    judgment_text: Mapped[Optional[str]] = mapped_column(Text)
    notification_date: Mapped[Optional[str]] = mapped_column(Text)
    appeal_deadline_days: Mapped[int] = mapped_column(Integer, server_default=text('30'))
    appeal_deadline_date: Mapped[Optional[str]] = mapped_column(Text)
    awarded_amount: Mapped[float] = mapped_column(Float, server_default=text('0.0'))
    legal_fees_awarded: Mapped[float] = mapped_column(Float, server_default=text('0.0'))
    is_final: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    attachment_path: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_judgments')

class LawTransactions(Base):
    __tablename__ = 'law_transactions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[float] = mapped_column(REAL, nullable=False)
    transaction_at: Mapped[str] = mapped_column(Text, nullable=False)
    status_key: Mapped[str] = mapped_column(Text, server_default=text("'pending'"))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    currency: Mapped[str] = mapped_column(Text, server_default=text("'SAR'"), nullable=False)
    exchange_rate: Mapped[float] = mapped_column(REAL, server_default=text('1.0'), nullable=False)
    payment_method: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'تحويل بنكي'"))
    reference_number: Mapped[Optional[str]] = mapped_column(Text)
    client_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_clients.id', ondelete='SET NULL'), nullable=True)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_transactions')

class LawTasks(Base):
    __tablename__ = 'law_tasks'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='SET NULL'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    due_at: Mapped[Optional[str]] = mapped_column(Text, index=True)
    assignee_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    status_key: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'pending'"))
    priority_level: Mapped[int] = mapped_column(Integer, server_default=text('2'))
    kanban_order: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    task_type: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'general'"))
    estimated_hours: Mapped[Optional[float]] = mapped_column(Float, server_default=text('0.0'))
    actual_hours: Mapped[Optional[float]] = mapped_column(Float, server_default=text('0.0'))
    is_billable: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    checklist_json: Mapped[Optional[str]] = mapped_column(Text)
    completed_at: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped[Optional['LawCases']] = relationship('LawCases', back_populates='law_tasks')

class LawExecutions(Base):
    __tablename__ = 'law_executions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    execution_number: Mapped[str] = mapped_column(Text, nullable=False)
    authority_name: Mapped[Optional[str]] = mapped_column(Text)
    execution_type: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'financial'"))
    debtor_name: Mapped[Optional[str]] = mapped_column(Text)
    claimed_amount: Mapped[Optional[float]] = mapped_column(Float, server_default=text('0.0'))
    collected_amount: Mapped[Optional[float]] = mapped_column(Float, server_default=text('0.0'))
    decision_number: Mapped[Optional[str]] = mapped_column(Text)
    decision_date: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    attachment_path: Mapped[Optional[str]] = mapped_column(Text)
    status_key: Mapped[str] = mapped_column(Text, server_default=text("'pending'"))
    request_date: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_executions')

class LawCorrespondences(Base):
    __tablename__ = 'law_correspondences'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    direction_key: Mapped[str] = mapped_column(Text, nullable=False)
    registry_number: Mapped[Optional[str]] = mapped_column(Text)
    letter_number: Mapped[Optional[str]] = mapped_column(Text)
    letter_date: Mapped[Optional[str]] = mapped_column(Text)
    subject: Mapped[Optional[str]] = mapped_column(Text)
    entity_name: Mapped[Optional[str]] = mapped_column(Text)
    recipient_name: Mapped[Optional[str]] = mapped_column(Text)
    delivery_method: Mapped[Optional[str]] = mapped_column(Text)
    tracking_number: Mapped[Optional[str]] = mapped_column(Text)
    urgency_level: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'عادي'"))
    confidentiality_level: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'عادي'"))
    in_reply_to_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_correspondences.id', ondelete='SET NULL'))
    attachment_path: Mapped[Optional[str]] = mapped_column(Text)
    proof_of_delivery_path: Mapped[Optional[str]] = mapped_column(Text)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    auto_number: Mapped[Optional[str]] = mapped_column(Text)
    direction_seq: Mapped[Optional[int]] = mapped_column(Integer)
    response_status: Mapped[Optional[str]] = mapped_column(Text)
    needs_reply: Mapped[Optional[str]] = mapped_column(Text)
    reply_due_date: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_correspondences')
    created_by: Mapped[Optional['AccessProfiles']] = relationship('AccessProfiles', foreign_keys=[created_by_user_id])
    in_reply_to: Mapped[Optional['LawCorrespondences']] = relationship('LawCorrespondences', remote_side=[id])

class LawNotes(Base):
    __tablename__ = 'law_notes'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    note_type_key: Mapped[Optional[str]] = mapped_column(Text)
    communication_channel: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'internal_note'"))
    direction: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'outbound'"))
    contact_person: Mapped[Optional[str]] = mapped_column(Text)
    call_duration_minutes: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    is_billable: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    hourly_rate: Mapped[float] = mapped_column(Float, server_default=text('0.0'))
    is_pinned: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    is_client_visible: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    priority_level: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'عادي'"))
    author_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    attachment_path: Mapped[Optional[str]] = mapped_column(Text)
    content: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_notes')
    author: Mapped[Optional['AccessProfiles']] = relationship('AccessProfiles', foreign_keys=[author_id])

class LawLegalReferences(Base):
    __tablename__ = 'law_legal_references'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'regulation'"))
    article_number: Mapped[Optional[str]] = mapped_column(Text)
    content: Mapped[Optional[str]] = mapped_column(Text)
    keywords: Mapped[Optional[str]] = mapped_column(Text)
    source: Mapped[Optional[str]] = mapped_column(Text)
    reference_url: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped[Optional['LawCases']] = relationship('LawCases', back_populates='law_legal_references')

class LawLimitations(Base):
    __tablename__ = 'law_limitations'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    limitation_type_key: Mapped[str] = mapped_column(Text, nullable=False)
    start_date: Mapped[Optional[str]] = mapped_column(Text)
    due_date: Mapped[str] = mapped_column(Text, nullable=False)
    days_count: Mapped[Optional[int]] = mapped_column(Integer)
    action_required: Mapped[Optional[str]] = mapped_column(Text)
    alert_days_before: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('7'))
    law_reference: Mapped[Optional[str]] = mapped_column(Text)
    is_critical: Mapped[int] = mapped_column(Integer, server_default=text('1'))
    status_key: Mapped[str] = mapped_column(Text, server_default=text("'active'"))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_limitations')

class LawPowerOfAttorney(Base):
    __tablename__ = 'law_power_of_attorney'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='SET NULL'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    principal_name: Mapped[str] = mapped_column(Text, nullable=False)
    agent_name: Mapped[Optional[str]] = mapped_column(Text)
    agency_number: Mapped[str] = mapped_column(Text, nullable=False)
    poa_type: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'litigation'"))
    issuing_authority: Mapped[Optional[str]] = mapped_column(Text)
    issue_date: Mapped[Optional[str]] = mapped_column(Text)
    expiry_date: Mapped[Optional[str]] = mapped_column(Text)
    scope_of_powers: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default=text("'active'"))
    attachment_path: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    # E-Signature Details (توثيق وتوقيع الوكالة إلكترونياً من قبل الموكل)
    is_signed: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    signed_at: Mapped[Optional[str]] = mapped_column(Text)
    signature_base64: Mapped[Optional[str]] = mapped_column(Text)
    signer_ip: Mapped[Optional[str]] = mapped_column(Text)
    verification_hash: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    law_case: Mapped[Optional['LawCases']] = relationship('LawCases', back_populates='law_power_of_attorneys')

class LawRoles(Base):
    __tablename__ = 'law_roles'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, server_default=text('1'))

class LawPermissions(Base):
    __tablename__ = 'law_permissions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    permission_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text)

class LawDeviceLoginState(Base):
    __tablename__ = 'law_device_login_state'
    device_key: Mapped[str] = mapped_column(Text, primary_key=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    locked_until: Mapped[Optional[str]] = mapped_column(Text)
    last_failed_at: Mapped[Optional[str]] = mapped_column(Text)

class LawEmailNotificationLog(Base):
    __tablename__ = 'law_email_notification_log'
    __table_args__ = (
        UniqueConstraint('notification_type', 'target_email', 'reference_key'),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    notification_type: Mapped[str] = mapped_column(Text, nullable=False)
    target_email: Mapped[str] = mapped_column(Text, nullable=False)
    reference_key: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

class LawExpenses(Base):
    __tablename__ = 'law_expenses'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[float] = mapped_column(REAL, nullable=False)
    expense_at: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    currency: Mapped[str] = mapped_column(Text, server_default=text("'SAR'"), nullable=False)
    exchange_rate: Mapped[float] = mapped_column(REAL, server_default=text('1.0'), nullable=False)
    expense_category: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'رسوم قضائية'"))
    is_billable: Mapped[int] = mapped_column(Integer, server_default=text('1'))
    payment_method: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'تحويل بنكي'"))
    receipt_path: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_expenses')

class LawTimesheets(Base):
    __tablename__ = 'law_timesheets'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    duration_hours: Mapped[float] = mapped_column(REAL, server_default=text('0'))
    billable_rate: Mapped[float] = mapped_column(REAL, server_default=text('0'))
    user_id: Mapped[int] = mapped_column(ForeignKey('access_profiles.id'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    is_billed: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    invoice_id: Mapped[Optional[int]] = mapped_column(ForeignKey('invoices.id', ondelete='SET NULL'), nullable=True)
    work_date: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    law_case: Mapped['LawCases'] = relationship('LawCases', back_populates='law_timesheets')

class LawReferenceData(Base):
    __tablename__ = 'law_reference_data'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    ref_type: Mapped[str] = mapped_column(Text, nullable=False)
    ref_name: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

class LawSpecializations(Base):
    __tablename__ = 'law_specializations'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    users: Mapped[List['AccessProfiles']] = relationship('AccessProfiles', secondary='law_user_specializations', back_populates='specializations')

class LawUserSpecializations(Base):
    __tablename__ = 'law_user_specializations'
    user_id: Mapped[int] = mapped_column(ForeignKey('access_profiles.id', ondelete='CASCADE'), primary_key=True)
    specialization_id: Mapped[int] = mapped_column(ForeignKey('law_specializations.id', ondelete='CASCADE'), primary_key=True)

class LawDeletedRecordArchive(Base):
    __tablename__ = 'law_deleted_record_archive'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    table_name: Mapped[str] = mapped_column(Text, nullable=False)
    record_data: Mapped[str] = mapped_column(Text, nullable=False)
    deleted_by: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    deleted_at: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))

class LawNotificationLog(Base):
    __tablename__ = 'law_notification_log'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='CASCADE'))
    title: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text)
    is_read: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    created_at: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))

class LawRequest(Base):
    __tablename__ = 'law_request'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_number: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    request_type: Mapped[str] = mapped_column(Text, nullable=False)
    request_status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'draft'"))
    priority_level: Mapped[Optional[str]] = mapped_column(Text)
    case_id: Mapped[int] = mapped_column(ForeignKey('law_cases.id', ondelete='CASCADE'), nullable=False)
    case_number: Mapped[Optional[str]] = mapped_column(Text)
    entity_name: Mapped[Optional[str]] = mapped_column(Text)
    source_office_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_offices.id'))
    target_office_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_offices.id'))
    requested_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    assigned_to_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    reason_text: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    deleted_at: Mapped[Optional[str]] = mapped_column(Text)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    updated_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    deleted_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    row_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))

    law_case: Mapped[Optional['LawCases']] = relationship('LawCases', back_populates='law_requests')
    approvals: Mapped[List['LawRequestApproval']] = relationship('LawRequestApproval', back_populates='request', cascade='all, delete-orphan')
    receipts: Mapped[List['LawRequestReceipt']] = relationship('LawRequestReceipt', back_populates='request', cascade='all, delete-orphan')

class LawRequestApproval(Base):
    __tablename__ = 'law_request_approval'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey('law_request.id', ondelete='CASCADE'), nullable=False)
    approval_step_no: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))
    approval_level_name: Mapped[Optional[str]] = mapped_column(Text)
    approval_status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    approved_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    approval_notes: Mapped[Optional[str]] = mapped_column(Text)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    approved_at: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    deleted_at: Mapped[Optional[str]] = mapped_column(Text)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    updated_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    deleted_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    row_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))

    request: Mapped['LawRequest'] = relationship('LawRequest', back_populates='approvals')

class LawRequestReceipt(Base):
    __tablename__ = 'law_request_receipt'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey('law_request.id', ondelete='CASCADE'), nullable=False)
    receipt_status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    receipt_notes: Mapped[Optional[str]] = mapped_column(Text)
    received_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    received_at: Mapped[Optional[str]] = mapped_column(Text)
    execution_result: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    deleted_at: Mapped[Optional[str]] = mapped_column(Text)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    updated_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    deleted_by_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    row_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))

    request: Mapped['LawRequest'] = relationship('LawRequest', back_populates='receipts')

class LawTemplates(Base):
    __tablename__ = 'law_templates'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), index=True)
    template_key: Mapped[str] = mapped_column(Text, nullable=False)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)

class LawWorkflowRules(Base):
    __tablename__ = 'law_workflow_rules'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'general'"))
    description: Mapped[Optional[str]] = mapped_column(Text)
    trigger_key: Mapped[str] = mapped_column(Text, nullable=False)  # 'on_hearing_created' | 'on_judgment_issued' | 'on_correspondence_needs_reply' | 'on_hearing_postponed' | 'on_case_limitation_warning'
    action_type: Mapped[str] = mapped_column(Text, nullable=False)  # 'create_task' | 'send_notification'
    action_config: Mapped[str] = mapped_column(Text, nullable=False)  # JSON configuration
    execution_count: Mapped[int] = mapped_column(Integer, server_default=text('0'))
    last_triggered_at: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)

class LawUserDevices(Base):
    __tablename__ = 'law_user_devices'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('access_profiles.id', ondelete='CASCADE'), nullable=False)
    device_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True, index=True)
    fcm_token: Mapped[Optional[str]] = mapped_column(Text)
    biometric_public_key: Mapped[Optional[str]] = mapped_column(Text)
    device_name: Mapped[Optional[str]] = mapped_column(Text)
    last_active: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, server_default=text('1'), nullable=False)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    user: Mapped['AccessProfiles'] = relationship('AccessProfiles')


class YemeniLawDocument(Base):
    """Shared archive of Yemeni laws and regulations (no model/AI processing)."""
    __tablename__ = 'yemeni_law_documents'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    law_type: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'law'"), index=True)
    category: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    law_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    issue_year: Mapped[Optional[str]] = mapped_column(Text, index=True)
    source_reference: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"), index=True)
    amendment_note: Mapped[Optional[str]] = mapped_column(Text)
    last_amended_at: Mapped[Optional[str]] = mapped_column(Text)
    legal_text: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    file_name: Mapped[Optional[str]] = mapped_column(Text)
    file_type: Mapped[Optional[str]] = mapped_column(Text)
    file_data: Mapped[Optional[bytes]] = mapped_column(LargeBinary)
    legacy_file_path: Mapped[Optional[str]] = mapped_column(Text)
    legacy_document_id: Mapped[Optional[int]] = mapped_column(Integer, unique=True)
    uploaded_by: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'), index=True)
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)
    country_code: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'YE'"), index=True)


# ============================================================
# Payment Requests — طلبات الدفع بالتحويل البنكي
# ============================================================
class PaymentRequest(Base):
    __tablename__ = 'payment_requests'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), nullable=True)
    plan: Mapped[str] = mapped_column(Text, nullable=False)           # 'monthly' | 'yearly'
    amount: Mapped[Optional[float]] = mapped_column(REAL)             # المبلغ المدفوع
    currency: Mapped[str] = mapped_column(Text, server_default=text("'USD'"))
    transfer_ref: Mapped[Optional[str]] = mapped_column(Text)         # رقم مرجع التحويل
    receipt_base64: Mapped[Optional[str]] = mapped_column(Text)       # صورة الإيصال
    status: Mapped[str] = mapped_column(Text, server_default=text("'pending'"))  # pending|approved|rejected
    admin_notes: Mapped[Optional[str]] = mapped_column(Text)          # ملاحظات الأدمن
    submitted_at: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))
    reviewed_at: Mapped[Optional[str]] = mapped_column(Text)
    reviewed_by: Mapped[Optional[int]] = mapped_column(Integer)
    offer_id: Mapped[Optional[int]] = mapped_column(Integer)
    bonus_days: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))


class SubscriptionOffer(Base):
    __tablename__ = 'subscription_offers'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    banner_cta: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'جدد اشتراكك'"))
    discount_percent: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    bonus_days: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    first_payment_only: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))
    applies_to_plans: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'solo,pro,enterprise'"))
    starts_at: Mapped[Optional[str]] = mapped_column(Text)
    ends_at: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))
    emails_sent_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    redemptions_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    created_by: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

# ============================================================
# ZATCA Accounting & Invoicing
# ============================================================
class Invoices(Base):
    __tablename__ = 'invoices'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), nullable=False, index=True)
    client_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_clients.id', ondelete='SET NULL'), nullable=True, index=True)
    case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='SET NULL'), nullable=True, index=True)
    
    invoice_number: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    uuid: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    issue_date: Mapped[str] = mapped_column(Text, nullable=False)
    due_date: Mapped[Optional[str]] = mapped_column(Text)
    
    invoice_type: Mapped[str] = mapped_column(Text, server_default=text("'Simplified'")) # 'Simplified' (B2C) or 'Standard' (B2B)
    status: Mapped[str] = mapped_column(Text, server_default=text("'Draft'")) # Draft, Unpaid, Partial, Paid, Cancelled
    
    subtotal: Mapped[float] = mapped_column(REAL, server_default=text('0.0'))
    tax_total: Mapped[float] = mapped_column(REAL, server_default=text('0.0'))
    grand_total: Mapped[float] = mapped_column(REAL, server_default=text('0.0'))
    amount_paid: Mapped[float] = mapped_column(REAL, server_default=text('0.0'))
    
    zatca_qr: Mapped[Optional[str]] = mapped_column(Text) # Base64 TLV QR String
    notes: Mapped[Optional[str]] = mapped_column(Text)
    
    created_at: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), nullable=True)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

class InvoiceItems(Base):
    __tablename__ = 'invoice_items'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey('invoices.id', ondelete='CASCADE'), nullable=False, index=True)
    
    description: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[float] = mapped_column(REAL, server_default=text('1.0'))
    unit_price: Mapped[float] = mapped_column(REAL, server_default=text('0.0'))
    tax_rate: Mapped[float] = mapped_column(REAL, server_default=text('15.0')) # %
    tax_amount: Mapped[float] = mapped_column(REAL, server_default=text('0.0'))
    line_total: Mapped[float] = mapped_column(REAL, server_default=text('0.0')) # Including tax

class ClientPayments(Base):
    __tablename__ = 'client_payments'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), nullable=False, index=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey('invoices.id', ondelete='CASCADE'), nullable=False, index=True)
    client_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_clients.id', ondelete='SET NULL'), nullable=True)
    
    amount: Mapped[float] = mapped_column(REAL, nullable=False)
    payment_method: Mapped[str] = mapped_column(Text, server_default=text("'Bank Transfer'")) # Bank Transfer, Cash, Card
    reference_number: Mapped[Optional[str]] = mapped_column(Text)
    payment_date: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), nullable=True)

# ============================================================
# Smart Client Intake & E-Signature
# ============================================================
class ClientIntakeForms(Base):
    __tablename__ = 'client_intake_forms'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), nullable=False, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    form_token: Mapped[str] = mapped_column(Text, nullable=False, unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, CheckConstraint('is_active IN (0, 1)'), nullable=False, server_default=text('1'))
    require_signature: Mapped[int] = mapped_column(Integer, CheckConstraint('require_signature IN (0, 1)'), nullable=False, server_default=text('1'))
    default_retainer_text: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), nullable=True)

class IntakeSubmissions(Base):
    __tablename__ = 'intake_submissions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    form_id: Mapped[int] = mapped_column(ForeignKey('client_intake_forms.id', ondelete='CASCADE'), nullable=False, index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), nullable=False, index=True)
    submission_token: Mapped[str] = mapped_column(Text, nullable=False, unique=True, index=True)
    
    # Prospective Client Info
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(Text)
    national_id: Mapped[Optional[str]] = mapped_column(Text)
    
    # Case & Adverse Party Details
    case_type: Mapped[Optional[str]] = mapped_column(Text)
    case_summary: Mapped[str] = mapped_column(Text, nullable=False)
    opposing_party_name: Mapped[Optional[str]] = mapped_column(Text)
    opposing_party_id: Mapped[Optional[str]] = mapped_column(Text)
    
    # Conflict Check Results
    conflict_status: Mapped[str] = mapped_column(Text, server_default=text("'safe'")) # 'safe', 'conflict_detected', 'reviewed'
    conflict_notes: Mapped[Optional[str]] = mapped_column(Text)
    
    # Workflow Status
    status: Mapped[str] = mapped_column(Text, server_default=text("'pending'")) # 'pending', 'approved', 'signed', 'rejected', 'converted'
    converted_client_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_clients.id', ondelete='SET NULL'), nullable=True)
    converted_case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='SET NULL'), nullable=True)
    
    created_at: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)

class RetainerAgreements(Base):
    __tablename__ = 'retainer_agreements'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey('intake_submissions.id', ondelete='CASCADE'), nullable=False, index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), nullable=False, index=True)
    agreement_number: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    agreement_title: Mapped[str] = mapped_column(Text, nullable=False)
    agreement_body: Mapped[str] = mapped_column(Text, nullable=False)
    fee_amount: Mapped[float] = mapped_column(REAL, server_default=text('0.0'))
    
    # E-Signature Details
    signature_base64: Mapped[Optional[str]] = mapped_column(Text) # PNG Base64 Signature
    signer_name: Mapped[Optional[str]] = mapped_column(Text)
    signer_ip: Mapped[Optional[str]] = mapped_column(Text)
    signer_user_agent: Mapped[Optional[str]] = mapped_column(Text)
    is_signed: Mapped[int] = mapped_column(Integer, CheckConstraint('is_signed IN (0, 1)'), nullable=False, server_default=text('0'))
    signed_at: Mapped[Optional[str]] = mapped_column(Text)
    verification_hash: Mapped[Optional[str]] = mapped_column(Text)
    
    created_at: Mapped[str] = mapped_column(Text, server_default=text('CURRENT_TIMESTAMP'))


class LawIncomingCases(Base):
    """
    سجل القضايا والملفات الواردة إلى المكتب
    مقسمة وفق 5 جهات: الشرطة، النيابة العامة، المحكمة الابتدائية، المحكمة الاستئنافية، التنفيذ
    """
    __tablename__ = 'law_incoming_cases'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id', ondelete='CASCADE'), nullable=False, index=True)
    section_key: Mapped[str] = mapped_column(Text, nullable=False, index=True)  # police, prosecution, first_instance, appeal, enforcement
    internal_number: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    # Client & Relations
    client_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_clients.id', ondelete='SET NULL'), nullable=True, index=True)
    client_name: Mapped[Optional[str]] = mapped_column(Text)
    case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='SET NULL'), nullable=True, index=True)
    
    # Reception Info
    reception_date: Mapped[str] = mapped_column(Text, nullable=False)  # YYYY-MM-DD
    status_key: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'under_review'"))  # completed, under_review, incomplete
    subject_description: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), nullable=True)
    assigned_lawyer_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), nullable=True)

    # Shared Classifications & Roles
    case_subject: Mapped[Optional[str]] = mapped_column(Text)
    crime_classification: Mapped[Optional[str]] = mapped_column(Text)
    client_capacity: Mapped[Optional[str]] = mapped_column(Text)

    # 0. New Claim / Lawsuit Intake General Fields (قيد ورفع دعوى جديدة)
    target_authority: Mapped[Optional[str]] = mapped_column(Text)  # police, prosecution, court, enforcement
    opponent_name: Mapped[Optional[str]] = mapped_column(Text, index=True)
    opponent_id_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    opponent_phone: Mapped[Optional[str]] = mapped_column(Text)
    opponent_address: Mapped[Optional[str]] = mapped_column(Text)
    opponent_type: Mapped[Optional[str]] = mapped_column(Text)  # individual, company, government
    poa_number: Mapped[Optional[str]] = mapped_column(Text)
    poa_date: Mapped[Optional[str]] = mapped_column(Text)
    claim_amount: Mapped[Optional[float]] = mapped_column(REAL)
    claim_requests: Mapped[Optional[str]] = mapped_column(Text)
    claim_grounds: Mapped[Optional[str]] = mapped_column(Text)

    # 1. Police section fields (القضايا المعروضة أمام الشرطة)
    police_station: Mapped[Optional[str]] = mapped_column(Text)
    police_report_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    document_date: Mapped[Optional[str]] = mapped_column(Text)
    police_referral_status: Mapped[Optional[str]] = mapped_column(Text)
    incoming_status_at_reception: Mapped[Optional[str]] = mapped_column(Text)

    # 2. Prosecution section fields (القضايا المنظورة أمام النيابة)
    prosecution_name: Mapped[Optional[str]] = mapped_column(Text)
    prosecution_file_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    prosecution_decision_date: Mapped[Optional[str]] = mapped_column(Text)
    prosecutor_member_name: Mapped[Optional[str]] = mapped_column(Text)
    prosecution_disposition: Mapped[Optional[str]] = mapped_column(Text)
    office_position_on_prosecution: Mapped[Optional[str]] = mapped_column(Text)
    final_case_path: Mapped[Optional[str]] = mapped_column(Text)

    # 3. First instance court section fields (القضايا المنظورة أمام المحكمة الابتدائية)
    court_name: Mapped[Optional[str]] = mapped_column(Text)
    court_case_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    case_year: Mapped[Optional[str]] = mapped_column(Text)
    judicial_document_type: Mapped[Optional[str]] = mapped_column(Text)
    court_judge_name: Mapped[Optional[str]] = mapped_column(Text)
    hearing_start_date: Mapped[Optional[str]] = mapped_column(Text)
    case_reserved_for_judgment_date: Mapped[Optional[str]] = mapped_column(Text)
    judgment_date: Mapped[Optional[str]] = mapped_column(Text)
    office_position_on_court: Mapped[Optional[str]] = mapped_column(Text)
    office_position_attachment_path: Mapped[Optional[str]] = mapped_column(Text)

    # 4. Appeal court section fields (القضايا المنظورة أمام محكمة الاستئناف)
    appeal_court_name: Mapped[Optional[str]] = mapped_column(Text)
    appeal_case_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    appeal_year: Mapped[Optional[str]] = mapped_column(Text)
    primary_case_number: Mapped[Optional[str]] = mapped_column(Text)
    primary_judgment_date: Mapped[Optional[str]] = mapped_column(Text)
    appeal_judgment_decision: Mapped[Optional[str]] = mapped_column(Text)
    office_position_on_appeal: Mapped[Optional[str]] = mapped_column(Text)
    appeal_decision_attachment_path: Mapped[Optional[str]] = mapped_column(Text)

    # 5. Supreme court section fields (القضايا المنظورة أمام المحكمة العليا / الطعون بالنقض)
    supreme_court_name: Mapped[Optional[str]] = mapped_column(Text)
    supreme_chamber: Mapped[Optional[str]] = mapped_column(Text)
    cassation_date: Mapped[Optional[str]] = mapped_column(Text)
    appeal_file_dispatch_date: Mapped[Optional[str]] = mapped_column(Text)
    supreme_court_decision: Mapped[Optional[str]] = mapped_column(Text)
    supreme_court_decision_attachment_path: Mapped[Optional[str]] = mapped_column(Text)
    challenged_appeal_judgment: Mapped[Optional[str]] = mapped_column(Text)
    office_position_on_supreme: Mapped[Optional[str]] = mapped_column(Text)
    office_position_supreme_attachment_path: Mapped[Optional[str]] = mapped_column(Text)

    # 6. Enforcement section fields (القضايا المنظورة أمام التنفيذ)
    enforcement_authority: Mapped[Optional[str]] = mapped_column(Text)
    enforcement_file_number: Mapped[Optional[str]] = mapped_column(Text, index=True)
    enforcement_document_type: Mapped[Optional[str]] = mapped_column(Text)
    enforcement_parties: Mapped[Optional[str]] = mapped_column(Text)
    enforcement_document_date: Mapped[Optional[str]] = mapped_column(Text)
    execution_type: Mapped[Optional[str]] = mapped_column(Text)
    execution_subject: Mapped[Optional[str]] = mapped_column(Text)
    execution_authority_name: Mapped[Optional[str]] = mapped_column(Text)
    execution_actions_taken: Mapped[Optional[str]] = mapped_column(Text)
    office_position_on_execution: Mapped[Optional[str]] = mapped_column(Text)
    execution_attachment_path: Mapped[Optional[str]] = mapped_column(Text)

    # Attachments & Lifecycle
    attachments_json: Mapped[Optional[str]] = mapped_column(Text)  # JSON string of uploaded documents list
    is_cancelled: Mapped[int] = mapped_column(Integer, CheckConstraint('is_cancelled IN (0, 1)'), nullable=False, server_default=text('0'))
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, CheckConstraint('is_deleted IN (0, 1)'), nullable=False, server_default=text('0'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    law_client: Mapped[Optional['LawClients']] = relationship('LawClients')
    law_case: Mapped[Optional['LawCases']] = relationship('LawCases')
    created_by: Mapped[Optional['AccessProfiles']] = relationship('AccessProfiles', foreign_keys=[created_by_user_id])
    assigned_lawyer: Mapped[Optional['AccessProfiles']] = relationship('AccessProfiles', foreign_keys=[assigned_lawyer_id])





class LawIncomingCaseSequences(Base):
    """عداد داخلي متزامن لترقيم ملفات الوارد لكل مكتب."""
    __tablename__ = 'law_incoming_case_sequences'

    office_id: Mapped[int] = mapped_column(
        ForeignKey('law_offices.id', ondelete='CASCADE'),
        primary_key=True,
    )
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)


class LawTrustAccounts(Base):
    __tablename__ = 'law_trust_accounts'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    client_id: Mapped[int] = mapped_column(ForeignKey('law_clients.id', ondelete='CASCADE'), index=True)
    case_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_cases.id', ondelete='SET NULL'), index=True)
    account_number: Mapped[str] = mapped_column(Text, nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    bank_name: Mapped[Optional[str]] = mapped_column(Text)
    iban: Mapped[Optional[str]] = mapped_column(EncryptedString)
    currency: Mapped[str] = mapped_column(Text, server_default=text("'SAR'"), nullable=False)
    current_balance: Mapped[float] = mapped_column(REAL, server_default=text('0.0'), nullable=False)
    total_deposited: Mapped[float] = mapped_column(REAL, server_default=text('0.0'), nullable=False)
    total_disbursed: Mapped[float] = mapped_column(REAL, server_default=text('0.0'), nullable=False)
    status_key: Mapped[str] = mapped_column(Text, server_default=text("'active'"), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)
    is_deleted: Mapped[int] = mapped_column(Integer, server_default=text('0'), nullable=False)

    client: Mapped['LawClients'] = relationship('LawClients')
    law_case: Mapped[Optional['LawCases']] = relationship('LawCases')
    transactions: Mapped[List['LawTrustTransactions']] = relationship('LawTrustTransactions', back_populates='trust_account', cascade='all, delete-orphan')


class LawTrustTransactions(Base):
    __tablename__ = 'law_trust_transactions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trust_account_id: Mapped[int] = mapped_column(ForeignKey('law_trust_accounts.id', ondelete='CASCADE'), index=True)
    office_id: Mapped[int] = mapped_column(ForeignKey('law_offices.id'), index=True)
    voucher_number: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    transaction_type: Mapped[str] = mapped_column(Text, nullable=False) # 'deposit', 'disbursement', 'fee_transfer'
    amount: Mapped[float] = mapped_column(REAL, nullable=False)
    balance_after: Mapped[float] = mapped_column(REAL, nullable=False)
    transaction_date: Mapped[str] = mapped_column(Text, nullable=False)
    payment_method: Mapped[Optional[str]] = mapped_column(Text, server_default=text("'bank_transfer'"))
    reference_number: Mapped[Optional[str]] = mapped_column(Text)
    payee_or_payer: Mapped[Optional[str]] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))

    trust_account: Mapped['LawTrustAccounts'] = relationship('LawTrustAccounts', back_populates='transactions')
    creator: Mapped[Optional['AccessProfiles']] = relationship('AccessProfiles', foreign_keys=[created_by_user_id])

# ============================================================
# Waziruk Solo Standalone App — باقة المحامي المستقل ($24.99/mo)
# Isolated from the 3 cloud SaaS tiers.
# ============================================================
class SoloAppSubscriber(Base):
    __tablename__ = 'solo_app_subscribers'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('access_profiles.id', ondelete='SET NULL'), nullable=True, index=True)
    office_id: Mapped[Optional[int]] = mapped_column(ForeignKey('law_offices.id', ondelete='SET NULL'), nullable=True, index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    office_name: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    phone: Mapped[str] = mapped_column(Text, nullable=False, unique=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(Text, unique=True, index=True)
    password_hash: Mapped[Optional[str]] = mapped_column(Text)
    device_id: Mapped[Optional[str]] = mapped_column(Text, index=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"), index=True)  # pending|active|expired|suspended|rejected
    subscription_start: Mapped[Optional[str]] = mapped_column(Text)
    subscription_end: Mapped[Optional[str]] = mapped_column(Text)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    last_check_at: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[str]] = mapped_column(Text)


class SoloRenewalRequest(Base):
    __tablename__ = 'solo_renewal_requests'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subscriber_id: Mapped[int] = mapped_column(ForeignKey('solo_app_subscribers.id', ondelete='CASCADE'), nullable=False, index=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"), index=True)  # pending|approved|rejected
    note: Mapped[Optional[str]] = mapped_column(Text)
    admin_notes: Mapped[Optional[str]] = mapped_column(Text)
    requested_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    reviewed_at: Mapped[Optional[str]] = mapped_column(Text)


class SoloAppRelease(Base):
    __tablename__ = 'solo_app_releases'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_name: Mapped[str] = mapped_column(Text, nullable=False)
    version_code: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    release_notes: Mapped[Optional[str]] = mapped_column(Text)
    apk_filename: Mapped[str] = mapped_column(Text, nullable=False)
    apk_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    sha256: Mapped[Optional[str]] = mapped_column(Text)
    is_latest: Mapped[int] = mapped_column(Integer, CheckConstraint('is_latest IN (0, 1)'), nullable=False, server_default=text('1'))
    email_notified: Mapped[int] = mapped_column(Integer, CheckConstraint('email_notified IN (0, 1)'), nullable=False, server_default=text('0'))
    created_at: Mapped[str] = mapped_column(Text, nullable=False, server_default=text('CURRENT_TIMESTAMP'))


# Import cybersecurity & biller models to register them on Base.metadata
try:
    from . import security_models  # noqa: F401
    from . import biller_models    # noqa: F401
except Exception:
    pass
