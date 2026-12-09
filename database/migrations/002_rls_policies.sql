-- ============================================================================
-- The Lost & Found Detective - Row Level Security & Safe Public Views
-- Migration: 002_rls_policies.sql
-- ============================================================================

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.admin_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lost_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.found_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item_images ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item_matches ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.verification_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.verification_responses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recovery_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_activity_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.categories ENABLE ROW LEVEL SECURITY;

-- Safe public views with security_invoker = true (Postgres 15+); public browsing API serves redacted columns via FastAPI
CREATE OR REPLACE VIEW public.public_lost_items
WITH (security_invoker = true) AS
SELECT
    id,
    title,
    category,
    description,
    color,
    brand,
    distinctive_features_public,
    last_seen_date,
    last_seen_time,
    last_seen_location,
    campus_zone,
    latitude,
    longitude,
    status,
    created_at
FROM public.lost_items
WHERE status <> 'removed';

CREATE OR REPLACE VIEW public.public_found_items
WITH (security_invoker = true) AS
SELECT
    id,
    title,
    category,
    description,
    color,
    brand,
    distinctive_features_public,
    found_date,
    found_time,
    CASE
        WHEN is_valuable_restricted THEN COALESCE(campus_zone, 'Secured Campus Location (Protected)')
        ELSE found_location
    END AS found_location,
    campus_zone,
    is_valuable_restricted,
    status,
    created_at
FROM public.found_items
WHERE status <> 'removed';

GRANT SELECT ON public.public_lost_items TO anon, authenticated;
GRANT SELECT ON public.public_found_items TO anon, authenticated;

-- 1. profiles
CREATE POLICY "profiles_select_own_or_admin"
    ON public.profiles FOR SELECT TO authenticated
    USING (
        (select auth.uid()) = id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

CREATE POLICY "profiles_insert_own"
    ON public.profiles FOR INSERT TO authenticated
    WITH CHECK ((select auth.uid()) = id);

CREATE POLICY "profiles_update_own"
    ON public.profiles FOR UPDATE TO authenticated
    USING ((select auth.uid()) = id)
    WITH CHECK ((select auth.uid()) = id);

-- 2. admin_roles
CREATE POLICY "admin_roles_select_own"
    ON public.admin_roles FOR SELECT TO authenticated
    USING ((select auth.uid()) = user_id);

-- 3. lost_items
CREATE POLICY "lost_items_select_owner_or_admin"
    ON public.lost_items FOR SELECT TO authenticated
    USING (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

CREATE POLICY "lost_items_insert_own"
    ON public.lost_items FOR INSERT TO authenticated
    WITH CHECK ((select auth.uid()) = user_id);

CREATE POLICY "lost_items_update_own_or_admin"
    ON public.lost_items FOR UPDATE TO authenticated
    USING (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    )
    WITH CHECK (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

CREATE POLICY "lost_items_delete_own_or_admin"
    ON public.lost_items FOR DELETE TO authenticated
    USING (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

-- 4. found_items
CREATE POLICY "found_items_select_owner_or_admin"
    ON public.found_items FOR SELECT TO authenticated
    USING (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

CREATE POLICY "found_items_insert_own"
    ON public.found_items FOR INSERT TO authenticated
    WITH CHECK ((select auth.uid()) = user_id);

CREATE POLICY "found_items_update_own_or_admin"
    ON public.found_items FOR UPDATE TO authenticated
    USING (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    )
    WITH CHECK (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

CREATE POLICY "found_items_delete_own_or_admin"
    ON public.found_items FOR DELETE TO authenticated
    USING (
        (select auth.uid()) = user_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

-- 5. item_images
CREATE POLICY "item_images_select_public"
    ON public.item_images FOR SELECT TO anon, authenticated
    USING (TRUE);

CREATE POLICY "item_images_insert_own"
    ON public.item_images FOR INSERT TO authenticated
    WITH CHECK ((select auth.uid()) = uploaded_by);

CREATE POLICY "item_images_delete_own_or_admin"
    ON public.item_images FOR DELETE TO authenticated
    USING (
        (select auth.uid()) = uploaded_by
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

-- 6. item_matches
CREATE POLICY "item_matches_select_involved_or_admin"
    ON public.item_matches FOR SELECT TO authenticated
    USING (
        EXISTS (SELECT 1 FROM public.lost_items li WHERE li.id = lost_item_id AND li.user_id = (select auth.uid()))
        OR EXISTS (SELECT 1 FROM public.found_items fi WHERE fi.id = found_item_id AND fi.user_id = (select auth.uid()))
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

-- 7. verification_questions
CREATE POLICY "verification_questions_select_claimant_or_admin"
    ON public.verification_questions FOR SELECT TO authenticated
    USING (
        (select auth.uid()) = claimant_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

-- 8. verification_responses
CREATE POLICY "verification_responses_select_claimant_or_admin"
    ON public.verification_responses FOR SELECT TO authenticated
    USING (
        (select auth.uid()) = claimant_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

CREATE POLICY "verification_responses_insert_claimant"
    ON public.verification_responses FOR INSERT TO authenticated
    WITH CHECK ((select auth.uid()) = claimant_id);

-- 9. recovery_requests
CREATE POLICY "recovery_requests_select_parties_or_admin"
    ON public.recovery_requests FOR SELECT TO authenticated
    USING (
        (select auth.uid()) = lost_owner_id
        OR (select auth.uid()) = finder_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

CREATE POLICY "recovery_requests_update_parties_or_admin"
    ON public.recovery_requests FOR UPDATE TO authenticated
    USING (
        (select auth.uid()) = lost_owner_id
        OR (select auth.uid()) = finder_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    )
    WITH CHECK (
        (select auth.uid()) = lost_owner_id
        OR (select auth.uid()) = finder_id
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
    );

-- 10. notifications
CREATE POLICY "notifications_select_own"
    ON public.notifications FOR SELECT TO authenticated
    USING ((select auth.uid()) = user_id);

CREATE POLICY "notifications_update_own"
    ON public.notifications FOR UPDATE TO authenticated
    USING ((select auth.uid()) = user_id)
    WITH CHECK ((select auth.uid()) = user_id);

-- 11. agent_activity_logs
CREATE POLICY "agent_activity_logs_select_auth"
    ON public.agent_activity_logs FOR SELECT TO authenticated
    USING (
        is_demo = TRUE
        OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
        OR EXISTS (SELECT 1 FROM public.lost_items li WHERE li.id = trigger_item_id AND li.user_id = (select auth.uid()))
        OR EXISTS (SELECT 1 FROM public.found_items fi WHERE fi.id = trigger_item_id AND fi.user_id = (select auth.uid()))
    );

-- 12. audit_logs
CREATE POLICY "audit_logs_select_admin"
    ON public.audit_logs FOR SELECT TO authenticated
    USING (EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid())));

-- 13. categories
CREATE POLICY "categories_select_public"
    ON public.categories FOR SELECT TO anon, authenticated
    USING (TRUE);

CREATE POLICY "categories_admin_manage"
    ON public.categories FOR ALL TO authenticated
    USING (EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid())))
    WITH CHECK (EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid())));
