import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bell,
  Bot,
  CheckCircle2,
  Cpu,
  Eye,
  Lock,
  Search,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  X,
} from 'lucide-react';
import { Logo } from '../components/Logo';
import { useTheme } from '../context/ThemeContext';

export const LandingPage: React.FC = () => {
  const { dark, toggleDark } = useTheme();
  const [modal, setModal] = useState<'privacy' | 'contact' | null>(null);

  const agents = [
    {
      name: '1. Image Detective Agent',
      role: 'Visual Intelligence Specialist',
      desc: 'Inspects uploaded photos to detect category, primary colors, visible brand marks, and distinctive textures.',
      color: 'from-blue-600 to-cyan-500',
      icon: Eye,
    },
    {
      name: '2. Smart Matching Agent',
      role: 'Matching Specialist',
      desc: 'Scores opposite reports using Visual (35%), Description (25%), Category/Color (15%), Location (15%), and Time (10%).',
      color: 'from-indigo-600 to-blue-500',
      icon: Sparkles,
    },
    {
      name: '3. Ownership Verification Agent',
      role: 'Security Specialist',
      desc: 'Generates private item-specific questions from protected records without ever exposing expected answers.',
      color: 'from-purple-600 to-indigo-500',
      icon: ShieldCheck,
    },
    {
      name: '4. Notification Agent',
      role: 'Communication Specialist',
      desc: 'Sends deduplicated, privacy-preserving alerts when potential matches, approvals, or handovers occur.',
      color: 'from-violet-600 to-purple-500',
      icon: Bell,
    },
    {
      name: '5. Recovery Coordinator Agent',
      role: 'Recovery Specialist',
      desc: 'Coordinates safe campus desk handovers, tracks dual-party confirmations, and logs dispute resolution.',
      color: 'from-emerald-600 to-teal-500',
      icon: CheckCircle2,
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-[#050816] dark:text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/85 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#050816]/85">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 lg:px-8">
          <Logo />
          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex">
            <a href="#how-it-works" className="hover:text-blue-600 dark:hover:text-blue-400">How It Works</a>
            <a href="#agents" className="hover:text-blue-600 dark:hover:text-blue-400">AI Agents</a>
            <a href="#features" className="hover:text-blue-600 dark:hover:text-blue-400">Features</a>
            <Link to="/browse" className="hover:text-blue-600 dark:hover:text-blue-400">Browse Items</Link>
            <Link to="/agents" className="hover:text-blue-600 dark:hover:text-blue-400">Agent Monitor</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            <button
              onClick={toggleDark}
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium dark:border-slate-700"
            >
              {dark ? 'Light' : 'Dark'}
            </button>
            <Link
              to="/login"
              className="rounded-xl px-3.5 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              Sign In
            </Link>
            <Link
              to="/signup"
              className="rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 px-4 py-2 text-sm font-semibold text-white shadow-lg shadow-blue-600/25 hover:opacity-95"
            >
              Get Started
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-200/70 dark:border-slate-800/80">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_rgba(37,99,235,0.18),transparent_55%),radial-gradient(ellipse_at_bottom_left,_rgba(124,58,237,0.18),transparent_55%)]" />
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 lg:grid-cols-12 lg:px-8 lg:py-24">
          <div className="relative z-10 lg:col-span-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3.5 py-1.5 text-xs font-semibold text-blue-600 dark:text-blue-300">
              <Cpu className="h-3.5 w-3.5" /> 5-Agent Collaborative AI Recovery Platform
            </div>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-5xl lg:text-6xl">
              Lost Something?{' '}
              <span className="bg-gradient-to-r from-blue-600 via-indigo-500 to-purple-500 bg-clip-text text-transparent">
                Let AI Find It!
              </span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-600 dark:text-slate-300 sm:text-lg">
              The Lost &amp; Found Detective connects lost-item reports with found submissions autonomously using
              Gemini Vision image intelligence, multi-signal weighted matching, private ownership verification, and
              coordinated safe campus handovers.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-purple-600 px-6 py-3.5 text-sm font-semibold text-white shadow-xl shadow-blue-600/25 hover:opacity-95"
              >
                Get Started <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/report-lost"
                className="inline-flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 px-5 py-3.5 text-sm font-semibold text-rose-600 hover:bg-rose-500/20 dark:text-rose-300"
              >
                Report Lost Item
              </Link>
              <Link
                to="/report-found"
                className="inline-flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-5 py-3.5 text-sm font-semibold text-emerald-700 hover:bg-emerald-500/20 dark:text-emerald-300"
              >
                Report Found Item
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-6 text-xs text-slate-500 dark:text-slate-400">
              <span className="flex items-center gap-1.5"><Lock className="h-4 w-4 text-blue-500" /> Private Details Never Exposed</span>
              <span className="flex items-center gap-1.5"><ShieldCheck className="h-4 w-4 text-purple-500" /> Human-Approved Claims</span>
              <span className="flex items-center gap-1.5"><Bot className="h-4 w-4 text-emerald-500" /> Interactive Demo Ready</span>
            </div>
          </div>

          {/* Visual Representation of AI Matching Lost & Found */}
          <div className="relative z-10 lg:col-span-6">
            <div className="glass-card relative overflow-hidden p-6 shadow-2xl">
              <div className="flex items-center justify-between border-b border-slate-200/70 pb-3 dark:border-slate-800">
                <div className="flex items-center gap-2 text-xs font-semibold text-blue-600 dark:text-blue-400">
                  <Sparkles className="h-4 w-4" /> AI Match Intelligence Preview (Demo Sample)
                </div>
                <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-600 dark:text-emerald-300">
                  High Confidence • 91/100
                </span>
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-rose-500/25 bg-rose-500/5 p-3.5">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-rose-500">Lost Report</div>
                  <div className="mt-1 font-semibold text-slate-900 dark:text-white">Black Leather Wallet</div>
                  <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">Central Library • Fossil • Black</div>
                </div>
                <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-3.5">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-emerald-500">Found Submission</div>
                  <div className="mt-1 font-semibold text-slate-900 dark:text-white">Black Pebbled Wallet</div>
                  <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">2nd Floor Desk • Location Protected</div>
                </div>
              </div>

              <div className="mt-4 space-y-2.5 rounded-xl bg-slate-100/80 p-4 dark:bg-slate-900/70">
                {[
                  { label: 'Visual Similarity (35%)', score: 91, bar: 'bg-blue-600' },
                  { label: 'Description Alignment (25%)', score: 88, bar: 'bg-indigo-500' },
                  { label: 'Category & Color (15%)', score: 96, bar: 'bg-purple-500' },
                  { label: 'Location & Time Proximity (25%)', score: 93, bar: 'bg-emerald-500' },
                ].map((metric) => (
                  <div key={metric.label}>
                    <div className="flex justify-between text-xs font-medium">
                      <span className="text-slate-600 dark:text-slate-300">{metric.label}</span>
                      <span className="text-slate-900 dark:text-white">{metric.score}/100</span>
                    </div>
                    <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                      <div className={`h-full rounded-full ${metric.bar}`} style={{ width: `${metric.score}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-4 flex items-center justify-between text-xs">
                <span className="text-slate-500 dark:text-slate-400">Next: Private Ownership Questions Ready</span>
                <Link to="/agents" className="font-semibold text-blue-600 hover:underline dark:text-blue-400">
                  Watch Live Agent Run →
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Statistics */}
      <section className="mx-auto max-w-7xl px-4 py-12 lg:px-8">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          {[
            { value: '5 + 1', label: 'Autonomous AI Agents + Orchestrator' },
            { value: '5 Signals', label: 'Weighted Explainable Match Engine' },
            { value: '100% Redacted', label: 'Private Details & Contact Protection' },
            { value: '< 2 sec', label: 'Automated Multi-Agent Triage' },
          ].map((stat) => (
            <div key={stat.label} className="glass-card p-5 text-center">
              <div className="text-2xl font-extrabold text-blue-600 dark:text-blue-400">{stat.value}</div>
              <div className="mt-1 text-xs font-medium text-slate-600 dark:text-slate-400">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-12 lg:px-8">
        <div className="text-center">
          <h2 className="text-3xl font-bold text-slate-900 dark:text-white">How It Works</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            From photo upload to verified campus handover in four structured steps.
          </p>
        </div>
        <div className="mt-10 grid gap-5 md:grid-cols-4">
          {[
            { icon: UploadCloud, title: '1. Submit Report', desc: 'Upload a photo and description (even text-only reports work), keeping private markings hidden.' },
            { icon: Search, title: '2. AI Vision & Matching', desc: 'Image Detective & Smart Matching Agents analyze attributes, location zones, and timestamps.' },
            { icon: ShieldCheck, title: '3. Verify Ownership', desc: 'Verification Agent asks private item questions and queues answers for explicit approval.' },
            { icon: CheckCircle2, title: '4. Safe Handover', desc: 'Recovery Coordinator schedules a campus security desk handover with dual-party confirmation.' },
          ].map((step) => {
            const Icon = step.icon;
            return (
              <div key={step.title} className="glass-card p-6">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600/15 text-blue-600 dark:text-blue-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 font-semibold text-slate-900 dark:text-white">{step.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-400">{step.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Multi-Agent Section */}
      <section id="agents" className="mx-auto max-w-7xl px-4 py-12 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-3xl font-bold text-slate-900 dark:text-white">Multi-Agent Detective Architecture</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Five specialized agents passing structured JSON handoffs through a bounded Central Orchestrator.
            </p>
          </div>
          <Link to="/agents" className="text-sm font-semibold text-blue-600 hover:underline dark:text-blue-400">
            Open Live Agent Monitor →
          </Link>
        </div>

        <div className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {agents.map((ag) => {
            const Icon = ag.icon;
            return (
              <div key={ag.name} className="glass-card p-6">
                <div className={`inline-flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br ${ag.color} text-white`}>
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 font-bold text-slate-900 dark:text-white">{ag.name}</h3>
                <div className="text-xs font-medium text-purple-600 dark:text-purple-400">{ag.role}</div>
                <p className="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-400">{ag.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-12 lg:px-8">
        <div className="text-center">
          <h2 className="text-3xl font-bold text-slate-900 dark:text-white">Platform Security &amp; Intelligence Features</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            Engineered for campus privacy, explainable AI decisions, and verified item recovery.
          </p>
        </div>
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[
            {
              title: 'Privacy-First Redaction',
              desc: 'Phone numbers, emails, student IDs, private verification notes, and high-value found locations are stripped from public listings.',
              icon: Lock,
            },
            {
              title: 'Gemini Vision + Perceptual Hashing',
              desc: 'Extracts dominant colors, brands, and visual traits using Google Gemini Vision or Pillow perceptual dHash fallback.',
              icon: Eye,
            },
            {
              title: 'Explainable Weighted Scoring',
              desc: 'Every candidate match breaks down Visual (35%), Description (25%), Category/Color (15%), Location (15%), and Time (10%).',
              icon: Sparkles,
            },
            {
              title: 'Zero-Leak Verification Questions',
              desc: 'Verification tests claimants against private owner/finder records and flags generic or suspicious responses for admin review.',
              icon: ShieldCheck,
            },
            {
              title: 'Deduplicated Smart Alerts',
              desc: 'Deterministic deduplication prevents alert spam while notifying owners and finders across in-app, email, and SMS hooks.',
              icon: Bell,
            },
            {
              title: 'Dual-Confirmed Safe Handover',
              desc: 'Schedules campus security desk pickups and requires both owner and finder confirmation before closing recovery.',
              icon: CheckCircle2,
            },
          ].map((feat) => {
            const Icon = feat.icon;
            return (
              <div key={feat.title} className="glass-card p-6">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-purple-600/15 text-purple-600 dark:text-purple-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 font-bold text-slate-900 dark:text-white">{feat.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-400">{feat.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Demo Testimonials */}
      <section className="mx-auto max-w-7xl px-4 py-12 lg:px-8">
        <div className="text-center">
          <span className="rounded-full bg-purple-500/15 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-purple-600 dark:text-purple-300">
            Illustrative Demo Testimonials
          </span>
          <h2 className="mt-3 text-2xl font-bold text-slate-900 dark:text-white">Built for Campus Trust &amp; Speed</h2>
        </div>
        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {[
            {
              quote: 'My black wallet was matched within minutes after someone turned it in at the Central Library—without exposing my transit card details publicly.',
              author: 'Alex R. — Computer Science (Demo Persona)',
            },
            {
              quote: 'As a finder, I loved that I did not have to share my phone number on a public board. Verification handled everything safely.',
              author: 'Maya L. — Bioengineering (Demo Persona)',
            },
            {
              quote: 'The audit trail and suspicious claim flags make campus security verification 5x faster and fully accountable.',
              author: 'Inspector J. Vance — Campus Security (Demo Persona)',
            },
          ].map((item) => (
            <div key={item.author} className="glass-card p-6">
              <p className="text-sm italic text-slate-700 dark:text-slate-300">“{item.quote}”</p>
              <div className="mt-4 text-xs font-semibold text-blue-600 dark:text-blue-400">{item.author}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200/80 py-8 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 lg:px-8">
          <Logo compact />
          <div>© {new Date().getFullYear()} The Lost &amp; Found Detective. Privacy-First Campus AI Recovery.</div>
          <div className="flex gap-4">
            <button onClick={() => setModal('privacy')} className="hover:text-blue-500">Privacy Policy</button>
            <button onClick={() => setModal('contact')} className="hover:text-blue-500">Contact Security Desk</button>
          </div>
        </div>
      </footer>

      {modal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="glass-card w-full max-w-md p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                {modal === 'privacy' ? 'Privacy & Security Guarantee' : 'Campus Lost & Found Contact'}
              </h3>
              <button onClick={() => setModal(null)}><X className="h-5 w-5" /></button>
            </div>
            <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
              {modal === 'privacy'
                ? 'Phone numbers, emails, student IDs, private verification answers, and exact high-value found locations are never exposed publicly. All claims require private verification and explicit human approval.'
                : 'Campus Security & Lost & Found Desk — Student Union Room 104, Mon–Sat 8:00 AM to 8:00 PM. Email: security-desk@campus.edu'}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
