export type BBox = {
  x: number;
  y: number;
  width: number;
  height: number;
};

export type Episode = {
  id: string;
  object_id: string;
  object_name: string;
  crop_url: string;
  full_image_url: string;
  bbox: BBox;
  timestamp: string;
  room: string | null;
  location: string | null;
  nearby_objects: string | null;
  scene_notes: string | null;
  confidence: number;
  embedding_provider: string;
};

export type MemoryObject = {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
  episode_count: number;
  last_seen: string | null;
  last_thumbnail_url: string | null;
  room: string | null;
  location: string | null;
  scene_notes: string | null;
};

export type RememberResponse = {
  object: MemoryObject;
  episode: Episode;
};

export type FindResult = {
  episode: Episode;
  score: number;
  match_reason: string;
};

export type FindResponse = {
  query: string | null;
  embedding_provider: string;
  results: FindResult[];
};

