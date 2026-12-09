import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { QRCodeSVG } from 'qrcode.react';
import { ArrowLeft, Calendar, CheckCircle2, Cpu, Loader2, MapPin, QrCode, ShieldCheck, Sparkles, Tag, Trash2, UploadCloud } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, ApiError, resolveMediaUrl } from '../services/api';
import type { ItemRecord } from '../types';

export const ItemDetailPage: React.FC = () => {
  const { type, id } = useParams<{ type: 'lost' | 'found'; id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [item, setItem] = useState<ItemRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [showQr, setShowQr] = useState(false);
  const [actionMsg, setActionMsg] = useState('');
  const [actionErr, setActionErr] = useState('');

  const loadItem = () => {
    if (!id) return;
    setLoading(true);
    api
      .get<{ item: ItemRecord }>(`/api/items/${id}${type ? `?item_type=${type}` : ''}`)
      .then((res) => setItem(res.item))
      .catch(() => setItem(null))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadItem();
  }, [id, type]);

  const handleRunMatch = async () => {
    if (!item || !type) return;
    setAnalyzing(true);
    setActionErr('');
    try {
      const res = await api.post<{ matches?: Array<{ id: string }> }>('/api/matches/analyze', {
        item_type: type,
        item_id: item.id,
      });
      if (res.matches?.[0]?.id) {
        navigate(`/matches/${res.matches[0].id}`);
      } else {
        navigate('/matches');
      }
    } catch (err) {
      setActionErr(err instanceof ApiError ? err.message : 'Unable to run match analysis.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleToggleStatus = async () => {
    if (!item) return;
    const resolved = item.item_type || type || 'lost';
    const nextStatus = item.status === 'closed' ? 'open' : 'closed';
    try {
      await api.patch(`/api/items/${resolved}/${item.id}/status`, { status: nextStatus });
      setActionMsg(`Report marked as ${nextStatus}.`);
      loadItem();
    } catch (err) {
      setActionErr(err instanceof ApiError ? err.message : 'Unable to update report status.');
    }
  };

  const handleUploadPhoto = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f || !item) return;
    const resolved = item.item_type || type || 'lost';
    const fd = new FormData();
    fd.append('file', f);
    try {
      await api.post(`/api/items/${resolved}/${item.id}/images?reanalyze=true`, fd);
      setActionMsg('Photo uploaded and analyzed by Image Detective Agent.');
      loadItem();
    } catch (err) {
      setActionErr(err instanceof ApiError ? err.message : 'Photo upload failed.');
    }
  };

  const handleDeletePhoto = async (imageId: string) => {
    try {
      await api.delete(`/api/items/images/${imageId}`);
      setActionMsg('Image deleted.');
      loadItem();
    } catch (err) {
      setActionErr(err instanceof ApiError ? err.message : 'Unable to delete image.');
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
      </div>
    );
  }

  if (!item) {
    return (
      <div className="glass-card p-10 text-center">
        <p className="text-sm text-slate-500">Item report not found or has been removed.</p>
        <Link to="/browse" className="mt-4 inline-block text-sm font-semibold text-blue-500">← Back to Browse</Link>
      </div>
    );
  }

  const imageUrl = item.images?.[0]?.public_url ? resolveMediaUrl(item.images[0].public_url) : null;
  const resolvedType = item.item_type || type || 'lost';
  const dateVal = resolvedType === 'lost' ? item.last_seen_date : item.found_date;
  const locVal = resolvedType === 'lost' ? item.last_seen_location : item.found_location;
  const isOwnerOrAdmin = Boolean(user && (item.user_id === user.id || user.role === 'admin'));

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <Link to="/browse" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-blue-500">
          <ArrowLeft className="h-4 w-4" /> Back to Browse
        </Link>
        <button
          onClick={() => setShowQr((s) => !s)}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold dark:border-slate-700"
        >
          <QrCode className="h-4 w-4 text-purple-500" /> {showQr ? 'Hide QR Poster' : 'QR Code Share'}
        </button>
      </div>

      {showQr && (
        <div className="glass-card flex flex-wrap items-center gap-6 p-6">
          <div className="rounded-xl bg-white p-3">
            <QRCodeSVG value={window.location.href} size={112} />
          </div>
          <div>
            <h3 className="font-bold text-slate-900 dark:text-white">Campus QR Code Item Tag</h3>
            <p className="mt-1 text-xs text-slate-500">
              Scan or print this QR code on campus noticeboards to link directly to this Lost &amp; Found Detective listing.
            </p>
          </div>
        </div>
      )}

      <div className="glass-card grid gap-6 overflow-hidden p-6 md:grid-cols-12">
        <div className="space-y-3 md:col-span-5">
          {imageUrl ? (
            <div className="relative">
              <img src={imageUrl} alt={item.title} className="h-72 w-full rounded-2xl object-cover" />
              {isOwnerOrAdmin && item.images?.[0]?.id && (
                <button
                  onClick={() => handleDeletePhoto(item.images[0].id)}
                  className="absolute right-2 top-2 rounded-full bg-rose-600/90 p-1.5 text-white shadow"
                  title="Delete uploaded photo"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
            </div>
          ) : (
            <div className="flex h-72 w-full flex-col items-center justify-center rounded-2xl bg-slate-900 text-slate-400">
              <Tag className="h-10 w-10" />
              <span className="mt-2 text-xs">No Photo Uploaded</span>
            </div>
          )}
          {isOwnerOrAdmin && (
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 px-3 py-2 text-xs font-semibold text-slate-600 hover:border-blue-500 dark:border-slate-700 dark:text-slate-300">
              <UploadCloud className="h-4 w-4 text-blue-500" /> Upload / Replace Photo
              <input type="file" accept=".jpg,.jpeg,.png,.webp" onChange={handleUploadPhoto} className="hidden" />
            </label>
          )}
        </div>

        <div className="space-y-4 md:col-span-7">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`rounded-full px-3 py-0.5 text-xs font-bold uppercase ${
                resolvedType === 'lost' ? 'bg-rose-500/15 text-rose-500' : 'bg-emerald-500/15 text-emerald-500'
              }`}
            >
              {resolvedType}
            </span>
            <span className="rounded-full bg-slate-100 px-3 py-0.5 text-xs font-semibold dark:bg-slate-800">
              {item.category}
            </span>
            <span className="rounded-full bg-blue-500/15 px-3 py-0.5 text-xs font-semibold text-blue-500">
              {item.status.replace(/_/g, ' ')}
            </span>
          </div>

          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{item.title}</h1>
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">{item.description}</p>

          <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-100/70 p-4 text-xs dark:bg-slate-900/70">
            <div>
              <span className="text-slate-400">Color</span>
              <div className="font-semibold text-slate-900 dark:text-white">{item.color}</div>
            </div>
            <div>
              <span className="text-slate-400">Brand</span>
              <div className="font-semibold text-slate-900 dark:text-white">{item.brand || 'Not specified'}</div>
            </div>
            <div className="flex items-start gap-1.5">
              <MapPin className="mt-0.5 h-3.5 w-3.5 text-blue-500" />
              <div>
                <span className="text-slate-400">Location</span>
                <div className="font-semibold text-slate-900 dark:text-white">{locVal}</div>
              </div>
            </div>
            <div className="flex items-start gap-1.5">
              <Calendar className="mt-0.5 h-3.5 w-3.5 text-purple-500" />
              <div>
                <span className="text-slate-400">Date</span>
                <div className="font-semibold text-slate-900 dark:text-white">{dateVal}</div>
              </div>
            </div>
          </div>

          {item.distinctive_features_public && (
            <div className="text-xs text-slate-600 dark:text-slate-300">
              <strong>Distinctive Features:</strong> {item.distinctive_features_public}
            </div>
          )}

          {item.ai_extracted_features && Object.keys(item.ai_extracted_features).length > 0 && (
            <div className="rounded-xl border border-blue-500/20 bg-blue-500/5 p-3.5 text-xs">
              <div className="flex items-center gap-1.5 font-bold text-blue-600 dark:text-blue-400">
                <Cpu className="h-4 w-4" /> Image Detective AI Extraction
              </div>
              <div className="mt-1.5 text-slate-600 dark:text-slate-300">
                Detected: {item.ai_extracted_features.detected_category} • {item.ai_extracted_features.main_color}
                {item.ai_extracted_features.brand ? ` • ${item.ai_extracted_features.brand}` : ''} (
                {item.ai_extracted_features.analysis_mode || 'analyzed'})
              </div>
            </div>
          )}

          {actionMsg && (
            <div className="flex items-center gap-2 rounded-xl bg-emerald-500/10 p-3 text-xs text-emerald-500">
              <CheckCircle2 className="h-4 w-4" /> {actionMsg}
            </div>
          )}
          {actionErr && (
            <div className="rounded-xl bg-rose-500/10 p-3 text-xs text-rose-500">{actionErr}</div>
          )}

          {user ? (
            <div className="flex flex-wrap gap-3 pt-2">
              <button
                onClick={handleRunMatch}
                disabled={analyzing}
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 px-5 py-2.5 text-xs font-semibold text-white"
              >
                {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                Run AI Match Analysis
              </button>
              <Link
                to="/matches"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-4 py-2.5 text-xs font-semibold dark:border-slate-700"
              >
                <ShieldCheck className="h-4 w-4 text-purple-500" /> View Potential Matches
              </Link>
              {resolvedType === 'found' && !isOwnerOrAdmin && (
                <Link
                  to="/report-lost"
                  className="inline-flex items-center gap-2 rounded-xl border border-blue-500/30 bg-blue-500/10 px-4 py-2.5 text-xs font-semibold text-blue-500"
                >
                  Is This Yours? Submit Lost Claim
                </Link>
              )}
              {isOwnerOrAdmin && (
                <button
                  onClick={handleToggleStatus}
                  className="rounded-xl border border-slate-300 px-4 py-2.5 text-xs font-semibold dark:border-slate-700"
                >
                  {item.status === 'closed' ? 'Reopen Report' : 'Close Report'}
                </button>
              )}
            </div>
          ) : (
            <Link to="/login" className="inline-block rounded-xl bg-blue-600 px-5 py-2.5 text-xs font-semibold text-white">
              Sign in to Claim or Run AI Matching
            </Link>
          )}
        </div>
      </div>
    </div>
  );
};
