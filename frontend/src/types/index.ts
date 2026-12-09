export type UserRole = 'user' | 'moderator' | 'admin';

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  organization: string;
  student_id?: string | null;
  avatar_url?: string | null;
  role: UserRole;
  created_at?: string;
}

export type ItemCategory =
  | 'Wallet'
  | 'Student ID'
  | 'Phone'
  | 'Laptop'
  | 'Keys'
  | 'Earphones'
  | 'Watch'
  | 'Bag'
  | 'Book'
  | 'Water Bottle'
  | 'Glasses'
  | 'Other';

export const ITEM_CATEGORIES: ItemCategory[] = [
  'Wallet',
  'Student ID',
  'Phone',
  'Laptop',
  'Keys',
  'Earphones',
  'Watch',
  'Bag',
  'Book',
  'Water Bottle',
  'Glasses',
  'Other',
];

export const CAMPUS_ZONES = [
  'Central Library',
  'Student Union',
  'Science Building',
  'Engineering Hall',
  'Dining Commons',
  'Athletic Complex',
  'North Dorms',
  'Lecture Hall B',
];

export interface ItemImage {
  id: string;
  item_type: 'lost' | 'found';
  item_id: string;
  public_url: string;
  mime_type: string;
  file_size: number;
  ai_vision_analysis?: Record<string, unknown>;
}

export interface ItemRecord {
  id: string;
  user_id?: string;
  item_type?: 'lost' | 'found';
  title: string;
  category: ItemCategory;
  description: string;
  color: string;
  brand?: string | null;
  distinctive_features_public?: string | null;
  private_verification_details?: string | null;
  last_seen_date?: string;
  last_seen_time?: string | null;
  last_seen_location?: string;
  found_date?: string;
  found_time?: string | null;
  found_location?: string;
  campus_zone?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  additional_info?: string | null;
  additional_observations?: string | null;
  is_valuable_restricted?: boolean;
  ai_extracted_features?: {
    detected_category?: string;
    main_color?: string;
    brand?: string | null;
    visual_characteristics?: string[];
    confidence_level?: string;
    analysis_mode?: string;
  };
  status: string;
  is_demo?: boolean;
  images: ItemImage[];
  created_at: string;
}

export interface ItemMatch {
  id: string;
  lost_item_id: string;
  found_item_id: string;
  visual_score: number;
  description_score: number;
  category_color_score: number;
  location_score: number;
  time_score: number;
  overall_score: number;
  confidence_level: 'Low' | 'Medium' | 'High';
  matching_reasons: string[];
  conflicting_info: string[];
  recommendation: string;
  status: string;
  is_demo: boolean;
  lost_item?: ItemRecord | null;
  found_item?: ItemRecord | null;
  verification_status?: string | null;
  verification_decision?: string | null;
  recovery_status?: string | null;
  recovery_id?: string | null;
  created_at: string;
}

export interface VerificationQuestion {
  id: string;
  prompt: string;
  hint?: string;
}

export interface VerificationRecord {
  id: string;
  match_id: string;
  claimant_id: string;
  questions: VerificationQuestion[];
  generated_by_agent: string;
  status: string;
  created_at: string;
}

export interface VerificationResponseRecord {
  id: string;
  question_id: string;
  match_id: string;
  claimant_id: string;
  answers: Array<{ question_id: string; answer: string }>;
  ai_evaluation_score: number;
  ai_evaluation_notes: string;
  suspicious_flags: string[];
  reviewer_decision: 'pending' | 'approved' | 'rejected' | 'disputed';
  created_at: string;
}

export type RecoveryStatus =
  | 'Match Found'
  | 'Awaiting Verification'
  | 'Verification In Progress'
  | 'Verification Approved'
  | 'Handover Scheduled'
  | 'Successfully Recovered'
  | 'Rejected'
  | 'Disputed';

export interface RecoveryRecord {
  id: string;
  match_id: string;
  lost_owner_id: string;
  finder_id: string;
  status: RecoveryStatus;
  handover_location_private?: string | null;
  handover_scheduled_at?: string | null;
  owner_confirmed: boolean;
  finder_confirmed: boolean;
  dispute_reason?: string | null;
  admin_resolution_notes?: string | null;
  item_title?: string;
  category?: string;
  overall_score?: number;
  confidence_level?: string;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  match_id?: string | null;
  event_type: string;
  title: string;
  message: string;
  channel: string;
  is_read: boolean;
  created_at: string;
}

export interface AgentStatusCard {
  agent_name: string;
  agent_role: string;
  description: string;
  status: 'Waiting' | 'Processing' | 'Completed' | 'Needs Review' | 'Failed';
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown>;
  duration_ms: number;
  needs_human_approval: boolean;
  is_demo: boolean;
  last_run_at?: string | null;
}

export interface AgentTimelineEvent {
  id: string;
  run_id: string;
  agent_name: string;
  agent_role: string;
  step_order: number;
  status: 'Waiting' | 'Processing' | 'Completed' | 'Needs Review' | 'Failed';
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown>;
  duration_ms: number;
  needs_human_approval: boolean;
  is_demo: boolean;
  created_at: string;
}

export interface RuntimeStatus {
  mode: 'production' | 'demo_local';
  database_provider: string;
  auth_provider: string;
  storage_provider: string;
  ai_provider: string;
  gemini_configured: boolean;
  supabase_configured: boolean;
}
