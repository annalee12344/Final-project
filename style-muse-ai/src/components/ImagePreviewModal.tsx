import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Bookmark, ThumbsUp, ThumbsDown } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import LazyImage from "@/components/LazyImage";
import AIScoreRing from "@/components/AIScoreRing";
import type { OutfitResult } from "@/api";

interface ImagePreviewModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  items: OutfitResult[];
  currentIndex: number;
  onNavigate: (index: number) => void;
  onCompare?: (item: OutfitResult) => void;
  uploadedImage?: string;
}

export default function ImagePreviewModal({
  open,
  onOpenChange,
  title,
  items,
  currentIndex,
  onNavigate,
  onCompare,
  uploadedImage,
}: ImagePreviewModalProps) {
  const [liked, setLiked] = useState<boolean | null>(null);
  const [rating, setRating] = useState<number | null>(null);
  const [tag, setTag] = useState<string | null>(null);

  const current = items[currentIndex];
  const image = current
    ? `http://localhost:8000/image?path=${encodeURIComponent(current.image_url.replace("/image?path=", ""))}`
    : "";
  const score = current ? Math.min(1, Math.max(0.1, current.final_score)) : 0;
  const percent = Math.round(score * 100);
  const prevIndex = currentIndex > 0 ? currentIndex - 1 : currentIndex;
  const nextIndex = currentIndex < items.length - 1 ? currentIndex + 1 : currentIndex;

  const tags = useMemo(
    () => [
      "More like this",
      "Too different",
      "Better color match",
      "Better style match",
      "Better silhouette",
    ],
    []
  );

  const attrChips = useMemo(() => {
    const attrs = current?.target_attrs;
    if (!attrs) return [] as string[];
    const chips: string[] = [];
    if (attrs.subcategory) chips.push(attrs.subcategory);
    if (attrs.colors?.length) chips.push(...attrs.colors.slice(0, 2).map((c) => `color:${c}`));
    if (attrs.pattern) chips.push(`pattern:${attrs.pattern}`);
    if (attrs.material) chips.push(`material:${attrs.material}`);
    if (attrs.styles?.length) chips.push(...attrs.styles.slice(0, 2).map((s) => `style:${s}`));
    if (attrs.aesthetic) chips.push(`aesthetic:${attrs.aesthetic}`);
    return chips;
  }, [current]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-6xl rounded-3xl border-border bg-background">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl">{title}</DialogTitle>
          <DialogDescription className="sr-only">
            Preview recommended outfit and related looks.
          </DialogDescription>
        </DialogHeader>
        <div className="grid grid-cols-1 xl:grid-cols-[1.35fr_0.65fr] gap-6">
          <div className="space-y-4">
            <div className="relative rounded-3xl border border-border bg-card/70 p-4">
              <LazyImage
                src={image}
                alt={title}
                className="h-[520px] w-full rounded-2xl object-contain bg-background transition-transform duration-500"
              />
              <button
                className="absolute left-5 top-1/2 -translate-y-1/2 rounded-full bg-background/80 p-2"
                onClick={() => onNavigate(prevIndex)}
                aria-label="Previous"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <button
                className="absolute right-5 top-1/2 -translate-y-1/2 rounded-full bg-background/80 p-2"
                onClick={() => onNavigate(nextIndex)}
                aria-label="Next"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>

            <div className="rounded-3xl border border-border bg-card/70 p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs uppercase tracking-[0.3em] text-muted-foreground">Related looks</p>
                  <h3 className="mt-2 font-display text-xl">Visual relatives</h3>
                </div>
                <button className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground">
                  View all
                </button>
              </div>
              <div className="mt-4 flex gap-3 overflow-x-auto pb-2">
                {items.slice(0, 8).map((item, idx) => (
                  <button
                    key={`${item.outfit_id}-${idx}`}
                    className={`min-w-[120px] rounded-2xl overflow-hidden border ${
                      idx === currentIndex ? "border-foreground" : "border-border"
                    }`}
                    onClick={() => onNavigate(idx)}
                  >
                    <LazyImage
                      src={`http://localhost:8000/image?path=${encodeURIComponent(item.image_url.replace("/image?path=", ""))}`}
                      alt="Related"
                      className="h-24 w-full object-cover"
                    />
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <div className="rounded-3xl border border-border bg-card/70 p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs uppercase tracking-[0.3em] text-muted-foreground">AI match</p>
                  <h3 className="mt-2 font-display text-xl">Similarity score</h3>
                </div>
                <AIScoreRing value={score} size={52} />
              </div>
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <span className="font-medium text-foreground">{percent}%</span>
                <span>match strength</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {current?.query_class && (
                  <span className="rounded-full border border-border px-3 py-1 text-xs">
                    Match: {current.query_class}
                  </span>
                )}
                {current?.target_class && (
                  <span className="rounded-full border border-border px-3 py-1 text-xs">
                    Target: {current.target_class}
                  </span>
                )}
              </div>
              {attrChips.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {attrChips.map((chip) => (
                    <span
                      key={chip}
                      className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground"
                    >
                      {chip}
                    </span>
                  ))}
                </div>
              )}
              <div className="rounded-2xl bg-secondary/60 p-3 text-xs text-muted-foreground">
                Why this match? AI aligned silhouette geometry, tone balance, and material rhythm
                with your detected focus item.
              </div>
              <div className="flex flex-wrap gap-2">
                <button className="rounded-full border border-border px-4 py-2 text-xs">Save to wardrobe</button>
                <button
                  className="rounded-full border border-border px-4 py-2 text-xs"
                  onClick={() => current && onCompare?.(current)}
                >
                  Quick compare
                </button>
                {uploadedImage && (
                  <span className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground">
                    Uploaded look linked
                  </span>
                )}
              </div>
            </div>

            <div className="glass-panel rounded-3xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs uppercase tracking-[0.3em] text-muted-foreground">Feedback</p>
                  <h3 className="mt-2 font-display text-xl">Was this useful?</h3>
                </div>
                <div className="flex gap-2">
                  <button
                    className={`h-10 w-10 rounded-full border ${
                      liked === true ? "border-foreground bg-foreground text-background" : "border-border"
                    }`}
                    onClick={() => setLiked(true)}
                  >
                    <ThumbsUp className="h-4 w-4" />
                  </button>
                  <button
                    className={`h-10 w-10 rounded-full border ${
                      liked === false ? "border-foreground bg-foreground text-background" : "border-border"
                    }`}
                    onClick={() => setLiked(false)}
                  >
                    <ThumbsDown className="h-4 w-4" />
                  </button>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                {[1, 2, 3, 4, 5].map((value) => (
                  <button
                    key={value}
                    onClick={() => setRating(value)}
                    className={`h-9 w-9 rounded-full border text-xs ${
                      rating === value
                        ? "border-foreground bg-foreground text-background"
                        : "border-border text-muted-foreground hover:border-foreground/50"
                    }`}
                  >
                    {value}
                  </button>
                ))}
                <span className="flex items-center text-xs text-muted-foreground">Rate quality</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {tags.map((value) => (
                  <button
                    key={value}
                    onClick={() => setTag(value)}
                    className={`rounded-full border px-3 py-1 text-xs ${
                      tag === value ? "border-foreground bg-foreground text-background" : "border-border text-muted-foreground"
                    }`}
                  >
                    {value}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
