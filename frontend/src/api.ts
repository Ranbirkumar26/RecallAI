import type { Episode, FindResponse, MemoryObject, RememberResponse } from "./types";

const API_BASE = import.meta.env.VITE_API_URL?.replace(/\/$/, "") ?? "";

export function apiUrl(path: string): string {
  if (!API_BASE) {
    return path;
  }
  return `${API_BASE}${path}`;
}

async function parseJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(error.detail || "RecallAI request failed.");
  }
  return response.json() as Promise<T>;
}

export async function getObjects(): Promise<MemoryObject[]> {
  return parseJson<MemoryObject[]>(await fetch(apiUrl("/api/objects")));
}

export async function getTimeline(objectId: string): Promise<Episode[]> {
  return parseJson<Episode[]>(await fetch(apiUrl(`/api/objects/${objectId}/timeline`)));
}

export async function rememberObject(formData: FormData): Promise<RememberResponse> {
  return parseJson<RememberResponse>(
    await fetch(apiUrl("/api/remember"), {
      method: "POST",
      body: formData,
    }),
  );
}

export async function findObjects(formData: FormData): Promise<FindResponse> {
  return parseJson<FindResponse>(
    await fetch(apiUrl("/api/find"), {
      method: "POST",
      body: formData,
    }),
  );
}

