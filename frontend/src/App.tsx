import { ChangeEvent, FormEvent, PointerEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  Box,
  Camera,
  Clock3,
  Crosshair,
  ImagePlus,
  ListRestart,
  Loader2,
  MapPin,
  Play,
  Save,
  Search,
  Sparkles,
  Upload,
} from "lucide-react";

import { findObjects, getObjects, getTimeline, rememberObject, apiUrl } from "./api";
import type { BBox, Episode, FindResult, MemoryObject } from "./types";

const fullFrameBox: BBox = { x: 0, y: 0, width: 1, height: 1 };

function formatDate(value: string | null): string {
  if (!value) {
    return "No sightings yet";
  }
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(value));
}

function mediaSrc(path: string | null): string {
  if (!path) {
    return "";
  }
  return path.startsWith("/api") ? apiUrl(path) : path;
}

function scoreLabel(score: number): string {
  return `${Math.round(score * 100)}%`;
}

type BBoxEditorProps = {
  imageUrl: string | null;
  bbox: BBox;
  onChange: (bbox: BBox) => void;
};

function BBoxEditor({ imageUrl, bbox, onChange }: BBoxEditorProps) {
  const stageRef = useRef<HTMLDivElement | null>(null);
  const dragStart = useRef<{ x: number; y: number } | null>(null);

  const pointForEvent = (event: PointerEvent<HTMLDivElement>) => {
    const rect = stageRef.current?.getBoundingClientRect();
    if (!rect) {
      return { x: 0, y: 0 };
    }
    return {
      x: Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)),
      y: Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height)),
    };
  };

  const beginDraw = (event: PointerEvent<HTMLDivElement>) => {
    if (!imageUrl) {
      return;
    }
    event.currentTarget.setPointerCapture(event.pointerId);
    const point = pointForEvent(event);
    dragStart.current = point;
    onChange({ x: point.x, y: point.y, width: 0.01, height: 0.01 });
  };

  const updateDraw = (event: PointerEvent<HTMLDivElement>) => {
    if (!dragStart.current) {
      return;
    }
    const current = pointForEvent(event);
    const start = dragStart.current;
    onChange({
      x: Math.min(start.x, current.x),
      y: Math.min(start.y, current.y),
      width: Math.max(0.01, Math.abs(current.x - start.x)),
      height: Math.max(0.01, Math.abs(current.y - start.y)),
    });
  };

  const endDraw = (event: PointerEvent<HTMLDivElement>) => {
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    dragStart.current = null;
  };

  return (
    <div className="bbox-shell">
      {imageUrl ? (
        <div
          ref={stageRef}
          className="bbox-stage"
          onPointerDown={beginDraw}
          onPointerMove={updateDraw}
          onPointerUp={endDraw}
          onPointerCancel={endDraw}
          role="img"
          aria-label="Selected image with object bounding box"
        >
          <img src={imageUrl} alt="Object memory source" draggable={false} />
          <div
            className="bbox-overlay"
            style={{
              left: `${bbox.x * 100}%`,
              top: `${bbox.y * 100}%`,
              width: `${bbox.width * 100}%`,
              height: `${bbox.height * 100}%`,
            }}
          />
          <div className="bbox-hint">Drag across the object to isolate its visual memory.</div>
        </div>
      ) : (
        <div className="visual-empty">
          <Crosshair size={44} />
          <span>Start camera or upload an image to create a memory.</span>
        </div>
      )}
    </div>
  );
}

function App() {
  const [objects, setObjects] = useState<MemoryObject[]>([]);
  const [selectedObjectId, setSelectedObjectId] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<Episode[]>([]);
  const [findResults, setFindResults] = useState<FindResult[]>([]);
  const [objectName, setObjectName] = useState("");
  const [room, setRoom] = useState("");
  const [location, setLocation] = useState("");
  const [nearbyObjects, setNearbyObjects] = useState("");
  const [sceneNotes, setSceneNotes] = useState("");
  const [rememberFile, setRememberFile] = useState<File | null>(null);
  const [rememberPreview, setRememberPreview] = useState<string | null>(null);
  const [bbox, setBbox] = useState<BBox>(fullFrameBox);
  const [query, setQuery] = useState("");
  const [searchFile, setSearchFile] = useState<File | null>(null);
  const [searchPreview, setSearchPreview] = useState<string | null>(null);
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [status, setStatus] = useState("Ready to build a visual memory.");
  const [isRemembering, setIsRemembering] = useState(false);
  const [isSearching, setIsSearching] = useState(false);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const selectedObject = useMemo(
    () => objects.find((object) => object.id === selectedObjectId) ?? objects[0] ?? null,
    [objects, selectedObjectId],
  );

  const loadObjects = async () => {
    const nextObjects = await getObjects();
    setObjects(nextObjects);
    if (!selectedObjectId && nextObjects[0]) {
      setSelectedObjectId(nextObjects[0].id);
    }
  };

  useEffect(() => {
    loadObjects().catch((error) => setStatus(error.message));
  }, []);

  useEffect(() => {
    const id = selectedObjectId ?? objects[0]?.id;
    if (!id) {
      setTimeline([]);
      return;
    }
    getTimeline(id)
      .then(setTimeline)
      .catch(() => setTimeline([]));
  }, [objects, selectedObjectId]);

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      if (rememberPreview) {
        URL.revokeObjectURL(rememberPreview);
      }
      if (searchPreview) {
        URL.revokeObjectURL(searchPreview);
      }
    };
  }, [rememberPreview, searchPreview]);

  const setRememberImage = (file: File) => {
    if (rememberPreview) {
      URL.revokeObjectURL(rememberPreview);
    }
    setRememberFile(file);
    setRememberPreview(URL.createObjectURL(file));
    setBbox(fullFrameBox);
  };

  const setSearchImage = (file: File | null) => {
    if (searchPreview) {
      URL.revokeObjectURL(searchPreview);
    }
    setSearchFile(file);
    setSearchPreview(file ? URL.createObjectURL(file) : null);
  };

  const handleRememberUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      setRememberImage(file);
      setStatus("Image loaded. Draw a box around the object or keep the full frame.");
    }
  };

  const handleSearchUpload = (event: ChangeEvent<HTMLInputElement>) => {
    setSearchImage(event.target.files?.[0] ?? null);
  };

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setIsCameraActive(true);
      setStatus("Camera is live. Capture a frame when the object is visible.");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Camera could not be started.");
    }
  };

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setIsCameraActive(false);
  };

  const captureFrame = async () => {
    const video = videoRef.current;
    if (!video || video.videoWidth === 0) {
      setStatus("Camera is still warming up.");
      return;
    }
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext("2d");
    if (!context) {
      setStatus("Could not capture camera frame.");
      return;
    }
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.92));
    if (!blob) {
      setStatus("Could not encode camera frame.");
      return;
    }
    setRememberImage(new File([blob], `recallai-${Date.now()}.jpg`, { type: "image/jpeg" }));
    setStatus("Frame captured. Draw a box around the object to remember.");
  };

  const submitRemember = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!rememberFile) {
      setStatus("Add an image before saving a memory.");
      return;
    }
    setIsRemembering(true);
    setStatus("Encoding object memory...");
    try {
      const formData = new FormData();
      formData.append("image", rememberFile);
      formData.append("object_name", objectName);
      formData.append("bbox_x", String(bbox.x));
      formData.append("bbox_y", String(bbox.y));
      formData.append("bbox_width", String(bbox.width));
      formData.append("bbox_height", String(bbox.height));
      formData.append("room", room);
      formData.append("location", location);
      formData.append("nearby_objects", nearbyObjects);
      formData.append("scene_notes", sceneNotes);
      const response = await rememberObject(formData);
      setSelectedObjectId(response.object.id);
      setObjectName("");
      setRoom("");
      setLocation("");
      setNearbyObjects("");
      setSceneNotes("");
      setStatus(`Remembered ${response.object.name}. The latest episode is now searchable.`);
      await loadObjects();
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Could not remember this object.");
    } finally {
      setIsRemembering(false);
    }
  };

  const submitFind = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!query.trim() && !searchFile) {
      setStatus("Search by object name, scene text, image, or both.");
      return;
    }
    setIsSearching(true);
    setStatus("Searching visual memory...");
    try {
      const formData = new FormData();
      formData.append("query", query);
      if (searchFile) {
        formData.append("image", searchFile);
      }
      const response = await findObjects(formData);
      setFindResults(response.results);
      setStatus(
        response.results.length
          ? `Found ${response.results.length} likely memory match${response.results.length === 1 ? "" : "es"}.`
          : "No close memory matches yet.",
      );
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Search failed.");
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <span className="eyebrow">Visual Episodic Memory</span>
          <h1>RecallAI</h1>
        </div>
        <div className="status-pill" title="System status">
          <Sparkles size={18} />
          <span>{status}</span>
        </div>
      </header>

      <section className="workspace-grid">
        <form className="panel remember-panel" onSubmit={submitRemember}>
          <div className="panel-heading">
            <div>
              <span className="section-kicker">Remember</span>
              <h2>Create an object memory</h2>
            </div>
            <button className="icon-button" type="button" onClick={() => setBbox(fullFrameBox)} title="Use full image">
              <ListRestart size={19} />
            </button>
          </div>

          <div className="camera-strip">
            <video ref={videoRef} className={isCameraActive ? "camera-feed active" : "camera-feed"} autoPlay playsInline muted />
            <div className="capture-actions">
              <button type="button" className="secondary-button" onClick={isCameraActive ? stopCamera : startCamera}>
                {isCameraActive ? <Camera size={18} /> : <Play size={18} />}
                {isCameraActive ? "Stop camera" : "Start camera"}
              </button>
              <button type="button" className="secondary-button" onClick={captureFrame} disabled={!isCameraActive}>
                <Camera size={18} />
                Capture
              </button>
              <label className="secondary-button file-button" title="Upload image">
                <Upload size={18} />
                Upload
                <input type="file" accept="image/*" onChange={handleRememberUpload} />
              </label>
            </div>
          </div>

          <BBoxEditor imageUrl={rememberPreview} bbox={bbox} onChange={setBbox} />

          <div className="form-grid">
            <label>
              Object name
              <input value={objectName} onChange={(event) => setObjectName(event.target.value)} placeholder="Wallet, passport, keys" required />
            </label>
            <label>
              Room
              <input value={room} onChange={(event) => setRoom(event.target.value)} placeholder="Bedroom" />
            </label>
            <label>
              Location
              <input value={location} onChange={(event) => setLocation(event.target.value)} placeholder="Desk, drawer, shelf" />
            </label>
            <label>
              Nearby objects
              <input value={nearbyObjects} onChange={(event) => setNearbyObjects(event.target.value)} placeholder="Laptop, notebook" />
            </label>
          </div>
          <label>
            Scene notes
            <textarea value={sceneNotes} onChange={(event) => setSceneNotes(event.target.value)} placeholder="On wooden desk below monitor" rows={3} />
          </label>
          <button className="primary-button" type="submit" disabled={isRemembering}>
            {isRemembering ? <Loader2 className="spin" size={18} /> : <Save size={18} />}
            Save memory
          </button>
        </form>

        <section className="panel search-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">Find</span>
              <h2>Search memories</h2>
            </div>
            <Crosshair size={22} />
          </div>

          <form className="search-box" onSubmit={submitFind}>
            <label>
              Natural language query
              <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Where did I leave my passport?" />
            </label>
            <div className="search-upload-row">
              <label className="secondary-button file-button">
                <ImagePlus size={18} />
                Query image
                <input type="file" accept="image/*" onChange={handleSearchUpload} />
              </label>
              {searchPreview ? <img className="query-thumb" src={searchPreview} alt="Search query preview" /> : <span className="quiet-text">Image is optional.</span>}
            </div>
            <button className="primary-button" type="submit" disabled={isSearching}>
              {isSearching ? <Loader2 className="spin" size={18} /> : <Search size={18} />}
              Find object
            </button>
          </form>

          <div className="results-list" aria-live="polite">
            {findResults.length === 0 ? (
              <div className="empty-block">
                <Search size={30} />
                <span>Matches will appear with confidence, last seen context, and visual crops.</span>
              </div>
            ) : (
              findResults.map((result) => (
                <button
                  key={result.episode.id}
                  className="result-card"
                  type="button"
                  onClick={() => setSelectedObjectId(result.episode.object_id)}
                >
                  <img src={mediaSrc(result.episode.crop_url)} alt={`${result.episode.object_name} crop`} />
                  <div>
                    <strong>{result.episode.object_name}</strong>
                    <span>{scoreLabel(result.score)} confidence · {result.match_reason}</span>
                    <small>
                      {result.episode.room || "Unknown room"}
                      {result.episode.location ? ` · ${result.episode.location}` : ""}
                    </small>
                  </div>
                </button>
              ))
            )}
          </div>
        </section>

        <section className="panel memory-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">Memory</span>
              <h2>Object index</h2>
            </div>
            <Box size={22} />
          </div>

          <div className="object-list">
            {objects.length === 0 ? (
              <div className="empty-block">
                <Box size={30} />
                <span>No objects remembered yet.</span>
              </div>
            ) : (
              objects.map((object) => (
                <button
                  key={object.id}
                  type="button"
                  className={object.id === selectedObject?.id ? "object-row selected" : "object-row"}
                  onClick={() => setSelectedObjectId(object.id)}
                >
                  {object.last_thumbnail_url ? <img src={mediaSrc(object.last_thumbnail_url)} alt={`${object.name} latest crop`} /> : <div className="thumb-fallback" />}
                  <span>
                    <strong>{object.name}</strong>
                    <small>{object.episode_count} episode{object.episode_count === 1 ? "" : "s"} · {formatDate(object.last_seen)}</small>
                  </span>
                </button>
              ))
            )}
          </div>
        </section>

        <section className="panel timeline-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">Timeline</span>
              <h2>{selectedObject ? selectedObject.name : "No object selected"}</h2>
            </div>
            <Clock3 size={22} />
          </div>

          {selectedObject ? (
            <div className="last-seen">
              <div>
                <span className="quiet-text">Last seen</span>
                <strong>{formatDate(selectedObject.last_seen)}</strong>
              </div>
              <div>
                <span className="quiet-text">Place</span>
                <strong>{selectedObject.room || "Unknown"}{selectedObject.location ? ` · ${selectedObject.location}` : ""}</strong>
              </div>
            </div>
          ) : null}

          <div className="timeline-list">
            {timeline.length === 0 ? (
              <div className="empty-block">
                <Clock3 size={30} />
                <span>Choose an object to see its visual episodes.</span>
              </div>
            ) : (
              timeline.map((episode) => (
                <article key={episode.id} className="episode-row">
                  <img src={mediaSrc(episode.crop_url)} alt={`${episode.object_name} episode crop`} />
                  <div>
                    <div className="episode-title">
                      <strong>{formatDate(episode.timestamp)}</strong>
                      <span>{episode.embedding_provider}</span>
                    </div>
                    <p>
                      <MapPin size={15} />
                      {episode.room || "Unknown room"}
                      {episode.location ? ` · ${episode.location}` : ""}
                    </p>
                    {episode.nearby_objects ? <p>Near {episode.nearby_objects}</p> : null}
                    {episode.scene_notes ? <p>{episode.scene_notes}</p> : null}
                  </div>
                </article>
              ))
            )}
          </div>
        </section>
      </section>
    </main>
  );
}

export default App;

