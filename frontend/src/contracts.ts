export interface Label {
  id: number;
  name: string;
  is_active: boolean;
}
export interface LibraryItem {
  id: number;
  filename: string;
  file_type: string;
  favorite: boolean;
  folder: string | null;
  snippet?: string | null;
  created_at: string;
  status: "uploaded" | "extracting" | "extracted" | "failed";
  labels: Array<Pick<Label, "id" | "name"> & { label_set_id: number }>;
}
export type Outcome =
  "undone" | "pending" | "done" | "changed" | "unavailable" | "failed";
type Snapshot = { folder: string | null; labels: string[] };
export interface Plan {
  id: string;
  state:
    | "draft"
    | "confirmed"
    | "running"
    | "partial"
    | "undone"
    | "done"
    | "expired"
    | "cancelled";
  version: string;
  key: string | null;
  expires: number;
  can_undo: boolean;
  success: number;
  results: Record<string, Outcome>;
  preview?: {
    group: string;
    create_label: string | null;
    items: Array<{
      id: number;
      filename: string;
      before: Snapshot;
      after: Snapshot;
      actions: string[];
    }>;
  } | null;
}
export interface PlanRequest {
  query: string;
  label_set_id: number;
  label: string | null;
  folder: string | null;
  document_ids: number[];
}
export type Confirm = { version: string; document_ids: number[] };
export type Execute = { version: string; key: string };
