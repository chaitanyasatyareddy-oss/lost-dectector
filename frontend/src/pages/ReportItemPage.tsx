import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  Mic,
  ShieldAlert,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { api, ApiError } from '../services/api';
import { CAMPUS_ZONES, ITEM_CATEGORIES } from '../types';

export const ReportItemPage: React.FC<{ mode: 'lost' | 'found' }> = ({ mode }) => {
  const isLost = mode === 'lost';
  const [title, setTitle] = useState('');
  const [category, setCategory] = useState<string>('Wallet');
  const [categories, setCategories] = useState<string[]>(ITEM_CATEGORIES);

  useEffect(() => {
    api
      .get<{ categories: Array<{ name: string }> }>('/api/items/categories')
      .then((res) => {
        if (res.categories?.length) {
          setCategories(res.categories.map((c) => c.name));
        }
      })
      .catch(() => {});
  }, []);
  const [description, setDescription] = useState('');
  const [color, setColor] = useState('');
  const [brand, setBrand] = useState('');
  const [distinctivePublic, setDistinctivePublic] = useState('');
  const [privateDetails, setPrivateDetails] = useState('');
  const [dateVal, setDateVal] = useState(new Date().toISOString().slice(0, 10));
  const [timeVal, setTimeVal] = useState('');
  const [locationText, setLocationText] = useState('');
  const [campusZone, setCampusZone] = useState(CAMPUS_ZONES[0]);
  const [additionalInfo, setAdditionalInfo] = useState('');
  const [restrictLocation, setRestrictLocation] = useState(true);

  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [listening, setListening] = useState(false);
  const [result, setResult] = useState<{
    itemId: string;
    matchesFound: number;
    topMatchId?: string;
    duplicates: Array<{ id: string; title: string; similarity: number }>;
  } | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0];
    if (!selected) return;
    if (!['image/jpeg', 'image/jpg', 'image/png', 'image/webp'].includes(selected.type)) {
      setError('Unsupported image format. Please choose JPG, JPEG, PNG, or WEBP.');
      return;
    }
    if (selected.size > 10 * 1024 * 1024) {
      setError('Image must be smaller than 10 MB.');
      return;
    }
    setError('');
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  };

  const removeImage = () => {
    setFile(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
  };

  const generateDescription = async () => {
    if (!title || !color) {
      setError('Enter item name and color first to generate an AI description.');
      return;
    }
    setError('');
    try {
      const res = await api.post<{ suggested_description: string }>('/api/items/ai-description', {
        title,
        category,
        color,
        brand: brand || undefined,
        keywords: distinctivePublic || locationText,
      });
      setDescription(res.suggested_description);
    } catch {
      setDescription(`${color} ${brand ? brand + ' ' : ''}${category.toLowerCase()} (${title}).`);
    }
  };

  const startVoiceInput = () => {
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown }).webkitSpeechRecognition;
    if (!SpeechRec) {
      setError('Voice input is not supported in this browser.');
      return;
    }
    const recognition = new SpeechRec() as {
      lang: string;
      onresult: (event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onerror: () => void;
      onend: () => void;
      start: () => void;
    };
    recognition.lang = 'en-US';
    setListening(true);
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      setDescription((prev) => (prev ? `${prev} ${transcript}` : transcript));
    };
    recognition.onerror = () => setListening(false);
    recognition.onend = () => setListening(false);
    recognition.start();
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const endpoint = isLost ? '/api/items/lost' : '/api/items/found';
      const body = isLost
        ? {
            title,
            category,
            description,
            color,
            brand: brand || undefined,
            distinctive_features_public: distinctivePublic || undefined,
            private_verification_details: privateDetails || undefined,
            last_seen_date: dateVal,
            last_seen_time: timeVal || undefined,
            last_seen_location: locationText,
            campus_zone: campusZone,
            additional_info: additionalInfo || undefined,
            run_ai_pipeline: !file,
          }
        : {
            title,
            category,
            description,
            color,
            brand: brand || undefined,
            distinctive_features_public: distinctivePublic || undefined,
            private_verification_details: privateDetails || undefined,
            found_date: dateVal,
            found_time: timeVal || undefined,
            found_location: locationText,
            campus_zone: campusZone,
            additional_observations: additionalInfo || undefined,
            is_valuable_restricted: restrictLocation,
            run_ai_pipeline: !file,
          };

      const created = await api.post<{
        item: { id: string };
        possible_duplicates: Array<{ id: string; title: string; similarity: number }>;
        orchestration?: { matches?: Array<{ id: string }> } | null;
      }>(endpoint, body);

      let matchesFound = created.orchestration?.matches?.length || 0;
      let topMatchId = created.orchestration?.matches?.[0]?.id;

      if (file) {
        const fd = new FormData();
        fd.append('file', file);
        const up = await api.post<{ orchestration?: { matches?: Array<{ id: string }> } }>(
          `/api/items/${mode}/${created.item.id}/images?reanalyze=true`,
          fd
        );
        matchesFound = up.orchestration?.matches?.length || 0;
        topMatchId = up.orchestration?.matches?.[0]?.id;
      }

      setResult({
        itemId: created.item.id,
        matchesFound,
        topMatchId,
        duplicates: created.possible_duplicates || [],
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Submission failed. Please check fields and try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <span
          className={`inline-block rounded-full px-3 py-1 text-xs font-semibold uppercase ${
            isLost ? 'bg-rose-500/15 text-rose-500' : 'bg-emerald-500/15 text-emerald-500'
          }`}
        >
          {isLost ? 'Lost Item Report' : 'Found Item Submission'}
        </span>
        <h1 className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
          {isLost ? 'Report a Lost Belonging' : 'Report a Found Belonging'}
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Upon submission, our 5-agent AI pipeline analyzes visual clues, searches candidate matches, and protects private details.
        </p>
      </div>

      {result && (
        <div className="glass-card border-emerald-500/40 bg-emerald-500/5 p-6">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="h-6 w-6 shrink-0 text-emerald-500" />
            <div className="flex-1">
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">Report Submitted &amp; Analyzed!</h2>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
                Multi-Agent AI completed triage and found <strong>{result.matchesFound}</strong> candidate match(es).
              </p>
              {result.duplicates.length > 0 && (
                <div className="mt-3 rounded-xl bg-amber-500/10 p-3 text-xs text-amber-500">
                  Duplicate check: Similar reports already exist ({result.duplicates.map((d) => d.title).join(', ')}).
                </div>
              )}
              <div className="mt-4 flex flex-wrap gap-3">
                <Link
                  to={`/items/${mode}/${result.itemId}`}
                  className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white"
                >
                  View Item Detail
                </Link>
                {result.topMatchId && (
                  <Link
                    to={`/matches/${result.topMatchId}`}
                    className="rounded-xl bg-purple-600 px-4 py-2 text-xs font-semibold text-white"
                  >
                    Inspect Top AI Match →
                  </Link>
                )}
                <Link to="/agents" className="rounded-xl border border-slate-300 px-4 py-2 text-xs font-semibold dark:border-slate-700">
                  View Agent Logs
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3.5 text-xs text-rose-500">
          <AlertCircle className="h-4 w-4 shrink-0" /> {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="glass-card space-y-5 p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="text-xs font-semibold">Item Name / Title *</label>
            <input
              required
              minLength={2}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder={isLost ? 'e.g., Black Leather Wallet' : 'e.g., Found Black Wallet near Library'}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
          <div>
            <label className="text-xs font-semibold">Category *</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            >
              {categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold">Primary Color *</label>
            <input
              required
              value={color}
              onChange={(e) => setColor(e.target.value)}
              placeholder="e.g., Black, Cobalt Blue"
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
          <div>
            <label className="text-xs font-semibold">Brand (Optional)</label>
            <input
              value={brand}
              onChange={(e) => setBrand(e.target.value)}
              placeholder="e.g., Apple, Fossil, Hydro Flask"
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
        </div>

        <div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="text-xs font-semibold">Public Description *</label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={startVoiceInput}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold ${
                  listening ? 'bg-rose-500 text-white' : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                <Mic className="h-3 w-3" /> {listening ? 'Listening...' : 'Voice Input'}
              </button>
              <button
                type="button"
                onClick={generateDescription}
                className="inline-flex items-center gap-1 rounded-lg bg-purple-500/15 px-2.5 py-1 text-[11px] font-semibold text-purple-600 dark:text-purple-300"
              >
                <Sparkles className="h-3 w-3" /> AI Description Helper
              </button>
            </div>
          </div>
          <textarea
            required
            minLength={10}
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe general appearance without revealing secret markings or ID numbers..."
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
          />
        </div>

        {/* Image Upload (Optional) */}
        <div>
          <label className="text-xs font-semibold">Item Photo (Optional — JPG, PNG, WEBP up to 10MB)</label>
          {!previewUrl ? (
            <label className="mt-1.5 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 p-6 text-center hover:border-blue-500 dark:border-slate-700">
              <UploadCloud className="h-8 w-8 text-blue-500" />
              <span className="mt-2 text-xs font-medium text-slate-600 dark:text-slate-300">
                Click to upload photo for Gemini / CV Image Detective analysis
              </span>
              <span className="mt-1 text-[11px] text-slate-400">You can also submit without a photo</span>
              <input type="file" accept=".jpg,.jpeg,.png,.webp" onChange={handleFileChange} className="hidden" />
            </label>
          ) : (
            <div className="mt-2 relative inline-block overflow-hidden rounded-2xl border border-slate-200 dark:border-slate-700">
              <img src={previewUrl} alt="Upload preview" className="h-44 w-auto object-cover" />
              <button
                type="button"
                onClick={removeImage}
                className="absolute right-2 top-2 rounded-full bg-rose-600 p-1.5 text-white shadow-lg"
                title="Remove image"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          )}
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="text-xs font-semibold">Public Distinctive Characteristics</label>
            <input
              value={distinctivePublic}
              onChange={(e) => setDistinctivePublic(e.target.value)}
              placeholder="e.g., Silver zipper pull, sticker on lid"
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
          <div>
            <label className="text-xs font-semibold">Campus Zone *</label>
            <select
              value={campusZone}
              onChange={(e) => setCampusZone(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            >
              {CAMPUS_ZONES.map((z) => (
                <option key={z} value={z}>{z}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold">{isLost ? 'Last Seen Date *' : 'Found Date *'}</label>
            <input
              type="date"
              required
              value={dateVal}
              onChange={(e) => setDateVal(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
          <div>
            <label className="text-xs font-semibold">{isLost ? 'Last Seen Time (Optional)' : 'Found Time (Optional)'}</label>
            <input
              type="time"
              value={timeVal}
              onChange={(e) => setTimeVal(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="text-xs font-semibold">{isLost ? 'Last Seen Exact Location *' : 'Found Location *'}</label>
            <input
              required
              value={locationText}
              onChange={(e) => setLocationText(e.target.value)}
              placeholder="e.g., Central Library 2nd floor study tables"
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
          </div>
        </div>

        {/* Private Verification Field */}
        <div className="rounded-2xl border border-purple-500/30 bg-purple-500/5 p-4">
          <div className="flex items-center gap-2 text-xs font-bold text-purple-600 dark:text-purple-300">
            <ShieldAlert className="h-4 w-4" /> Protected Verification Details (Never Shown Publicly)
          </div>
          <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
            Enter private contents, serial fragments, initials, or hidden markings. Only the Ownership Verification Agent uses this to test claimants.
          </p>
          <textarea
            rows={2}
            value={privateDetails}
            onChange={(e) => setPrivateDetails(e.target.value)}
            placeholder="e.g., Blue Metro transit card ending 994, library bookmark, initials A.R. inside."
            className="mt-2 w-full rounded-xl border border-purple-500/30 bg-white px-3.5 py-2 text-sm dark:bg-slate-900"
          />
          {!isLost && (
            <label className="mt-2 flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
              <input
                type="checkbox"
                checked={restrictLocation}
                onChange={(e) => setRestrictLocation(e.target.checked)}
                className="rounded"
              />
              Hide exact found location publicly (recommended for wallets, phones, laptops, IDs)
            </label>
          )}
        </div>

        <div>
          <label className="text-xs font-semibold">{isLost ? 'Additional Information' : 'Additional Observations'}</label>
          <input
            value={additionalInfo}
            onChange={(e) => setAdditionalInfo(e.target.value)}
            placeholder="Any extra context for campus security..."
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-900"
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 py-3.5 text-sm font-semibold text-white shadow-lg shadow-blue-600/20 disabled:opacity-60"
        >
          {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
          {submitting ? 'Running AI Detective Pipeline...' : `Submit ${isLost ? 'Lost' : 'Found'} Report`}
        </button>
      </form>
    </div>
  );
};
