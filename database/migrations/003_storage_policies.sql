-- ============================================================================
-- The Lost & Found Detective - Supabase Storage Bucket & Policies
-- Migration: 003_storage_policies.sql
-- ============================================================================

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'item-images',
    'item-images',
    TRUE,
    10485760,
    ARRAY['image/jpeg', 'image/jpg', 'image/png', 'image/webp']
)
ON CONFLICT (id) DO UPDATE SET
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;

CREATE POLICY "item_images_bucket_public_read"
    ON storage.objects FOR SELECT
    USING (bucket_id = 'item-images');

CREATE POLICY "item_images_bucket_insert_own"
    ON storage.objects FOR INSERT TO authenticated
    WITH CHECK (
        bucket_id = 'item-images'
        AND (storage.foldername(name))[1] = (select auth.uid())::text
    );

CREATE POLICY "item_images_bucket_update_own"
    ON storage.objects FOR UPDATE TO authenticated
    USING (
        bucket_id = 'item-images'
        AND (storage.foldername(name))[1] = (select auth.uid())::text
    )
    WITH CHECK (
        bucket_id = 'item-images'
        AND (storage.foldername(name))[1] = (select auth.uid())::text
    );

CREATE POLICY "item_images_bucket_delete_own_or_admin"
    ON storage.objects FOR DELETE TO authenticated
    USING (
        bucket_id = 'item-images'
        AND (
            (storage.foldername(name))[1] = (select auth.uid())::text
            OR EXISTS (SELECT 1 FROM public.admin_roles ar WHERE ar.user_id = (select auth.uid()))
        )
    );
