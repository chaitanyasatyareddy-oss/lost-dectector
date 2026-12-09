-- ============================================================================
-- The Lost & Found Detective - Initial PostgreSQL / Supabase Schema
-- Migration: 001_initial_schema.sql
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Shared updated_at trigger function
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- 1. profiles
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    organization TEXT NOT NULL DEFAULT 'State University Campus',
    student_id TEXT,
    avatar_url TEXT,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'moderator', 'admin')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_profiles_updated_at
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 2. admin_roles (RBAC table - never trust user_metadata for admin checks)
CREATE TABLE IF NOT EXISTS public.admin_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    role_name TEXT NOT NULL CHECK (role_name IN ('admin', 'moderator', 'security_officer')),
    granted_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, role_name)
);

-- 3. lost_items
CREATE TABLE IF NOT EXISTS public.lost_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN (
        'Wallet', 'Student ID', 'Phone', 'Laptop', 'Keys', 'Earphones',
        'Watch', 'Bag', 'Book', 'Water Bottle', 'Glasses', 'Other'
    )),
    description TEXT NOT NULL,
    color TEXT NOT NULL,
    brand TEXT,
    distinctive_features_public TEXT,
    private_verification_details TEXT,
    last_seen_date DATE NOT NULL,
    last_seen_time TIME,
    last_seen_location TEXT NOT NULL,
    campus_zone TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    additional_info TEXT,
    ai_extracted_features JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN (
        'open', 'match_found', 'verification_in_progress', 'recovered', 'closed', 'removed'
    )),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_lost_items_updated_at
    BEFORE UPDATE ON public.lost_items
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 4. found_items
CREATE TABLE IF NOT EXISTS public.found_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN (
        'Wallet', 'Student ID', 'Phone', 'Laptop', 'Keys', 'Earphones',
        'Watch', 'Bag', 'Book', 'Water Bottle', 'Glasses', 'Other'
    )),
    description TEXT NOT NULL,
    color TEXT NOT NULL,
    brand TEXT,
    distinctive_features_public TEXT,
    private_verification_details TEXT,
    found_date DATE NOT NULL,
    found_time TIME,
    found_location TEXT NOT NULL,
    campus_zone TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    additional_observations TEXT,
    ai_extracted_features JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_valuable_restricted BOOLEAN NOT NULL DEFAULT FALSE,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN (
        'open', 'match_found', 'verification_in_progress', 'recovered', 'closed', 'removed'
    )),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_found_items_updated_at
    BEFORE UPDATE ON public.found_items
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 5. item_images
CREATE TABLE IF NOT EXISTS public.item_images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
    item_id UUID NOT NULL,
    storage_path TEXT NOT NULL,
    public_url TEXT NOT NULL,
    mime_type TEXT NOT NULL CHECK (mime_type IN ('image/jpeg', 'image/jpg', 'image/png', 'image/webp')),
    file_size BIGINT NOT NULL CHECK (file_size > 0 AND file_size <= 10485760),
    ai_vision_analysis JSONB NOT NULL DEFAULT '{}'::jsonb,
    uploaded_by UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. item_matches
CREATE TABLE IF NOT EXISTS public.item_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lost_item_id UUID NOT NULL REFERENCES public.lost_items(id) ON DELETE CASCADE,
    found_item_id UUID NOT NULL REFERENCES public.found_items(id) ON DELETE CASCADE,
    visual_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (visual_score >= 0 AND visual_score <= 100),
    description_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (description_score >= 0 AND description_score <= 100),
    category_color_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (category_color_score >= 0 AND category_color_score <= 100),
    location_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (location_score >= 0 AND location_score <= 100),
    time_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (time_score >= 0 AND time_score <= 100),
    overall_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (overall_score >= 0 AND overall_score <= 100),
    confidence_level TEXT NOT NULL CHECK (confidence_level IN ('Low', 'Medium', 'High')),
    matching_reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    conflicting_info JSONB NOT NULL DEFAULT '[]'::jsonb,
    recommendation TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'verification_started', 'verified', 'rejected', 'reported_incorrect', 'recovered'
    )),
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (lost_item_id, found_item_id)
);

CREATE TRIGGER trg_item_matches_updated_at
    BEFORE UPDATE ON public.item_matches
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 7. verification_questions
CREATE TABLE IF NOT EXISTS public.verification_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    match_id UUID NOT NULL REFERENCES public.item_matches(id) ON DELETE CASCADE,
    claimant_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    questions JSONB NOT NULL DEFAULT '[]'::jsonb,
    expected_answer_criteria JSONB NOT NULL DEFAULT '[]'::jsonb,
    generated_by_agent TEXT NOT NULL DEFAULT 'OwnershipVerificationAgent',
    status TEXT NOT NULL DEFAULT 'awaiting_answers' CHECK (status IN (
        'awaiting_answers', 'submitted', 'approved', 'needs_admin_review', 'rejected'
    )),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. verification_responses
CREATE TABLE IF NOT EXISTS public.verification_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID NOT NULL REFERENCES public.verification_questions(id) ON DELETE CASCADE,
    match_id UUID NOT NULL REFERENCES public.item_matches(id) ON DELETE CASCADE,
    claimant_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    answers JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_evaluation_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (ai_evaluation_score >= 0 AND ai_evaluation_score <= 100),
    ai_evaluation_notes TEXT,
    suspicious_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
    reviewer_decision TEXT NOT NULL DEFAULT 'pending' CHECK (reviewer_decision IN (
        'pending', 'approved', 'rejected', 'disputed'
    )),
    reviewed_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. recovery_requests
CREATE TABLE IF NOT EXISTS public.recovery_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    match_id UUID NOT NULL UNIQUE REFERENCES public.item_matches(id) ON DELETE CASCADE,
    lost_owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    finder_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'Match Found' CHECK (status IN (
        'Match Found',
        'Awaiting Verification',
        'Verification In Progress',
        'Verification Approved',
        'Handover Scheduled',
        'Successfully Recovered',
        'Rejected',
        'Disputed'
    )),
    handover_location_private TEXT,
    handover_scheduled_at TIMESTAMPTZ,
    owner_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    finder_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    dispute_reason TEXT,
    admin_resolution_notes TEXT,
    resolved_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_recovery_requests_updated_at
    BEFORE UPDATE ON public.recovery_requests
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 10. notifications
CREATE TABLE IF NOT EXISTS public.notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    match_id UUID REFERENCES public.item_matches(id) ON DELETE SET NULL,
    event_type TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    channel TEXT NOT NULL DEFAULT 'in_app' CHECK (channel IN ('in_app', 'email', 'sms')),
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    dedup_key TEXT UNIQUE,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. agent_activity_logs
CREATE TABLE IF NOT EXISTS public.agent_activity_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL,
    trigger_item_type TEXT CHECK (trigger_item_type IN ('lost', 'found', 'verification', 'recovery', 'demo')),
    trigger_item_id UUID,
    agent_name TEXT NOT NULL,
    agent_role TEXT NOT NULL,
    step_order INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL CHECK (status IN ('Waiting', 'Processing', 'Completed', 'Needs Review', 'Failed')),
    input_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    output_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    needs_human_approval BOOLEAN NOT NULL DEFAULT FALSE,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. audit_logs
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id UUID,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. categories
CREATE TABLE IF NOT EXISTS public.categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Note: lost_items.category and found_items.category allow admin-managed categories.

-- Indexes
CREATE INDEX IF NOT EXISTS idx_lost_items_user_status ON public.lost_items (user_id, status);
CREATE INDEX IF NOT EXISTS idx_lost_items_category_date ON public.lost_items (category, last_seen_date DESC);
CREATE INDEX IF NOT EXISTS idx_lost_items_created ON public.lost_items (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_found_items_user_status ON public.found_items (user_id, status);
CREATE INDEX IF NOT EXISTS idx_found_items_category_date ON public.found_items (category, found_date DESC);
CREATE INDEX IF NOT EXISTS idx_found_items_created ON public.found_items (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_item_images_lookup ON public.item_images (item_type, item_id);
CREATE INDEX IF NOT EXISTS idx_item_matches_lost ON public.item_matches (lost_item_id, overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_item_matches_found ON public.item_matches (found_item_id, overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_verification_questions_match ON public.verification_questions (match_id, claimant_id);
CREATE INDEX IF NOT EXISTS idx_verification_responses_match ON public.verification_responses (match_id, reviewer_decision);
CREATE INDEX IF NOT EXISTS idx_recovery_requests_parties ON public.recovery_requests (lost_owner_id, finder_id, status);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON public.notifications (user_id, is_read, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_agent_logs_run ON public.agent_activity_logs (run_id, step_order);
CREATE INDEX IF NOT EXISTS idx_agent_logs_created ON public.agent_activity_logs (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor ON public.audit_logs (actor_id, created_at DESC);
