import { useEffect, useRef, useState, useCallback } from "react";
import {
  Tag,
  SkipForward,
  ChevronRight,
  CheckCircle2,
  Clock,
  Sparkles,
  User,
  RefreshCw,
  Image as ImageIcon,
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import {
  fetchRandomUnlabeled,
  submitAnnotation,
  fetchUserHistory,
} from "@/api";
import type {
  DatasetImage,
  Annotation,
  AnnotationLabels,
} from "@/types/annotation";

// ── User ID (persisted in localStorage) ────────────────────────
function getOrCreateUserId(): string {
  let id = localStorage.getItem("ds_user_id");
  if (!id) {
    id = "user_" + Math.random().toString(36).slice(2, 10);
    localStorage.setItem("ds_user_id", id);
  }
  return id;
}

// ── Taxonomy types ──────────────────────────────────────────────
interface TaxonomyFull {
  classes: string[];
  subcategories: Record<string, string[]>;
  colors: string[];
  patterns: string[];
  materials: string[];
  styles: string[];
  aesthetics: string[];
}

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

// ── Multi-select chip component ─────────────────────────────────
function MultiChip({
  options,
  selected,
  onChange,
  disabled,
}: {
  options: string[];
  selected: string[];
  onChange: (val: string[]) => void;
  disabled?: boolean;
}) {
  const toggle = (v: string) =>
    onChange(
      selected.includes(v) ? selected.filter((s) => s !== v) : [...selected, v]
    );
  return (
    <div className="flex flex-wrap gap-2 max-h-36 overflow-y-auto pr-1">
      {options.map((opt) => (
        <button
          key={opt}
          type="button"
          disabled={disabled}
          onClick={() => toggle(opt)}
          className={cn(
            "rounded-full border px-3 py-1 text-xs font-medium transition-all capitalize",
            selected.includes(opt)
              ? "border-foreground bg-foreground text-background"
              : "border-border bg-background/40 text-muted-foreground hover:border-foreground/50 hover:text-foreground",
            disabled && "opacity-40 cursor-not-allowed"
          )}
        >
          {opt}
        </button>
      ))}
    </div>
  );
}

// ── Single-select dropdown ──────────────────────────────────────
function SelectField({
  label,
  options,
  value,
  onChange,
  placeholder,
  disabled,
}: {
  label: string;
  options: string[];
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  disabled?: boolean;
}) {
  return (
    <div className="space-y-2">
      <label className="text-xs uppercase tracking-[0.2em] text-muted-foreground font-medium">
        {label}
      </label>
      <select
        value={value}
        disabled={disabled}
        onChange={(e) => onChange(e.target.value)}
        className={cn(
          "w-full rounded-2xl border border-border bg-background/60 px-4 py-2.5 text-sm focus:outline-none focus:ring-1 focus:ring-accent capitalize",
          disabled && "opacity-40 cursor-not-allowed"
        )}
      >
        <option value="">{placeholder ?? "— Select —"}</option>
        {options.map((opt) => (
          <option key={opt} value={opt} className="capitalize">
            {opt}
          </option>
        ))}
      </select>
    </div>
  );
}

// ── History card ────────────────────────────────────────────────
function HistoryCard({ ann }: { ann: Annotation }) {
  const date = new Date(ann.timestamp).toLocaleString();
  return (
    <div className="rounded-2xl border border-border bg-background/40 p-4 space-y-2">
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm font-medium capitalize truncate">
          {ann.labels.category}
          {ann.labels.subcategory ? ` · ${ann.labels.subcategory}` : ""}
        </p>
        <span className="text-[10px] text-muted-foreground whitespace-nowrap">{date}</span>
      </div>
      <p className="text-xs text-muted-foreground truncate">{ann.image_id}</p>
      <div className="flex flex-wrap gap-1.5">
        {ann.labels.colors?.map((c) => (
          <span key={c} className="rounded-full border border-border px-2 py-0.5 text-[11px] capitalize text-muted-foreground">
            {c}
          </span>
        ))}
        {ann.labels.styles?.map((s) => (
          <span key={s} className="rounded-full border border-border px-2 py-0.5 text-[11px] capitalize text-muted-foreground">
            {s}
          </span>
        ))}
        {ann.labels.material && (
          <span className="rounded-full border border-border px-2 py-0.5 text-[11px] capitalize text-muted-foreground">
            {ann.labels.material}
          </span>
        )}
      </div>
    </div>
  );
}

// ── Main Page ───────────────────────────────────────────────────
export default function DatasetStudioPage() {
  const userId = useRef(getOrCreateUserId()).current;
  const [taxonomy, setTaxonomy] = useState<TaxonomyFull | null>(null);
  const [currentImage, setCurrentImage] = useState<DatasetImage | null>(null);
  const [imageLoading, setImageLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [history, setHistory] = useState<Annotation[]>([]);
  const [allDone, setAllDone] = useState(false);

  // Form state
  const emptyLabels = (): AnnotationLabels => ({
    category: "",
    subcategory: undefined,
    colors: [],
    styles: [],
    material: undefined,
    pattern: undefined,
    aesthetic: undefined,
  });
  const [labels, setLabels] = useState<AnnotationLabels>(emptyLabels());

  // ── Load taxonomy ───────────────────────────────────────────
  useEffect(() => {
    fetch(`${API_BASE}/taxonomy`)
      .then((r) => r.json())
      .then((data) =>
        setTaxonomy({
          classes: data.classes ?? [],
          subcategories: data.subcategories ?? {},
          colors: data.colors ?? [],
          patterns: data.patterns ?? [],
          materials: data.materials ?? [],
          styles: data.styles ?? [],
          aesthetics: data.aesthetics ?? [],
        })
      )
      .catch(() => toast.error("Could not load taxonomy"));
  }, []);

  // ── Load an image ────────────────────────────────────────────
  const loadNextImage = useCallback(async () => {
    setImageLoading(true);
    setLabels(emptyLabels());
    try {
      const img = await fetchRandomUnlabeled(userId);
      if (img.done) {
        setAllDone(true);
        setCurrentImage(null);
      } else {
        setAllDone(false);
        setCurrentImage(img);
      }
    } catch {
      toast.error("Failed to load image from dataset");
    } finally {
      setImageLoading(false);
    }
  }, [userId]);

  // ── Load history ─────────────────────────────────────────────
  const loadHistory = useCallback(async () => {
    try {
      const res = await fetchUserHistory(userId);
      setHistory(res.history);
    } catch {
      // silently fail
    }
  }, [userId]);

  // Initial load
  useEffect(() => {
    loadNextImage();
    loadHistory();
  }, [loadNextImage, loadHistory]);

  // ── Save annotation ──────────────────────────────────────────
  const handleSave = async () => {
    if (!currentImage) return;
    if (!labels.category) {
      toast.warning("Please select a Category before saving.");
      return;
    }
    setSubmitting(true);
    try {
      await submitAnnotation(currentImage.image_id, userId, labels);
      toast.success("Annotation saved! Loading next image…");
      await loadHistory();
      await loadNextImage();
    } catch {
      toast.error("Failed to save annotation. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  // ── Skip ─────────────────────────────────────────────────────
  const handleSkip = async () => {
    toast.info("Skipped. Loading next image…");
    await loadNextImage();
  };

  const subcategoryOptions =
    labels.category && taxonomy?.subcategories[labels.category]
      ? taxonomy.subcategories[labels.category]
      : [];

  const imageUrl = currentImage?.image_url
    ? `${API_BASE}${currentImage.image_url}`
    : null;

  return (
    <div className="space-y-10">
      {/* Header */}
      <section className="space-y-3 text-center">
        <div className="flex items-center justify-center gap-2">
          <div className="h-8 w-8 rounded-full border border-border flex items-center justify-center">
            <Tag className="h-4 w-4 text-muted-foreground" />
          </div>
          <h1 className="text-4xl md:text-5xl font-display">Dataset Studio</h1>
        </div>
        <p className="text-muted-foreground max-w-xl mx-auto text-sm">
          Help label fashion images from the dataset. Your annotations train the AI.
        </p>
        <div className="flex items-center justify-center gap-2 text-xs text-muted-foreground">
          <User className="h-3.5 w-3.5" />
          <span>Session: <code className="font-mono">{userId}</code></span>
          <span className="mx-2 opacity-40">|</span>
          <CheckCircle2 className="h-3.5 w-3.5 text-green-500" />
          <span>{history.length} annotated</span>
        </div>
      </section>

      {/* Main layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">

        {/* Left: Image Queue */}
        <div className="lg:col-span-5 space-y-6">
          {/* Image panel */}
          <div className="rounded-[32px] border border-border bg-card/70 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.3em] text-muted-foreground">Annotation Queue</p>
                <h2 className="mt-1 font-display text-xl">Current Image</h2>
              </div>
              <button
                onClick={loadNextImage}
                disabled={imageLoading}
                className="icon-button"
                title="Load another image"
              >
                <RefreshCw className={cn("h-4 w-4", imageLoading && "animate-spin")} />
              </button>
            </div>

            <AnimatePresence mode="wait">
              {imageLoading ? (
                <motion.div
                  key="loading"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="h-80 rounded-3xl bg-secondary/50 animate-pulse flex items-center justify-center"
                >
                  <ImageIcon className="h-10 w-10 text-muted-foreground/30" />
                </motion.div>
              ) : allDone ? (
                <motion.div
                  key="done"
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="h-80 rounded-3xl border border-dashed border-border flex flex-col items-center justify-center gap-4 text-muted-foreground"
                >
                  <CheckCircle2 className="h-12 w-12 text-green-500" />
                  <p className="font-display text-xl">All Done!</p>
                  <p className="text-sm text-center max-w-xs">
                    You've annotated all available images. Check back later for new ones.
                  </p>
                </motion.div>
              ) : currentImage ? (
                <motion.div
                  key={currentImage.image_id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  transition={{ duration: 0.3 }}
                  className="relative"
                >
                  <img
                    src={imageUrl!}
                    alt="Fashion item to annotate"
                    className="mx-auto max-h-80 w-full rounded-3xl object-contain bg-background/60"
                    onError={(e) => {
                      (e.target as HTMLImageElement).src = "";
                    }}
                  />
                  {currentImage.annotation_count === 0 && (
                    <div className="absolute top-3 right-3 rounded-full bg-green-500/90 text-white text-[10px] font-semibold px-2 py-0.5">
                      New
                    </div>
                  )}
                </motion.div>
              ) : (
                <motion.div
                  key="empty"
                  className="h-80 rounded-3xl border border-dashed border-border flex items-center justify-center text-muted-foreground"
                >
                  <p className="text-sm">No image loaded</p>
                </motion.div>
              )}
            </AnimatePresence>

            {currentImage && !allDone && (
              <div className="rounded-2xl border border-border bg-background/40 px-4 py-2.5 text-xs text-muted-foreground flex items-center justify-between">
                <span className="font-mono truncate">{currentImage.image_id}</span>
                {currentImage.annotation_count > 0 && (
                  <span className="ml-2 shrink-0">{currentImage.annotation_count} annotation{currentImage.annotation_count !== 1 ? "s" : ""}</span>
                )}
              </div>
            )}
          </div>

          {/* Action Buttons */}
          <div className="grid grid-cols-3 gap-3">
            <button
              onClick={handleSave}
              disabled={submitting || imageLoading || !currentImage || allDone || !labels.category}
              className={cn(
                "cta-button justify-center py-3 rounded-2xl",
                (submitting || imageLoading || !currentImage || allDone || !labels.category) && "opacity-50 cursor-not-allowed"
              )}
            >
              <CheckCircle2 className="h-4 w-4" />
              {submitting ? "Saving…" : "Save"}
            </button>
            <button
              onClick={handleSkip}
              disabled={imageLoading || allDone}
              className={cn(
                "flex items-center justify-center gap-2 rounded-2xl border border-border bg-background/50 px-4 py-3 text-sm font-medium text-muted-foreground transition hover:border-foreground/40 hover:text-foreground",
                (imageLoading || allDone) && "opacity-50 cursor-not-allowed"
              )}
            >
              <SkipForward className="h-4 w-4" />
              Skip
            </button>
            <button
              onClick={loadNextImage}
              disabled={imageLoading || allDone}
              className={cn(
                "flex items-center justify-center gap-2 rounded-2xl border border-border bg-background/50 px-4 py-3 text-sm font-medium text-muted-foreground transition hover:border-foreground/40 hover:text-foreground",
                (imageLoading || allDone) && "opacity-50 cursor-not-allowed"
              )}
            >
              <ChevronRight className="h-4 w-4" />
              Next
            </button>
          </div>
        </div>

        {/* Right: Annotation Form + History */}
        <div className="lg:col-span-7 space-y-6">

          {/* Annotation Form */}
          <div className="rounded-3xl border border-border bg-card/70 p-6 space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.3em] text-muted-foreground">Labels</p>
                <h2 className="mt-1 font-display text-xl">Annotation Form</h2>
              </div>
              <Sparkles className="h-5 w-5 text-muted-foreground" />
            </div>

            {!taxonomy ? (
              <div className="space-y-4">
                {[...Array(4)].map((_, i) => (
                  <div key={i} className="h-10 rounded-2xl bg-secondary/60 animate-pulse" />
                ))}
              </div>
            ) : (
              <div className="space-y-5">
                {/* Category */}
                <SelectField
                  label="Category"
                  options={taxonomy.classes}
                  value={labels.category}
                  onChange={(v) =>
                    setLabels((l) => ({ ...l, category: v, subcategory: undefined }))
                  }
                  placeholder="Select category"
                  disabled={!currentImage || allDone}
                />

                {/* Subcategory — dynamic based on category */}
                {subcategoryOptions.length > 0 && (
                  <SelectField
                    label="Subcategory"
                    options={subcategoryOptions}
                    value={labels.subcategory ?? ""}
                    onChange={(v) =>
                      setLabels((l) => ({ ...l, subcategory: v || undefined }))
                    }
                    placeholder="Select subcategory"
                    disabled={!currentImage || allDone}
                  />
                )}

                {/* Colors — multi-select */}
                <div className="space-y-2">
                  <label className="text-xs uppercase tracking-[0.2em] text-muted-foreground font-medium">
                    Colors <span className="normal-case ml-1 opacity-60">(multi-select)</span>
                  </label>
                  <MultiChip
                    options={taxonomy.colors}
                    selected={labels.colors}
                    onChange={(v) => setLabels((l) => ({ ...l, colors: v }))}
                    disabled={!currentImage || allDone}
                  />
                </div>

                {/* Styles — multi-select */}
                <div className="space-y-2">
                  <label className="text-xs uppercase tracking-[0.2em] text-muted-foreground font-medium">
                    Styles <span className="normal-case ml-1 opacity-60">(multi-select)</span>
                  </label>
                  <MultiChip
                    options={taxonomy.styles}
                    selected={labels.styles}
                    onChange={(v) => setLabels((l) => ({ ...l, styles: v }))}
                    disabled={!currentImage || allDone}
                  />
                </div>

                {/* Material */}
                <SelectField
                  label="Material"
                  options={taxonomy.materials}
                  value={labels.material ?? ""}
                  onChange={(v) =>
                    setLabels((l) => ({ ...l, material: v || undefined }))
                  }
                  disabled={!currentImage || allDone}
                />

                {/* Pattern */}
                <SelectField
                  label="Pattern"
                  options={taxonomy.patterns}
                  value={labels.pattern ?? ""}
                  onChange={(v) =>
                    setLabels((l) => ({ ...l, pattern: v || undefined }))
                  }
                  disabled={!currentImage || allDone}
                />

                {/* Aesthetic */}
                <SelectField
                  label="Aesthetic"
                  options={taxonomy.aesthetics}
                  value={labels.aesthetic ?? ""}
                  onChange={(v) =>
                    setLabels((l) => ({ ...l, aesthetic: v || undefined }))
                  }
                  disabled={!currentImage || allDone}
                />
              </div>
            )}
          </div>

          {/* AI Suggestions (shown when labels have existing data as hints) */}
          {currentImage && currentImage.annotation_count > 0 && (
            <div className="rounded-3xl border border-border bg-card/60 p-5 space-y-3">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-muted-foreground" />
                <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground font-medium">
                  AI Suggestions <span className="normal-case opacity-60">(optional)</span>
                </p>
              </div>
              <p className="text-sm text-muted-foreground">
                This image has existing annotations. You may apply your own independent labels above.
              </p>
            </div>
          )}

          {/* Annotation History */}
          <div className="rounded-3xl border border-border bg-card/70 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Clock className="h-4 w-4 text-muted-foreground" />
                <h2 className="font-display text-lg">Your History</h2>
              </div>
              <button
                onClick={loadHistory}
                className="text-xs text-muted-foreground hover:text-foreground transition-colors"
              >
                Refresh
              </button>
            </div>

            {history.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
                No annotations yet. Start labeling images above!
              </div>
            ) : (
              <div className="space-y-3 max-h-80 overflow-y-auto pr-1">
                <AnimatePresence>
                  {history.map((ann, idx) => (
                    <motion.div
                      key={`${ann.image_id}-${ann.timestamp}`}
                      initial={{ opacity: 0, y: -6 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: idx * 0.04 }}
                    >
                      <HistoryCard ann={ann} />
                    </motion.div>
                  ))}
                </AnimatePresence>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
