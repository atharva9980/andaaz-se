const BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://localhost:8000"
).replace(/\/$/, "");

const API = `${BASE_URL}/api/recipes`;

export interface Question {
  question_id: string;
  question: string;
}

export interface Ingredient {
  name: string;
  quantity?: string | number | null | Record<string, unknown>;
  unit?: string;
  quantity_source?: string;
}

export interface ReferenceFrame {
  frame_id: string;
  timestamp: number;
  image_url?: string;
  s3_key?: string;
}

export interface Step {
  step_id: number;
  instruction: string;
  target_state?: string;
  start_time?: number;
  end_time?: number;
  reference_frame?: ReferenceFrame;
  original_instructions?: string[];
}

export interface Recipe {
  recipe_id: string;
  title: string;
  description?: string;
  recipe_status?: string;
  ingredients?: Ingredient[];
  steps?: Step[];
  questions?: Question[];
  video_url?: string;
}

export interface RecipeSummary {
  recipe_id: string;
  title: string;
  created_at: string;
  status: string;
}

export interface Verification {
  step_id: number;
  verification: {
    status: "MATCH" | "ADJUST" | "UNCERTAIN";
    observation: string;
    differences: string[];
    recommendation: string;
  };
  reference_image_url?: string;
}

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {

  const response = await fetch(
    `${API}${path}`,
    options
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || data)
    );
  }

  return data as T;
}

export async function uploadRecipe(
  video: File,
  title: string
) {

  const formData = new FormData();

  formData.append("video", video);
  formData.append("title", title);

  return request<{
    recipe_id: string;
    status: string;
  }>("/upload", {
    method: "POST",
    body: formData,
  });
}

export function getStatus(id: string) {

  return request<{
    status: string;
    error?: string;
  }>(`/${id}/status`);
}

export function analyzeRecipe(id: string) {

  return request<unknown>(
    `/${id}/analyze`,
    { method: "POST" }
  );
}

export function generateDraft(id: string) {

  return request<Recipe>(
    `/${id}/draft`,
    { method: "POST" }
  );
}

export function finalizeRecipe(
  id: string,
  answers: Record<string, string>
) {

  return request<Recipe>(
    `/${id}/finalize`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ answers }),
    }
  );
}

export function listRecipes() {

  return request<{
    total: number;
    recipes: RecipeSummary[];
  }>("/");
}

export function getRecipe(id: string) {

  return request<Recipe>(`/${id}/recipe`);
}

export function verifyStep(
  id: string,
  stepId: number,
  image: File
) {

  const formData = new FormData();

  formData.append("image", image);

  return request<Verification>(
    `/${id}/steps/${stepId}/verify`,
    {
      method: "POST",
      body: formData,
    }
  );
}