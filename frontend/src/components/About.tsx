import { ShieldCheck, Database, BrainCircuit, Lock, AlertTriangle, CheckCircle2 } from 'lucide-react';
import {
  TOMATO_DISEASE_CLASSES,
  TRUST_DISCLOSURES,
  formatDiseaseLabel,
  getDiseasePresentation,
} from '../utils/diseaseMetadata';

export default function About() {
  return (
    <div className="space-y-6">
      <div className="card bg-white space-y-4">
        <h2 className="text-2xl font-bold text-text">About AgriVision</h2>
        <p className="text-text-secondary text-sm leading-relaxed">
          AgriVision is a tomato-focused diagnostic web application bridging mobile computer
          vision and practical field scouting. Photograph a tomato leaf to screen across 10
          tomato health categories (9 diseases/pests plus healthy foliage) with built-in
          safety thresholding.
        </p>
      </div>

      {/* Supported 10-Class Tomato Scope */}
      <div className="card bg-white space-y-3 border border-slate-100 shadow-sm">
        <div className="flex items-center gap-2 text-primary">
          <CheckCircle2 className="w-5 h-5" />
          <h3 className="font-bold text-text">Supported Tomato Scope (10 Classes)</h3>
        </div>
        <p className="text-xs text-text-secondary leading-relaxed">
          {TRUST_DISCLOSURES.scopeNotice}
        </p>
        <div className="flex flex-wrap gap-2 pt-1">
          {TOMATO_DISEASE_CLASSES.map((cls) => {
            const info = getDiseasePresentation(cls);
            return (
              <span
                key={cls}
                className={`text-xs px-2.5 py-1 rounded-full font-medium ring-1 ${info.badgeClass}`}
              >
                {formatDiseaseLabel(cls)}
              </span>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="card bg-white p-6 space-y-3 border border-slate-100 shadow-sm">
          <div className="bg-primary/10 w-10 h-10 rounded-xl flex items-center justify-center text-primary">
            <BrainCircuit className="w-6 h-6" />
          </div>
          <h3 className="font-bold text-text">Neural Engine</h3>
          <p className="text-xs text-text-secondary leading-relaxed">
            MobileNetV2 exported to ONNX Runtime with SHA-256 artifact verification and startup
            pre-warming for responsive inference over mobile links.
          </p>
        </div>

        <div className="card bg-white p-6 space-y-3 border border-slate-100 shadow-sm">
          <div className="bg-primary/10 w-10 h-10 rounded-xl flex items-center justify-center text-primary">
            <Lock className="w-6 h-6" />
          </div>
          <h3 className="font-bold text-text">Privacy & Zero Photo Storage</h3>
          <p className="text-xs text-text-secondary leading-relaxed">
            {TRUST_DISCLOSURES.privacyNotice}
          </p>
        </div>

        <div className="card bg-white p-6 space-y-3 border border-slate-100 shadow-sm">
          <div className="bg-primary/10 w-10 h-10 rounded-xl flex items-center justify-center text-primary">
            <Database className="w-6 h-6" />
          </div>
          <h3 className="font-bold text-text">Dataset & Domain Gap Honesty</h3>
          <p className="text-xs text-text-secondary leading-relaxed">
            {TRUST_DISCLOSURES.domainGapDisclosure}
          </p>
        </div>

        <div className="card bg-white p-6 space-y-3 border border-slate-100 shadow-sm">
          <div className="bg-primary/10 w-10 h-10 rounded-xl flex items-center justify-center text-primary">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <h3 className="font-bold text-text">Upload Hardening & Resilience</h3>
          <p className="text-xs text-text-secondary leading-relaxed">
            Magic-byte MIME verification, 16MP decompression-bomb guards, rate limiting, and
            structured request-ID logging protect system safety.
          </p>
        </div>
      </div>

      {/* Agricultural Safety Disclaimer */}
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-1.5">
        <div className="flex items-center gap-2 text-amber-900 font-semibold text-sm">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>Agricultural Advisory & Legal Disclaimer</span>
        </div>
        <p className="text-xs text-amber-950 leading-relaxed">
          {TRUST_DISCLOSURES.advisoryDisclaimer}
        </p>
      </div>

      <div className="text-center py-2">
        <p className="text-[10px] text-text-secondary italic uppercase tracking-widest">
          AgriVision • Tomato Foliage Decision-Support Only • Privacy-by-Design
        </p>
      </div>
    </div>
  );
}
