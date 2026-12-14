/*
 * OMNIA — M5.S4.2 Virtual Staging page (agent tool)
 *
 * Reverse Staging + varianti parallele + prompt CRM-aware (immobile collegabile).
 * Watermark "Render virtuale OMNIA" server-side (AGCM 2024 + Art. 21 Codice Consumo).
 * O-P06: history reopen + property link required for «Aggiungi all'annuncio».
 */
import React, { useCallback, useEffect, useState } from "react";
import { api } from "../../../shared/lib/api";
import AgencyShell from "../components/AgencyShell";
import StagingStudio from "../components/StagingStudio";

export default function VirtualStagingPage() {
  const [properties, setProperties] = useState([]);
  const [selectedPropertyId, setSelectedPropertyId] = useState("");
  const [history, setHistory] = useState([]);
  const [reopenJobId, setReopenJobId] = useState(null);
  const [studioKey, setStudioKey] = useState("new");

  const refreshHistory = useCallback(async () => {
    try {
      const h = await api.get("/app/staging/history");
      setHistory(h.data.items || []);
    } catch (e) {
      console.error("Failed to load history:", e);
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const r = await api.get("/app/properties?page_size=100");
        setProperties(r.data.items || []);
      } catch (e) {
        console.error("Failed to load properties:", e);
      }
      await refreshHistory();
    })();
  }, [refreshHistory]);

  const handleReopenHistory = (job) => {
    if (!job?.id) return;
    if (job.property_id) {
      setSelectedPropertyId(job.property_id);
    }
    setReopenJobId(job.id);
    setStudioKey(`reopen-${job.id}`);
  };

  const handleJobSettled = useCallback(() => {
    refreshHistory();
  }, [refreshHistory]);

  return (
    <AgencyShell current="staging">
      <div
        data-testid="virtual-staging-page"
        className="min-h-screen bg-stone-50 text-stone-900"
        style={{ fontFamily: "'Fraunces', Georgia, serif" }}
      >
        <div className="max-w-6xl mx-auto px-5 sm:px-8 py-10">
          <header className="mb-8">
            <p className="text-[10px] font-sans uppercase tracking-[0.3em] text-amber-700 mb-2">
              OMNIA · Virtual Staging AI
            </p>
            <h1 className="text-4xl sm:text-5xl leading-tight tracking-tight mb-3">
              Arreda le foto con l&apos;AI
            </h1>
            <p className="text-base font-sans text-stone-600 max-w-2xl">
              Pipeline professionale: segmentazione SAM 2 → arredamento AI Flux →
              upscale 4x. Reverse Staging per stanze già arredate, fino a 4 varianti
              in parallelo, prompt ottimizzato dal CRM.
            </p>
          </header>

          {/* CRM property link — required for save-to-listing */}
          <section className="bg-white border border-stone-200 p-6 mb-6 font-sans">
            <h2 className="text-sm font-semibold uppercase tracking-widest text-stone-700 mb-3">
              Collega a un immobile
            </h2>
            <p className="text-xs text-stone-500 mb-3">
              Necessario per «Aggiungi all&apos;annuncio». L&apos;AI può anche usare zona, prezzo e
              target buyer per un prompt su misura.
            </p>
            <select
              value={selectedPropertyId}
              onChange={(e) => {
                setSelectedPropertyId(e.target.value);
                setStudioKey(`prop-${e.target.value || "none"}-${reopenJobId || "new"}`);
              }}
              data-testid="staging-property-select"
              className="w-full sm:w-96 border border-stone-300 px-3 py-2 text-sm bg-white"
            >
              <option value="">— Seleziona immobile —</option>
              {properties.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title || p.reference_code || p.id.slice(0, 8)} {p.city ? `· ${p.city}` : ""}
                </option>
              ))}
            </select>
            {!selectedPropertyId && (
              <p className="mt-2 text-xs text-amber-700" data-testid="staging-property-hint">
                Senza immobile collegato puoi generare e scaricare, ma non salvare sulle foto dell&apos;annuncio.
              </p>
            )}
          </section>

          <StagingStudio
            key={studioKey}
            propertyId={selectedPropertyId || null}
            reopenJobId={reopenJobId}
            onJobSettled={handleJobSettled}
          />

          {/* History — click to reopen */}
          {history.length > 0 && (
            <section className="bg-white border border-stone-200 p-6 mt-6 font-sans">
              <div className="flex items-center justify-between mb-4 gap-3">
                <h2 className="text-sm font-semibold uppercase tracking-widest text-stone-700">
                  Cronologia render ({history.length})
                </h2>
                <button
                  type="button"
                  onClick={refreshHistory}
                  data-testid="staging-history-refresh"
                  className="text-[11px] uppercase tracking-widest text-stone-500 hover:text-stone-800 border border-stone-300 px-2 py-1"
                >
                  Aggiorna
                </button>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
                {history.slice(0, 12).map((h) => {
                  const thumb = h.variant_url || (h.variants && h.variants[0] && h.variants[0].url);
                  return (
                    <button
                      type="button"
                      key={h.id}
                      onClick={() => handleReopenHistory(h)}
                      data-testid={`staging-history-${h.id.slice(0, 8)}`}
                      className="border border-stone-100 text-left hover:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-500/40"
                      title="Riapri questo render"
                    >
                      {thumb ? (
                        <img
                          src={thumb}
                          alt={h.style || "Virtual staging"}
                          className="w-full h-32 object-cover"
                        />
                      ) : (
                        <div className="w-full h-32 bg-stone-100 flex items-center justify-center text-xs text-stone-400">
                          {h.status}
                        </div>
                      )}
                      <div className="p-2 text-[11px] text-stone-500">
                        {h.style} · {h.room_type}
                        {h.mode === "reverse" && " · 🔄"}
                        {(h.variants || []).length > 1 && ` · ${h.variants.length} varianti`}
                      </div>
                    </button>
                  );
                })}
              </div>
            </section>
          )}
        </div>
      </div>
    </AgencyShell>
  );
}
