/** Mirrors backend schemas. Consider generating from /openapi.json as the API grows. */
export interface Page<T> { items: T[]; total: number; limit: number; offset: number }
export type Row = { id: string } & Record<string, unknown>;
export interface Me { id: string; email: string; full_name: string; roles: string[]; permissions: string[] }
export interface DashboardSummary {
  available_properties: number; open_leads: number; active_deals: number; overdue_tasks: number;
  viewings_next_7_days: number; open_pending_questions: number;
}
export interface Client { id: string; full_name: string; phone: string | null; client_types: string[]; telegram_username: string | null }
export interface Requirement { id: string; listing_type: string; max_price: string | null; max_monthly_rent: string | null; cities: string[]; currency: string }
export interface Lead { id: string; stage: string; source: string; budget_max: string | null; currency: string; qualification_score: number | null }
export interface Activity { id: string; type: string; subject: string | null; body: string | null; occurred_at: string }
export interface Task { id: string; title: string; status: string; due_at: string | null }
export interface ClientProfile { client: Client; requirements: Requirement[]; leads: Lead[]; activities: Activity[]; open_tasks: Task[] }
export interface PendingQuestion { id: string; question: string; status: string }
export interface AgentResult { run_id: string; status: string; answer: string | null; pending_question_id: string | null }
