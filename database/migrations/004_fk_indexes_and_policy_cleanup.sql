-- ============================================================================
-- The Lost & Found Detective - Foreign Key Indexes & Policy Cleanup
-- Migration: 004_fk_indexes_and_policy_cleanup.sql
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_admin_roles_granted_by ON public.admin_roles (granted_by);
CREATE INDEX IF NOT EXISTS idx_notifications_match_id ON public.notifications (match_id);
CREATE INDEX IF NOT EXISTS idx_recovery_requests_finder ON public.recovery_requests (finder_id);
CREATE INDEX IF NOT EXISTS idx_recovery_requests_resolved_by ON public.recovery_requests (resolved_by);
CREATE INDEX IF NOT EXISTS idx_verification_questions_claimant ON public.verification_questions (claimant_id);
CREATE INDEX IF NOT EXISTS idx_verification_responses_reviewed_by ON public.verification_responses (reviewed_by);

-- Avoid multiple permissive SELECT policies on public.categories
DROP POLICY IF EXISTS "categories_admin_manage" ON public.categories;

CREATE POLICY "categories_admin_insert"
    ON public.categories FOR INSERT TO authenticated
    WITH CHECK (EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid())));

CREATE POLICY "categories_admin_update"
    ON public.categories FOR UPDATE TO authenticated
    USING (EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid())))
    WITH CHECK (EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid())));

CREATE POLICY "categories_admin_delete"
    ON public.categories FOR DELETE TO authenticated
    USING (EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid())));
